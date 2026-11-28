from sqlalchemy.orm import Session

from .. import models as m
from ..ai import services
from ..ai.provider import LLM
from ..errors import AppError
from .context import active_interview, company_ctx, qa_pairs
from .dedup import jaccard, title_tokens
from .heuristics import select_questions

MAX_FOLLOWUPS = 3


def _similar(text: str, others: list[str], thr: float = 0.6) -> bool:
    t = title_tokens(text)
    return any(jaccard(t, title_tokens(o)) >= thr for o in others)


def create_interview(db: Session, c: m.Company, llm: LLM) -> m.Interview:
    """Archive the current interview (kept as history) and generate a fresh set of 10 company-specific questions."""
    prior = qa_pairs(db, c.id)  # taken before archiving so regeneration adapts to earlier answers
    old = active_interview(db, c.id)
    version = 1
    if old:
        old.status, version = "archived", old.version + 1
    ctx = company_ctx(db, c)
    gen = services.generate_questions(llm, ctx, prior)
    items = [q.model_dump() for q in gen.questions] if gen else []
    by = llm.label
    unique: list[dict] = []
    for q in items:
        if q["text"].strip() and not _similar(q["text"], [u["text"] for u in unique]):
            unique.append(q)
    if len(unique) < 10:  # top up (or fully fall back) with the rule-based bank
        by = by if gen and len(unique) >= 10 else (f"{llm.label}+heuristic" if unique else "heuristic")
        for q in select_questions(c.name, c.industry, c.context, 16):
            if len(unique) >= 10:
                break
            if not _similar(q["text"], [u["text"] for u in unique]):
                unique.append(q)
    iv = m.Interview(company_id=c.id, version=version, generated_by=by)
    iv.questions = [m.Question(position=i + 1, text=q["text"], rationale=q.get("rationale", ""), topic=q.get("topic", "general")) for i, q in enumerate(unique[:10])]
    db.add(iv)
    db.commit()
    return iv


def current_question(iv: m.Interview) -> m.Question | None:
    return next((q for q in iv.questions if q.status == "pending"), None)


def _refresh_status(iv: m.Interview):
    iv.status = "complete" if current_question(iv) is None else "active"


def answer_question(db: Session, c: m.Company, q: m.Question, text: str, llm: LLM) -> m.Question | None:
    """Save an answer; maybe add one follow-up right after it. Returns the follow-up if created."""
    text = text.strip()
    if not text:
        raise AppError("Answer cannot be empty")
    editing = q.status == "answered"
    if q.answer:
        q.answer.text = text
    else:
        q.answer = m.Answer(text=text)
    q.status = "answered"
    iv = db.get(m.Interview, q.interview_id)
    follow = None
    n_follow = sum(1 for x in iv.questions if x.is_followup)
    if not editing and not q.is_followup and n_follow < MAX_FOLLOWUPS:
        asked = [x.text for x in iv.questions]
        text_f, why = None, ""
        res = services.followup(llm, company_ctx(db, c), q.text, text, asked)
        if res and res.needed and res.question:
            text_f, why = res.question.text, res.question.rationale
        elif res is None and len(text.split()) < 8 and not llm.available():
            text_f, why = "Can you give a specific recent example that illustrates this?", "Your answer was brief; a concrete example sharpens the monitoring plan."
        if text_f and not _similar(text_f, asked):
            follow = m.Question(interview_id=iv.id, parent_id=q.id, position=q.position + 0.01 * (n_follow + 1), text=text_f, rationale=why, topic=q.topic, is_followup=True)
            iv.questions.append(follow)
    db.flush()
    iv.questions.sort(key=lambda x: x.position)
    _refresh_status(iv)
    db.commit()
    return follow


def skip_question(db: Session, q: m.Question):
    q.status = "skipped"
    _refresh_status(db.get(m.Interview, q.interview_id))
    db.commit()
