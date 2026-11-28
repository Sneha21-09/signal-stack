from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from .heuristics import keywords_from


def active_interview(db: Session, company_id: int) -> m.Interview | None:
    return db.scalars(select(m.Interview).where(m.Interview.company_id == company_id, m.Interview.status != "archived").order_by(m.Interview.version.desc())).first()


def qa_pairs(db: Session, company_id: int) -> list[tuple[str, str]]:
    iv = active_interview(db, company_id)
    return [(q.text, q.answer.text) for q in (iv.questions if iv else []) if q.answer and q.status == "answered"]


def company_ctx(db: Session, c: m.Company) -> dict:
    p = c.profile
    return {"name": c.name, "url": c.url, "industry": c.industry, "context": c.context, "summary": (p.summary if p else "")}


def terms(db: Session, c: m.Company) -> tuple[set[str], set[str]]:
    """(weak keywords, strong names) used for relevance scoring."""
    blob = " ".join([c.industry, c.context] + [a for _, a in qa_pairs(db, c.id)])
    kws = set(keywords_from(blob, 20)) | {k.lower() for k in (c.profile.keywords if c.profile else []) if " " not in k}
    strong = {c.name.lower()} | {x.name.lower() for x in c.competitors if x.status != "rejected" and len(x.name) >= 3}
    return kws, strong
