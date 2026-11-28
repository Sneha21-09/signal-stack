"""Crawl -> detect new/changed content -> dedupe -> relevance filter -> classify -> score -> store with evidence."""
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..ai import services
from ..ai.provider import LLM, get_llm
from ..crawling.extract import added_sentences, extract_page
from ..crawling.feeds import FeedEntry, parse_feed
from ..crawling.fetcher import Fetcher
from ..crawling.urls import canonical_url, domain_of
from ..models import utcnow
from .context import company_ctx, terms
from .dedup import dedup_key, find_duplicate, title_tokens
from .heuristics import CATEGORY_BASE_RELEVANCE, classify, sentiment
from .scoring import evidence_strength, rank_score, recency_score, relevance_score, source_reliability

log = logging.getLogger("signalstack.pipeline")
MIN_RELEVANCE, MAX_AGE_DAYS, FEED_TYPES = 0.3, 120, ("feed", "news_query", "reddit_query")

INTERPRETATION = {  # heuristic readings; always labelled as such
    "regulation": "Regulatory developments like this may change compliance duties or market access; worth a legal/policy review.",
    "legal_risk": "Legal or fraud-related reporting can affect trust and carry cost; consider whether the same exposure applies to you.",
    "outage_security": "Reliability or security incidents shape customer confidence in the segment; check your own exposure.",
    "funding": "New capital or M&A may change the competitive balance or signal where investors see growth.",
    "pricing": "Pricing moves can reset customer expectations; compare against your own packaging.",
    "product_launch": "A launch may narrow your differentiation or reveal unmet needs the market is moving to fill.",
    "partnership": "Partnerships can open distribution or lock in channels; assess whether you are affected.",
    "expansion": "Expansion indicates where others see demand and may increase competition in those areas.",
    "leadership": "Leadership changes can foreshadow strategic shifts.",
    "hiring": "Hiring patterns can hint at investment priorities.",
    "technology": "Technology shifts may alter customer expectations or lower barriers for rivals.",
    "market_trend": "Market-level movement that may influence demand planning.",
    "customer_complaint": "Customers are voicing friction; if it concerns a competitor it may be an opening, if it concerns you it may be churn risk.",
    "customer_praise": "Positive sentiment shows what customers value; useful for messaging.",
    "internal_metric": "Computed from your uploaded data; verify the data period before acting.",
    "internal_risk": "Text in your own documents flags a possible problem; confirm with the data owner.",
}


@dataclass
class Cand:
    title: str
    url: str
    snippet: str
    published: datetime | None
    source: m.Source
    publisher: str = ""
    publisher_url: str = ""
    kind: str = "feed_item"


def score_signal(s: m.Signal, now: datetime | None = None):
    now = now or utcnow()
    s.recency = recency_score(s.published_at, now)
    snippet_len = max((len(e.snippet) for e in s.evidence), default=0)
    s.evidence_strength = evidence_strength(bool(s.published_at), bool(s.url), snippet_len, s.cluster_count, s.source_reliability, is_document=any(e.kind == "document" for e in s.evidence))
    s.rank_score = rank_score(s.strategic_relevance, s.impact, s.urgency, s.source_reliability, s.recency, s.novelty, s.evidence_strength)


def _existing(db: Session, company_id: int) -> list[tuple[int, list[str]]]:
    since = utcnow() - timedelta(days=90)
    rows = db.execute(select(m.Signal.id, m.Signal.title_tokens).where(m.Signal.company_id == company_id, m.Signal.first_seen >= since)).all()
    return [(r[0], r[1] or []) for r in rows]


