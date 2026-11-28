import re

from sqlalchemy.orm import Session

from .. import models as m
from ..ai import services
from ..ai.provider import LLM
from ..crawling.fetcher import Fetcher
from ..crawling.urls import normalize_company_url, same_site
from .context import active_interview, company_ctx


def _names_from_answers(db: Session, c: m.Company) -> list[str]:
    iv = active_interview(db, c.id)
    out: list[str] = []
    for q in (iv.questions if iv else []):
        if q.topic == "competitors" and q.answer and q.status == "answered" and "lose" in q.text:
            for part in re.split(r"[,;\n]| and | & |/", q.answer.text):
                part = re.sub(r"^(mainly|mostly|like|such as|i think|we lose to)\s+", "", part.strip(), flags=re.I).strip(" .")
                if 2 <= len(part) <= 40 and len(part.split()) <= 4:
                    out.append(part)
    return out


def discover_competitors(db: Session, c: m.Company, fetcher: Fetcher, llm: LLM) -> list[m.Competitor]:
    known = {x.name.lower(): x for x in c.competitors}
    cands: list[dict] = [{"name": n, "url": "", "rationale": "Named by you in the interview.", "origin": "interview"} for n in _names_from_answers(db, c)]
    interview = "\n".join(f"{q}: {a}" for q, a in [(q.text, q.answer.text) for q in (active_interview(db, c.id).questions if active_interview(db, c.id) else []) if q.answer])
    res = services.suggest_competitors(llm, company_ctx(db, c), [x.name for x in c.competitors], interview[:3000])
    if res:
        cands += [{**x.model_dump(), "origin": "ai"} for x in res.competitors]
    created = []
    for cand in cands:
        name = cand["name"].strip()
        if not name or name.lower() in known or name.lower() == c.name.lower() or len(known) - sum(1 for k in known.values() if k.status == "rejected") >= 12:
            continue
        url, verified = "", False
        if cand.get("url"):
            try:
                u = normalize_company_url(cand["url"])
                r = fetcher.get(u)
                if r.ok:  # only keep URLs that actually resolve; never store unverified model guesses
                    url, verified = u, True
            except ValueError:
                pass
        rationale = cand.get("rationale", "") + ("" if verified or not cand.get("url") else " (Suggested URL could not be verified and was dropped.)")
        comp = m.Competitor(company_id=c.id, name=name[:200], url=url, rationale=rationale, origin=cand["origin"], url_verified=verified)
        db.add(comp)
        known[name.lower()] = comp
        created.append(comp)
    db.commit()
    return created
