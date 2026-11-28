"""Monday Brief: facts and interpretation are kept apart; thin sections say so instead of being padded."""
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import services
from ..ai.provider import LLM, get_llm
from ..models import utcnow
from .context import company_ctx

SECTIONS = [("customers", "customer_signals", "Customer Signals"), ("competitors", "competitor_intelligence", "Competitor Intelligence"),
            ("market", "market_intelligence", "Market Intelligence"), ("internal", "internal_intelligence", "Internal Intelligence")]
RISK = {"regulation", "legal_risk", "outage_security", "customer_complaint"}
OPP = {"market_trend", "technology", "partnership", "expansion", "product_launch", "funding"}
MIN_PER_SECTION = 2


def _item(s: m.Signal) -> dict:
    return {"signal_id": s.id, "title": s.title, "fact": s.fact, "interpretation": s.interpretation, "interpretation_by": s.interpretation_by, "url": s.url, "publisher": s.publisher,
            "published_at": s.published_at.isoformat() if s.published_at else None, "classification": s.classification, "category": s.category, "rank_score": s.rank_score,
            "scores": {"source_reliability": s.source_reliability, "evidence_strength": s.evidence_strength, "strategic_relevance": s.strategic_relevance}}


def _heuristic_narrative(by_cat: dict[str, list[m.Signal]], all_sigs: list[m.Signal]) -> dict:
    risks = [s for s in all_sigs if s.classification in RISK or (s.category == "competitors" and s.classification == "pricing")][:4]
    opps = [s for s in all_sigs if s.classification in OPP and s not in risks]
    opps += [s for s in all_sigs if s.category == "competitors" and s.classification == "customer_complaint" and s not in opps]
    opps = opps[:4]
    watch = [s for s in sorted(all_sigs, key=lambda x: -x.urgency) if s not in risks and s not in opps and s.urgency >= 0.5][:3]
    mk = lambda ss, fmt: [{"text": fmt(s), "signal_ids": [s.id]} for s in ss]
    counts = ", ".join(f"{len(v)} {k}" for k, v in by_cat.items() if v)
    top = "; ".join(f"\"{s.title[:90]}\"" for s in all_sigs[:3])
    summary = f"{len(all_sigs)} ranked signals were reviewed ({counts}). Highest-ranked: {top}." if all_sigs else "No signals were collected for this period."
    actions = mk(risks[:3], lambda s: f"Assess your exposure to: {s.title[:110]}") + mk(opps[:2], lambda s: f"Evaluate whether to respond to: {s.title[:110]}")
    return {"summary": summary, "risks": mk(risks, lambda s: s.title[:160]), "opportunities": mk(opps, lambda s: s.title[:160]),
            "recommended_actions": actions, "watchlist": mk(watch, lambda s: f"Keep monitoring: {s.title[:140]}")}


def _clean(items, valid: set[int]) -> list[dict]:
    out = []
    for it in items:
        ids = [i for i in it.signal_ids if i in valid]
        if ids:  # drop anything not grounded in a real collected signal
            out.append({"text": it.text, "signal_ids": ids})
    return out


