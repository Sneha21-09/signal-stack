from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models as m
from ..ai.provider import get_llm
from ..db import get_db
from ..errors import AppError
from ..intelligence.context import active_interview
from ..intelligence.interview import answer_question, create_interview, current_question, skip_question
from ..schemas import AnswerIn, InterviewOut, QuestionOut
from .common import get_company, get_or_404

router = APIRouter()


def _out(iv: m.Interview) -> dict:
    cur = current_question(iv)
    qs = iv.questions
    return {"id": iv.id, "version": iv.version, "status": iv.status, "generated_by": iv.generated_by, "questions": qs, "current_question_id": cur.id if cur else None,
            "answered": sum(1 for q in qs if q.status == "answered"), "total": len(qs)}


@router.get("/companies/{company_id}/interview", response_model=InterviewOut)
def get_interview(company_id: int, db: Session = Depends(get_db)):
    c = get_company(db, company_id)
    iv = active_interview(db, c.id)
    if not iv:
        raise AppError("No interview yet. Generate one first.", 404, "not_found")
    return _out(iv)


@router.post("/companies/{company_id}/interview", response_model=InterviewOut, status_code=201)
def new_interview(company_id: int, db: Session = Depends(get_db)):
    """(Re)generate the interview. The previous one is archived, not deleted."""
    return _out(create_interview(db, get_company(db, company_id), get_llm()))


@router.post("/questions/{question_id}/answer", response_model=InterviewOut)
def answer(question_id: int, body: AnswerIn, db: Session = Depends(get_db)):
    q = get_or_404(db, m.Question, question_id, "Question")
    iv = db.get(m.Interview, q.interview_id)
    if iv.status == "archived":
        raise AppError("This interview is archived.", 409, "conflict")
    answer_question(db, db.get(m.Company, iv.company_id), q, body.text, get_llm())
    db.refresh(iv)
    return _out(iv)


@router.post("/questions/{question_id}/skip", response_model=InterviewOut)
def skip(question_id: int, db: Session = Depends(get_db)):
    q = get_or_404(db, m.Question, question_id, "Question")
    skip_question(db, q)
    iv = db.get(m.Interview, q.interview_id)
    db.refresh(iv)
    return _out(iv)


@router.post("/questions/{question_id}/reopen", response_model=InterviewOut)
def reopen(question_id: int, db: Session = Depends(get_db)):
    q = get_or_404(db, m.Question, question_id, "Question")
    if q.status == "skipped":
        q.status = "pending"
        iv = db.get(m.Interview, q.interview_id)
        iv.status = "active"
        db.commit()
    iv = db.get(m.Interview, q.interview_id)
    db.refresh(iv)
    return _out(iv)