def process(db: Session, c: m.Company, cand: Cand, kws: set[str], strong: set[str], existing: list, stats: dict) -> m.Signal | None:
    now = utcnow()
    if cand.published and (now - cand.published).days > MAX_AGE_DAYS:
        stats["stale"] += 1
        return None
    toks = title_tokens(cand.title)
    dup_id, sim = find_duplicate(toks, existing)
    if dup_id:
        sig = db.get(m.Signal, dup_id)
        if sig and not any(canonical_url(e.url) == canonical_url(cand.url) for e in sig.evidence):
            sig.evidence.append(m.Evidence(snippet=(cand.snippet or cand.title)[:600], url=cand.url, publisher=cand.publisher, published_at=cand.published))
            if domain_of(cand.publisher_url or cand.url) != domain_of(sig.url):
                sig.cluster_count += 1  # independent corroboration
            score_signal(sig)
        stats["duplicates"] += 1
        return None
    text = f"{cand.title}. {cand.snippet}"
    base = 0.45 if cand.kind == "page_change" else CATEGORY_BASE_RELEVANCE.get(cand.source.category, 0.2)
    relevance, hits = relevance_score(text, kws, strong, base)
    if relevance < MIN_RELEVANCE:
        stats["low_relevance"] += 1
        return None
    cls, impact, urgency = classify(text)
    sent = None
    if cand.source.category == "customers":
        sent = sentiment(text)
        if sent <= -0.2:
            cls, impact, urgency = "customer_complaint", max(impact, 0.6), max(urgency, 0.6)
        elif sent >= 0.4:
            cls, impact, urgency = "customer_praise", 0.4, 0.3
    reliability = source_reliability(cand.publisher_url, "page") if cand.publisher_url else cand.source.reliability
    when = cand.published or now
    pub = cand.publisher or domain_of(cand.url)
    if cand.kind == "page_change":
        fact = f"Content at {cand.url} changed. Newly added text: {cand.snippet[:400]}"
    else:
        fact = f'"{cand.title}" was published by {pub}' + (f" on {when:%Y-%m-%d}." if cand.published else " (publication date not provided).")
    sig = m.Signal(company_id=c.id, source_id=cand.source.id, category=cand.source.category, classification=cls, title=cand.title[:600], fact=fact, url=cand.url[:1000],
                   publisher=pub[:300], published_at=cand.published or (now if cand.kind == "page_change" else None), dedup_key=dedup_key(cand.title, cand.url), title_tokens=toks,
                   sentiment=sent, source_reliability=reliability, strategic_relevance=relevance, impact=impact, urgency=urgency, novelty=round(1 - sim, 2),
                   interpretation=INTERPRETATION.get(cls, ""), interpretation_by="heuristic" if cls in INTERPRETATION else "")
    sig.evidence.append(m.Evidence(snippet=(cand.snippet or cand.title)[:800], url=cand.url, publisher=pub, published_at=cand.published))
    score_signal(sig, now)
    db.add(sig)
    db.flush()
    existing.append((sig.id, toks))
    stats["new_signals"] += 1
    return sig


def crawl_source(db: Session, c: m.Company, src: m.Source, fetcher: Fetcher, run: m.CrawlRun, kws, strong, existing, stats) -> list[m.Signal]:
    res = fetcher.get(src.url)
    rec = m.CrawlRecord(run_id=run.id, source_id=src.id, url=src.url, status_code=res.status, error=res.error)
    src.last_checked, src.last_status_code = utcnow(), res.status
    src.robots_allowed = not res.blocked_by_robots
    new: list[m.Signal] = []
    if not res.ok:
        src.health = "blocked" if res.blocked_by_robots else "failed"
        src.health_detail = res.error
        stats["blocked" if res.blocked_by_robots else "failed"] += 1
        db.add(rec)
        return new
    src.health, src.health_detail = "ok", ""
    prev = db.scalars(select(m.CrawlRecord).where(m.CrawlRecord.source_id == src.id, m.CrawlRecord.error == "", m.CrawlRecord.content_hash != "").order_by(m.CrawlRecord.fetched_at.desc())).first()
    cands: list[Cand] = []
    if src.source_type in FEED_TYPES:
        entries: list[FeedEntry] = parse_feed(res.text)
        if not entries:
            src.health, src.health_detail = "degraded", "Feed returned no entries"
        rec.item_count = len(entries)
        rec.content_hash = hashlib.sha1("".join(e.link for e in entries).encode()).hexdigest() if entries else ""
        rec.changed = bool(prev) and prev.content_hash != rec.content_hash
        cands = [Cand(e.title, e.link, e.summary, e.published, src, e.publisher, e.publisher_url) for e in entries]
    else:
        page = extract_page(res.text, res.url)
        text = page.text[:60000]
        rec.content_text, rec.content_hash, rec.item_count = text, hashlib.sha1(text.encode()).hexdigest(), 1
        rec.changed = bool(prev) and prev.content_hash != rec.content_hash
        if rec.changed:  # first crawl only sets the baseline; later crawls report additions
            added = added_sentences(prev.content_text, text)
            if added:
                cands = [Cand(f"{domain_of(src.url)}: {added[0][:110]}", res.url, " ".join(added)[:800], page.published, src, domain_of(src.url), kind="page_change")]
    db.add(rec)
    db.flush()
    for cand in cands:
        if sig := process(db, c, cand, kws, strong, existing, stats):
            new.append(sig)
    rec.new_signals = len(new)
    stats["records"] += 1
    return new


