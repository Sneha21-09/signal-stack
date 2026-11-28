from collections import Counter

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai.provider import get_llm
from ..crawling.fetcher import Fetcher
from ..db import get_db
from ..errors import Conflict
from ..intelligence.competitors import discover_competitors
from ..intelligence.discovery import add_source, discover_sources
from ..intelligence.documents import delete_document, ingest
from ..intelligence.pipeline import run_crawl
from ..schemas import (CompetitorIn, CompetitorOut, CompetitorPatch, CrawlRunOut, DocumentOut, Page, SignalDetail, SignalOut, SignalPatch, SourceIn, SourceOut, SourcePatch)
from ..tasks import run_bg
from .common import get_company, get_or_404, paginate

router = APIRouter()


# ---- competitors ----
@router.get("/companies/{cid}/competitors", response_model=list[CompetitorOut])
def list_competitors(cid: int, db: Session = Depends(get_db)):
    return db.scalars(select(m.Competitor).where(m.Competitor.company_id == cid).order_by(m.Competitor.status, m.Competitor.name)).all()


@router.post("/companies/{cid}/competitors", response_model=CompetitorOut, status_code=201)
def add_competitor(cid: int, body: CompetitorIn, db: Session = Depends(get_db)):
    c = get_company(db, cid)
    if any(x.name.lower() == body.name.strip().lower() for x in c.competitors):
        raise Conflict("Competitor already exists")
    comp = m.Competitor(company_id=cid, name=body.name.strip(), url=body.url, rationale=body.rationale, origin="manual", status="approved")
    db.add(comp)
    db.commit()
    return comp


@router.post("/companies/{cid}/competitors/discover", response_model=list[CompetitorOut])
def discover_comps(cid: int, db: Session = Depends(get_db)):
    c, f = get_company(db, cid), Fetcher()
    try:
        discover_competitors(db, c, f, get_llm())
    finally:
        f.close()
    return db.scalars(select(m.Competitor).where(m.Competitor.company_id == cid)).all()


@router.patch("/competitors/{comp_id}", response_model=CompetitorOut)
def patch_competitor(comp_id: int, body: CompetitorPatch, db: Session = Depends(get_db)):
    comp = get_or_404(db, m.Competitor, comp_id, "Competitor")
    for k, v in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(comp, k, v)
    db.commit()
    return comp


@router.delete("/competitors/{comp_id}", status_code=204)
def delete_competitor(comp_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, m.Competitor, comp_id, "Competitor"))
    db.commit()


# ---- sources ----
@router.get("/companies/{cid}/sources", response_model=Page[SourceOut])
def list_sources(cid: int, status: str | None = None, category: str | None = None, health: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    get_company(db, cid)
    stmt = select(m.Source).where(m.Source.company_id == cid)
    for col, val in ((m.Source.status, status), (m.Source.category, category), (m.Source.health, health)):
        if val:
            stmt = stmt.where(col == val)
    return paginate(db, stmt.order_by(m.Source.category, m.Source.reliability.desc()), page, page_size)


@router.post("/companies/{cid}/sources", response_model=SourceOut, status_code=201)
def create_source(cid: int, body: SourceIn, db: Session = Depends(get_db)):
    c = get_company(db, cid)
    s = add_source(db, c, body.category, body.source_type, body.name, body.url, body.why_it_matters or "Added manually.", "manual")
    if not s:
        raise Conflict("Source URL already exists")
    s.status = "approved"
    db.commit()
    return s


@router.post("/companies/{cid}/sources/discover")
def discover(cid: int, db: Session = Depends(get_db)):
    c, f = get_company(db, cid), Fetcher()
    try:
        return {"added": discover_sources(db, c, f, get_llm())}
    finally:
        f.close()


@router.post("/companies/{cid}/sources/bulk")
def bulk_status(cid: int, body: dict, db: Session = Depends(get_db)):
    """Body: {"ids": [..], "status": "approved|rejected|suggested"}"""
    st = body.get("status")
    if st not in ("approved", "rejected", "suggested"):
        from ..errors import AppError
        raise AppError("status must be approved, rejected or suggested")
    n = 0
    for s in db.scalars(select(m.Source).where(m.Source.company_id == cid, m.Source.id.in_(body.get("ids", [])))).all():
        s.status, n = st, n + 1
    db.commit()
    return {"updated": n}


@router.patch("/sources/{sid}", response_model=SourceOut)
def patch_source(sid: int, body: SourcePatch, db: Session = Depends(get_db)):
    s = get_or_404(db, m.Source, sid, "Source")
    for k, v in body.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(s, k, v)
    db.commit()
    return s


@router.delete("/sources/{sid}", status_code=204)
def delete_source(sid: int, db: Session = Depends(get_db)):
    s = get_or_404(db, m.Source, sid, "Source")
    db.query(m.Signal).filter(m.Signal.source_id == sid).update({"source_id": None})
    db.query(m.CrawlRecord).filter(m.CrawlRecord.source_id == sid).update({"source_id": None})
    db.delete(s)
    db.commit()


@router.post("/sources/{sid}/check", response_model=SourceOut)
def check_source(sid: int, db: Session = Depends(get_db)):
    """Health check: robots.txt + reachability, no ingestion."""
    from ..intelligence.pipeline import FEED_TYPES
    from ..crawling.feeds import parse_feed
    from ..models import utcnow
    s = get_or_404(db, m.Source, sid, "Source")
    f = Fetcher()
    try:
        r = f.get(s.url)
    finally:
        f.close()
    s.last_checked, s.last_status_code, s.robots_allowed = utcnow(), r.status, not r.blocked_by_robots
    if r.ok and s.source_type in FEED_TYPES and not parse_feed(r.text, 1):
        s.health, s.health_detail = "degraded", "Feed returned no entries"
    else:
        s.health, s.health_detail = ("ok", "") if r.ok else (("blocked" if r.blocked_by_robots else "failed"), r.error)
    db.commit()
    return s


# ---- crawl ----
@router.post("/companies/{cid}/crawl", status_code=202)
def start_crawl(cid: int, db: Session = Depends(get_db)):
    c = get_company(db, cid)
    if not any(s.status == "approved" for s in c.sources):
        raise Conflict("No approved sources. Approve sources first.")
    run_bg(lambda d, i: run_crawl(d, d.get(m.Company, i), "manual"), cid)
    return {"status": "started", "message": "Crawl running in the background; see crawl runs for progress."}


@router.get("/companies/{cid}/crawl-runs", response_model=Page[CrawlRunOut])
def crawl_runs(cid: int, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    get_company(db, cid)
    return paginate(db, select(m.CrawlRun).where(m.CrawlRun.company_id == cid).order_by(m.CrawlRun.started_at.desc()), page, page_size)


# ---- signals ----
@router.get("/companies/{cid}/signals", response_model=Page[SignalOut])
def list_signals(cid: int, category: str | None = None, classification: str | None = None, status: str | None = None, q: str | None = None, min_score: float = Query(0, ge=0, le=1),
                 sort: str = Query("rank", pattern="^(rank|recent)$"), include_dismissed: bool = False, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), db: Session = Depends(get_db)):
    get_company(db, cid)
    stmt = select(m.Signal).where(m.Signal.company_id == cid, m.Signal.rank_score >= min_score)
    if category:
        stmt = stmt.where(m.Signal.category == category)
    if classification:
        stmt = stmt.where(m.Signal.classification == classification)
    if status:
        stmt = stmt.where(m.Signal.status == status)
    elif not include_dismissed:
        stmt = stmt.where(m.Signal.status != "dismissed")
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(m.Signal.title.ilike(like), m.Signal.fact.ilike(like), m.Signal.publisher.ilike(like)))
    order = m.Signal.rank_score.desc() if sort == "rank" else m.Signal.first_seen.desc()
    return paginate(db, stmt.order_by(order, m.Signal.id.desc()), page, page_size)


