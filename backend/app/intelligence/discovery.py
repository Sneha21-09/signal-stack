"""Dynamic source discovery: own-site pages/feeds, query-based news/community feeds, competitor pages, AI-recommended (verified) sources."""
from urllib.parse import quote_plus

from sqlalchemy.orm import Session

from .. import models as m
from ..ai import services
from ..ai.provider import LLM
from ..crawling.extract import extract_page, pick_nav_links
from ..crawling.fetcher import Fetcher
from ..crawling.urls import canonical_url, domain_of
from .context import company_ctx
from .scoring import source_reliability

REGION = {"Asia/Kolkata": "IN", "Asia/Calcutta": "IN", "Europe/London": "GB", "Australia/Sydney": "AU", "Asia/Singapore": "SG", "America/Toronto": "CA"}


def google_news(q: str, cc: str) -> str:
    return f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-{cc}&gl={cc}&ceid={cc}:en"


def bing_news(q: str) -> str:
    return f"https://www.bing.com/news/search?q={quote_plus(q)}&format=rss"


def reddit_search(q: str) -> str:
    return f"https://www.reddit.com/search.rss?q={quote_plus(q)}&sort=new"


def add_source(db: Session, c: m.Company, category: str, stype: str, name: str, url: str, why: str, origin: str = "heuristic") -> m.Source | None:
    existing = {canonical_url(s.url) for s in c.sources}
    if canonical_url(url) in existing:
        return None
    s = m.Source(company_id=c.id, category=category, source_type=stype, name=name[:300], url=url[:1000], why_it_matters=why, origin=origin,
                 reliability=source_reliability(url, stype, own_site=origin == "company_site"))
    db.add(s)
    c.sources.append(s)
    return s


def query_plan(c: m.Company, topic: str, competitors: list[m.Competitor]) -> list[tuple[str, str, str, str, str]]:
    """(category, source_type, name, url, why) tuples for query-based sources."""
    cc = REGION.get(c.timezone, "US")
    n = c.name
    plan = [
        ("customers", "news_query", f"News: {n} reviews & complaints", google_news(f'"{n}" (reviews OR complaints OR problems OR refund)', cc), f"Public customer sentiment and complaints about {n}; reveals unmet needs and reputation risk."),
        ("customers", "reddit_query", f"Reddit: mentions of {n}", reddit_search(f'"{n}"'), f"Unfiltered community discussion about {n}. Lower reliability, but earliest signal of customer frustration."),
        ("customers", "news_query", f"Bing News: {n} reviews", bing_news(f'"{n}" reviews'), "Second index of customer-facing coverage, used to corroborate and catch what Google News misses."),
        ("market", "news_query", f"News: {n} coverage", google_news(f'"{n}"', cc), f"Press coverage of {n} itself, including partnerships, funding and reputation."),
        ("market", "news_query", f"Bing News: {n} coverage", bing_news(f'"{n}"'), f"Corroborating press coverage of {n}."),
    ]
    for label, q, why in [
        ("regulation & policy", f"{topic} (regulation OR policy OR law OR government)", f"Regulatory change in {topic} can alter your costs, eligibility rules and risk exposure."),
        ("market trends", f"{topic} (market OR trends OR demand OR report)", f"Demand and market-size shifts in {topic} inform positioning and planning."),
        ("technology", f"{topic} (technology OR AI OR innovation)", f"Technology shifts in {topic} that competitors or customers may adopt."),
        ("funding & M&A", f"{topic} (funding OR acquisition OR raises OR investment)", f"Capital flowing into {topic} signals which rivals and models are gaining strength."),
        ("economic conditions", f"{topic} (economy OR inflation OR budget OR spending)", f"Macroeconomic conditions that affect customer spending in {topic}."),
    ]:
        plan.append(("market", "news_query", f"News: {topic} {label}", google_news(q, cc), why))
    plan.append(("market", "news_query", f"Bing News: {topic} industry", bing_news(f"{topic} industry news"), f"Corroborating industry coverage for {topic}."))
    for comp in [x for x in competitors if x.status != "rejected"][:6]:
        plan.append(("competitors", "news_query", f"News: {comp.name}", google_news(f'"{comp.name}"', cc), f"Press coverage of competitor {comp.name}: launches, pricing, funding and leadership moves."))
        plan.append(("competitors", "news_query", f"Bing News: {comp.name}", bing_news(f'"{comp.name}" announces OR launches OR partnership'), f"Corroborating coverage of {comp.name}'s announcements."))
        if comp.url and comp.url_verified:
            plan.append(("competitors", "page", f"{comp.name} website", comp.url, f"{comp.name}'s own homepage; content changes can reveal repositioning, pricing or product changes."))
    return plan


def discover_sources(db: Session, c: m.Company, fetcher: Fetcher, llm: LLM, site_pages: list[dict] | None = None) -> int:
    added = 0
    topic = c.industry or (c.profile.keywords[0] if c.profile and c.profile.keywords else c.name)
    # 1. own site: homepage, relevant sections, discovered feeds
    home = fetcher.get(c.url)
    if home.ok:
        hp = extract_page(home.text, home.url)
        for feed in hp.feeds[:3]:
            added += bool(add_source(db, c, "internal", "feed", f"{c.name} feed ({domain_of(feed)})", feed, f"Official {c.name} feed: first-party announcements and content.", "company_site"))
        added += bool(add_source(db, c, "internal", "page", f"{c.name} homepage", home.url, "Tracks changes to your own positioning and messaging.", "company_site"))
        for text, href in pick_nav_links(hp, home.url, 6):
            added += bool(add_source(db, c, "internal", "page", f"{c.name}: {text[:60] or href}", href, "Own-site section monitored for content changes (pricing, product, press).", "company_site"))
    # 2. query-based news/community feeds + competitor pages
    for cat, stype, name, url, why in query_plan(c, topic, c.competitors):
        added += bool(add_source(db, c, cat, stype, name, url, why))
    # 3. AI-recommended authoritative sources: kept only if they actually resolve
    rec = services.recommend_sources(llm, company_ctx(db, c), [x.name for x in c.competitors])
    for s in (rec.sources if rec else []):
        if not s.url.startswith("http") or canonical_url(s.url) in {canonical_url(x.url) for x in c.sources}:
            continue
        r = fetcher.get(s.url)
        if r.ok:
            stype = "feed" if any(t in r.content_type for t in ("xml", "rss", "atom")) or r.text.lstrip().startswith("<?xml") else "page"
            added += bool(add_source(db, c, s.category, stype, s.name, r.url, s.why_it_matters, "ai"))
    db.commit()
    return added