def generate_brief(db: Session, c: m.Company, llm: LLM | None = None, days: int = 7) -> m.Brief:
    llm = llm or get_llm()
    now = utcnow()
    start = now - timedelta(days=days)
    all_rows = db.scalars(select(m.Signal).where(m.Signal.company_id == c.id, m.Signal.status != "dismissed").order_by(m.Signal.rank_score.desc())).all()
    when = lambda s: s.published_at or s.first_seen
    by_cat, notes, suff = {}, [], {}
    for key, _, label in SECTIONS:
        pool = [s for s in all_rows if s.category == key]
        recent = [s for s in pool if when(s) >= start]
        if len(recent) < MIN_PER_SECTION and len(pool) > len(recent):
            recent = [s for s in pool if when(s) >= now - timedelta(days=30)]
            if recent:
                notes.append(f"{label}: fewer than {MIN_PER_SECTION} signals in the last {days} days, so the window was extended to 30 days.")
        by_cat[key] = recent[:5]
        suff[key] = {"count": len(by_cat[key]), "sufficient": len(by_cat[key]) >= MIN_PER_SECTION}
        if not by_cat[key]:
            notes.append(f"{label}: INSUFFICIENT DATA. No qualifying signals were collected. " + ("Upload internal files." if key == "internal" else "Approve more sources and run a crawl."))
        elif not suff[key]["sufficient"]:
            notes.append(f"{label}: INSUFFICIENT DATA. Only {len(by_cat[key])} signal collected; treat conclusions as tentative.")
    flat = [s for v in by_cat.values() for s in v]
    flat.sort(key=lambda s: -s.rank_score)
    narr, by = _heuristic_narrative(by_cat, flat), "heuristic"
    if flat and llm.available():
        items = [{"id": s.id, "category": s.category, "classification": s.classification, "title": s.title, "fact": s.fact, "interpretation": s.interpretation} for s in flat[:20]]
        out = services.write_brief(llm, company_ctx(db, c), items)
        if out:
            valid = {s.id for s in flat}
            narr = {"summary": out.summary, **{k: _clean(getattr(out, k), valid) for k in ("opportunities", "risks", "recommended_actions", "watchlist")}}
            by = llm.label
    seen: set[int] = set()
    appendix = []
    for s in flat:
        if s.id not in seen:
            seen.add(s.id)
            appendix.append({"signal_id": s.id, "title": s.title, "publisher": s.publisher, "url": s.url, "published_at": s.published_at.isoformat() if s.published_at else None,
                             "source_reliability": s.source_reliability, "evidence": [e.snippet[:200] for e in s.evidence[:2]]})
    content = {**narr, **{sec: [_item(s) for s in by_cat[k]] for k, sec, _ in SECTIONS}, "watchlist_basis": "urgency", "source_appendix": appendix, "data_notes": notes,
               "narrative_by": by, "disclaimer": "Facts are taken from cited sources. Interpretations and recommendations are analysis, not verified fact."}
    brief = m.Brief(company_id=c.id, title=f"Monday Brief: {c.name}: {now:%d %b %Y}", period_start=start, period_end=now, content=content, generated_by=by, sufficiency=suff, created_at=now)
    brief.markdown = render_markdown(c, brief)
    db.add(brief)
    db.flush()
    for a in narr["recommended_actions"]:
        sids = a["signal_ids"] if isinstance(a, dict) else []
        top = next((s for s in flat if s.id in sids), None)
        db.add(m.Action(company_id=c.id, brief_id=brief.id, title=(a["text"] if isinstance(a, dict) else str(a))[:500], rationale=(top.interpretation if top else ""), signal_ids=sids,
                        priority="high" if top and top.rank_score >= 0.6 else "medium"))
    db.commit()
    return brief


def render_markdown(c: m.Company, b: m.Brief) -> str:
    x = b.content
    L = [f"# {b.title}", f"*Period: {b.period_start:%d %b %Y} to {b.period_end:%d %b %Y}. Narrative by: {x['narrative_by']}*", "", "## Executive Summary", x["summary"], ""]
    if x["data_notes"]:
        L += ["## Data Sufficiency Notes"] + [f"- {n}" for n in x["data_notes"]] + [""]
    for _, sec, label in SECTIONS:
        L.append(f"## {label}")
        L += [f"- **{i['title']}** ({i['publisher']}). *Fact:* {i['fact']}" + (f" *Interpretation ({i['interpretation_by']}):* {i['interpretation']}" if i["interpretation"] else "") + f" [S{i['signal_id']}]" for i in x[sec]] or ["- Insufficient data."]
        L.append("")
    for key, label in (("opportunities", "Opportunities"), ("risks", "Risks"), ("recommended_actions", "Recommended Actions"), ("watchlist", "Watchlist")):
        L.append(f"## {label}")
        L += [f"- {i['text']} " + " ".join(f"[S{n}]" for n in i["signal_ids"]) for i in x[key]] or ["- None identified from the collected evidence."]
        L.append("")
    L += ["## Source Appendix"] + [f"- [S{a['signal_id']}] {a['title']}: {a['publisher']}, {a['url']} (reliability {a['source_reliability']:.2f})" for a in x["source_appendix"]]
    L += ["", f"_{x['disclaimer']}_"]
    return "\n".join(L)