@router.get("/signals/{sid}", response_model=SignalDetail)
def read_signal(sid: int, db: Session = Depends(get_db)):
    return get_or_404(db, m.Signal, sid, "Signal")


@router.patch("/signals/{sid}", response_model=SignalOut)
def patch_signal(sid: int, body: SignalPatch, db: Session = Depends(get_db)):
    s = get_or_404(db, m.Signal, sid, "Signal")
    s.status = body.status
    db.commit()
    return s


# ---- signal stack ----
@router.get("/companies/{cid}/stack")
def stack(cid: int, db: Session = Depends(get_db)):
    c = get_company(db, cid)
    out = []
    for cat, blurb in (("customers", "Complaints, needs, sentiment and unmet demand"), ("competitors", "Competitor launches, pricing, funding and page changes"),
                       ("market", "Regulatory, economic, industry and technology developments"), ("internal", "Your uploaded files and own-site changes")):
        sigs = db.scalars(select(m.Signal).where(m.Signal.company_id == cid, m.Signal.category == cat, m.Signal.status != "dismissed").order_by(m.Signal.rank_score.desc())).all()
        srcs = [s for s in c.sources if s.category == cat]
        sent = [s.sentiment for s in sigs if s.sentiment is not None]
        entry = {"category": cat, "description": blurb, "signal_count": len(sigs), "top_signals": [SignalOut.model_validate(s).model_dump() for s in sigs[:3]],
                 "classifications": dict(Counter(s.classification for s in sigs).most_common(5)), "sources_approved": sum(1 for s in srcs if s.status == "approved"), "sources_suggested": sum(1 for s in srcs if s.status == "suggested"),
                 "monitoring": [s.name for s in srcs if s.status == "approved"][:8], "sufficient": len(sigs) >= 2}
        if cat == "customers":
            entry["avg_sentiment"] = round(sum(sent) / len(sent), 2) if sent else None
            entry["complaints"] = sum(1 for s in sigs if s.classification == "customer_complaint")
        if cat == "competitors":
            entry["competitors_tracked"] = sum(1 for x in c.competitors if x.status == "approved")
        if cat == "internal":
            entry["documents"] = db.query(m.Document).filter(m.Document.company_id == cid).count()
        if not entry["sufficient"]:
            entry["note"] = "Insufficient data: " + ("upload CSV, Excel, PDF or TXT files." if cat == "internal" else "approve sources and run a crawl.")
        out.append(entry)
    return out


# ---- documents ----
@router.get("/companies/{cid}/documents", response_model=list[DocumentOut])
def list_documents(cid: int, db: Session = Depends(get_db)):
    return db.scalars(select(m.Document).where(m.Document.company_id == cid).order_by(m.Document.uploaded_at.desc())).all()


@router.post("/companies/{cid}/documents", response_model=DocumentOut, status_code=201)
async def upload_document(cid: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    c = get_company(db, cid)
    data = await file.read()
    return ingest(db, c, file.filename or "upload", file.content_type or "", data)


@router.delete("/documents/{did}", status_code=204)
def remove_document(did: int, db: Session = Depends(get_db)):
    delete_document(db, get_or_404(db, m.Document, did, "Document"))
