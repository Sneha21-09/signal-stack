from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai.provider import get_llm
from ..db import get_db
from ..intelligence.briefs import generate_brief
from ..scheduler import manager
from ..schemas import ActionOut, ActionPatch, BriefListOut, BriefOut, JobOut, JobPatch, LogOut, Page
from .common import get_company, get_or_404, paginate
from ..tasks import run_bg

router = APIRouter()


@router.post("/companies/{cid}/briefs/generate", response_model=BriefOut, status_code=201)
def make_brief(cid: int, days: int = Query(7, ge=1, le=90), db: Session = Depends(get_db)):
    return generate_brief(db, get_company(db, cid), get_llm(), days)


@router.get("/companies/{cid}/briefs", response_model=Page[BriefListOut])
def list_briefs(cid: int, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    get_company(db, cid)
    return paginate(db, select(m.Brief).where(m.Brief.company_id == cid).order_by(m.Brief.created_at.desc()), page, page_size)


@router.get("/briefs/{bid}", response_model=BriefOut)
def read_brief(bid: int, db: Session = Depends(get_db)):
    return get_or_404(db, m.Brief, bid, "Brief")


@router.get("/briefs/{bid}/markdown", response_class=PlainTextResponse)
def brief_markdown(bid: int, db: Session = Depends(get_db)):
    return PlainTextResponse(get_or_404(db, m.Brief, bid, "Brief").markdown, media_type="text/markdown")


@router.get("/companies/{cid}/actions", response_model=list[ActionOut])
def list_actions(cid: int, status: str | None = None, db: Session = Depends(get_db)):
    stmt = select(m.Action).where(m.Action.company_id == cid)
    if status:
        stmt = stmt.where(m.Action.status == status)
    return db.scalars(stmt.order_by(m.Action.created_at.desc())).all()


@router.patch("/actions/{aid}", response_model=ActionOut)
def patch_action(aid: int, body: ActionPatch, db: Session = Depends(get_db)):
    a = get_or_404(db, m.Action, aid, "Action")
    a.status = body.status
    db.commit()
    return a


# ---- automation ----
@router.get("/companies/{cid}/jobs", response_model=list[JobOut])
def list_jobs(cid: int, db: Session = Depends(get_db)):
    c = get_company(db, cid)
    if not c.jobs:
        manager.sync_company(db, c)
    return [JobOut.model_validate(j).model_copy(update={"next_run": manager.next_run(cid, j.job_type)}) for j in c.jobs]


@router.patch("/jobs/{jid}", response_model=JobOut)
def patch_job(jid: int, body: JobPatch, db: Session = Depends(get_db)):
    j = get_or_404(db, m.ScheduledJob, jid, "Job")
    j.enabled = body.enabled
    db.commit()
    manager.register(db.get(m.Company, j.company_id), j)
    return JobOut.model_validate(j).model_copy(update={"next_run": manager.next_run(j.company_id, j.job_type)})


@router.post("/jobs/{jid}/run", status_code=202)
def run_now(jid: int, db: Session = Depends(get_db)):
    j = get_or_404(db, m.ScheduledJob, jid, "Job")
    run_bg(lambda d, cid, jt: manager.run_job(d, cid, jt, "manual"), j.company_id, j.job_type)
    return {"status": "started"}


@router.get("/companies/{cid}/logs", response_model=Page[LogOut])
def logs(cid: int, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    get_company(db, cid)
    return paginate(db, select(m.ExecutionLog).where(m.ExecutionLog.company_id == cid).order_by(m.ExecutionLog.started_at.desc()), page, page_size)