def analyze(db: Session, c: m.Company, sigs: list[m.Signal], llm: LLM, limit: int = 15):
    """Optional AI refinement of the top new signals. Facts are never touched; only classification scores and interpretation."""
    top = sorted(sigs, key=lambda s: s.rank_score, reverse=True)[:limit]
    if not top or not llm.available():
        return
    items = [{"id": s.id, "category": s.category, "title": s.title, "evidence": s.evidence[0].snippet[:300] if s.evidence else "", "publisher": s.publisher} for s in top]
    ctx = company_ctx(db, c)
    by_id = {s.id: s for s in top}
    if labels := services.label_signals(llm, ctx, items):
        for lb in labels.labels:
            if s := by_id.get(lb.id):
                s.classification, s.impact, s.urgency = lb.classification[:32], lb.impact, lb.urgency
                score_signal(s)
    if interp := services.interpret_signals(llm, ctx, items):
        for it in interp.items:
            if (s := by_id.get(it.id)) and it.interpretation.strip():
                s.interpretation, s.interpretation_by = it.interpretation.strip(), llm.label


def run_crawl(db: Session, c: m.Company, kind: str = "manual", llm: LLM | None = None, source_ids: list[int] | None = None) -> m.CrawlRun:
    llm = llm or get_llm()
    run = m.CrawlRun(company_id=c.id, kind=kind)
    db.add(run)
    db.commit()
    stats = dict(sources=0, records=0, new_signals=0, duplicates=0, low_relevance=0, stale=0, failed=0, blocked=0)
    fetcher = Fetcher()
    try:
        srcs = [s for s in c.sources if s.status == "approved" and (not source_ids or s.id in source_ids)]
        stats["sources"] = len(srcs)
        kws, strong = terms(db, c)
        existing = _existing(db, c.id)
        new: list[m.Signal] = []
        for src in srcs:
            try:
                new += crawl_source(db, c, src, fetcher, run, kws, strong, existing, stats)
            except Exception as e:  # one bad source must not abort the run
                log.exception("source %s failed", src.id)
                src.health, src.health_detail = "failed", f"{type(e).__name__}: {e}"[:300]
                stats["failed"] += 1
            db.commit()
        analyze(db, c, new, llm)
        run.status = "done"
    except Exception as e:
        log.exception("crawl failed")
        run.status, run.error = "error", str(e)[:500]
    finally:
        fetcher.close()
        run.stats, run.finished_at = stats, utcnow()
        db.commit()
    return run


def audit_sources(db: Session, c: m.Company) -> dict:
    """Monthly source-health audit: re-check every approved source (robots + reachability) without ingesting content."""
    run = m.CrawlRun(company_id=c.id, kind="audit")
    db.add(run)
    db.commit()
    fetcher, counts = Fetcher(), {"ok": 0, "failed": 0, "blocked": 0, "degraded": 0}
    try:
        for s in [x for x in c.sources if x.status == "approved"]:
            r = fetcher.get(s.url)
            s.last_checked, s.last_status_code, s.robots_allowed = utcnow(), r.status, not r.blocked_by_robots
            if r.ok and s.source_type in FEED_TYPES and not parse_feed(r.text, 1):
                s.health, s.health_detail = "degraded", "Feed returned no entries"
            else:
                s.health, s.health_detail = ("ok", "") if r.ok else (("blocked" if r.blocked_by_robots else "failed"), r.error)
            counts[s.health] += 1
            db.add(m.CrawlRecord(run_id=run.id, source_id=s.id, url=s.url, status_code=r.status, error=r.error))
        run.status = "done"
    except Exception as e:
        run.status, run.error = "error", str(e)[:500]
    finally:
        fetcher.close()
        run.stats, run.finished_at = {"sources": sum(counts.values()), **counts}, utcnow()
        db.commit()
    return run.stats
