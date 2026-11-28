from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai.provider import get_llm
from ..crawling.urls import slugify
from ..db import get_db
from ..errors import AppError, Conflict
from ..intelligence.bootstrap import bootstrap_company
from ..intelligence.overview import overview
from ..scheduler import manager
from ..schemas import CompanyIn, CompanyOut, CompanyPatch, ProfileOut, ProfilePatch
from ..tasks import run_bg
from .common import get_company

router = APIRouter()
CONTEXT_FIELDS = ("url", "industry", "context", "name")


def _default_user(db: Session) -> m.User:
    u = db.scalar(select(m.User).limit(1))
    if not u:
        u = m.User(email="local@signalstack.local", name="Local user")
        db.add(u)
        db.flush()
    return u


@router.get("/ai/status")
def ai_status():
    return get_llm().status()


@router.get("/companies", response_model=list[CompanyOut])
def list_companies(db: Session = Depends(get_db)):
    return db.scalars(select(m.Company).order_by(m.Company.created_at)).all()


@router.post("/companies", response_model=CompanyOut, status_code=201)
def create_company(body: CompanyIn, db: Session = Depends(get_db)):
    base = slugify(body.name)
    slug, n = base, 1
    while db.scalar(select(m.Company.id).where(m.Company.slug == slug)):
        n += 1
        slug = f"{base}-{n}"
    c = m.Company(user_id=_default_user(db).id, slug=slug, **body.model_dump())
    db.add(c)
    db.commit()
    manager.sync_company(db, c)
    c.bootstrap_status, c.bootstrap_message = "running", "Queued"
    db.commit()
    run_bg(bootstrap_company, c.id)
    return c


@router.get("/companies/{company_id}", response_model=CompanyOut)
def read_company(company_id: int, db: Session = Depends(get_db)):
    return get_company(db, company_id)


@router.patch("/companies/{company_id}", response_model=CompanyOut)
def patch_company(company_id: int, body: CompanyPatch, regenerate: bool = False, db: Session = Depends(get_db)):
    c = get_company(db, company_id)
    if c.bootstrap_status == "running":
        raise Conflict("Company research is still running; try again shortly.")
    data = body.model_dump(exclude_unset=True, exclude_none=True)
    changed_ctx = any(k in data and data[k] != getattr(c, k) for k in CONTEXT_FIELDS)
    for k, v in data.items():
        setattr(c, k, v)
    if changed_ctx:
        c.context_version += 1
    db.commit()
    manager.sync_company(db, c)
    if changed_ctx and regenerate:  # changing context regenerates questions, competitors, sources and recommendations
        c.bootstrap_status, c.bootstrap_message = "running", "Queued"
        db.commit()
        run_bg(bootstrap_company, c.id, True)
    return c


@router.delete("/companies/{company_id}", status_code=204)
def delete_company(company_id: int, db: Session = Depends(get_db)):
    c = get_company(db, company_id)
    manager.unregister_company(c.id)
    db.delete(c)
    db.commit()


@router.post("/companies/{company_id}/regenerate", response_model=CompanyOut, status_code=202)
def regenerate(company_id: int, db: Session = Depends(get_db)):
    c = get_company(db, company_id)
    if c.bootstrap_status == "running":
        raise Conflict("Already running")
    c.bootstrap_status, c.bootstrap_message = "running", "Queued"
    db.commit()
    run_bg(bootstrap_company, c.id, True)
    return c


@router.get("/companies/{company_id}/profile", response_model=ProfileOut)
def read_profile(company_id: int, db: Session = Depends(get_db)):
    c = get_company(db, company_id)
    if not c.profile:
        raise AppError("Profile not generated yet. Run research first.", 404, "not_found")
    return c.profile


@router.patch("/companies/{company_id}/profile", response_model=ProfileOut)
def patch_profile(company_id: int, body: ProfilePatch, db: Session = Depends(get_db)):
    c = get_company(db, company_id)
    p = c.profile or m.CompanyProfile(company_id=c.id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    db.add(p)
    db.commit()
    return p


@router.post("/companies/{company_id}/research", response_model=ProfileOut)
def research(company_id: int, db: Session = Depends(get_db)):
    from ..crawling.fetcher import Fetcher
    from ..intelligence.research import research_company
    c = get_company(db, company_id)
    f = Fetcher()
    try:
        return research_company(db, c, f, get_llm())
    except RuntimeError as e:
        raise AppError(str(e), 502, "research_failed") from e
    finally:
        f.close()


@router.get("/companies/{company_id}/overview")
def read_overview(company_id: int, db: Session = Depends(get_db)):
    return overview(db, get_company(db, company_id))
