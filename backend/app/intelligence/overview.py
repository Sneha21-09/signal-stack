from collections import Counter
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models as m
from ..models import utcnow
from .briefs import OPP, RISK


def _sig(s: m.Signal) -> dict:
    return {"id": s.id, "title": s.title, "category": s.category, "classification": s.classification, "rank_score": s.rank_score, "url": s.url, "publisher": s.publisher,
            "published_at": s.published_at, "interpretation": s.interpretation, "interpretation_by": s.interpretation_by}


def overview(db: Session, c: m.Company) -> dict:
    now = utcnow()
    week, two_weeks = now - timedelta(days=7), now - timedelta(days=14)
    q = lambda *w: db.scalar(select(func.count()).select_from(m.Signal).where(m.Signal.company_id == c.id, *w)) or 0
    live = m.Signal.status != "dismissed"
    recent = db.scalars(select(m.Signal).where(m.Signal.company_id == c.id, live, m.Signal.first_seen >= two_weeks).order_by(m.Signal.rank_score.desc()).limit(60)).all()
    all_sig = db.execute(select(m.Signal.category, m.Signal.first_seen, m.Signal.source_reliability, m.Signal.evidence_strength).where(m.Signal.company_id == c.id, live)).all()
    by_cat = Counter(r[0] for r in all_sig)
    weeks = Counter()
    for _, first, *_ in all_sig:
        weeks[(now - first).days // 7] += 1
    trend = [{"week": f"-{i}w" if i else "this week", "signals": weeks.get(i, 0)} for i in range(5, -1, -1)]
    srcs = c.sources
    approved = [s for s in srcs if s.status == "approved"]
    last_run = db.scalars(select(m.CrawlRun).where(m.CrawlRun.company_id == c.id, m.CrawlRun.kind != "audit").order_by(m.CrawlRun.started_at.desc())).first()
    last_brief = db.scalars(select(m.Brief).where(m.Brief.company_id == c.id).order_by(m.Brief.created_at.desc())).first()
    logs = db.scalars(select(m.ExecutionLog).where(m.ExecutionLog.company_id == c.id).order_by(m.ExecutionLog.started_at.desc()).limit(6)).all()
    activity = [{"when": l.started_at, "label": f"{l.job_type.replace('_', ' ')} ({l.trigger}): {l.status}", "detail": l.message} for l in logs]
    activity += [{"when": r.started_at, "label": f"Crawl ({r.kind}): {r.status}", "detail": f"{r.stats.get('new_signals', 0)} new signals from {r.stats.get('sources', 0)} sources"} for r in
                 db.scalars(select(m.CrawlRun).where(m.CrawlRun.company_id == c.id).order_by(m.CrawlRun.started_at.desc()).limit(5)).all()]
    activity.sort(key=lambda a: a["when"], reverse=True)
    return {
        "kpis": {"signals_7d": q(live, m.Signal.first_seen >= week), "signals_total": sum(by_cat.values()), "sources_approved": len(approved), "sources_suggested": sum(1 for s in srcs if s.status == "suggested"),
                 "sources_unhealthy": sum(1 for s in approved if s.health in ("failed", "blocked", "degraded")), "competitors": sum(1 for x in c.competitors if x.status == "approved"),
                 "avg_source_reliability": round(sum(s.reliability for s in approved) / len(approved), 2) if approved else None,
                 "avg_evidence_strength": round(sum(r[3] for r in all_sig) / len(all_sig), 2) if all_sig else None,
                 "last_crawl": last_run.finished_at if last_run else None, "last_brief": last_brief.created_at if last_brief else None},
        "important": [_sig(s) for s in recent[:5]],
        "opportunities": [_sig(s) for s in recent if s.classification in OPP][:4],
        "risks": [_sig(s) for s in recent if s.classification in RISK][:4],
        "by_category": [{"category": k, "signals": by_cat.get(k, 0)} for k in ("customers", "competitors", "market", "internal")],
        "trend": trend, "activity": activity[:8],
        "source_health": dict(Counter(s.health for s in approved)),
    }
