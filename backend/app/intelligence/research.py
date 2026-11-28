from datetime import datetime

from sqlalchemy.orm import Session

from .. import models as m
from ..ai import services
from ..ai.provider import LLM
from ..crawling.extract import Page, extract_page, pick_nav_links
from ..crawling.fetcher import Fetcher
from ..models import utcnow
from .context import company_ctx
from .heuristics import keywords_from


def crawl_site(fetcher: Fetcher, url: str, max_pages: int = 5) -> tuple[list[dict], Page | None, str]:
    """Fetch homepage + a few relevant same-site pages. Returns (pages, homepage Page, error)."""
    home = fetcher.get(url)
    if not home.ok:
        return [], None, home.error or f"HTTP {home.status}"
    hp = extract_page(home.text, home.url)
    pages = [{"url": home.url, "title": hp.title, "text": hp.text, "description": hp.description, "headings": hp.headings}]
    for _, href in pick_nav_links(hp, home.url, max_pages - 1):
        r = fetcher.get(href)
        if r.ok:
            p = extract_page(r.text, r.url)
            pages.append({"url": r.url, "title": p.title, "text": p.text, "description": p.description, "headings": p.headings})
    return pages, hp, ""


def research_company(db: Session, c: m.Company, fetcher: Fetcher, llm: LLM, pages: list[dict] | None = None) -> m.CompanyProfile:
    err = ""
    if pages is None:
        pages, _, err = crawl_site(fetcher, c.url)
    p = c.profile or m.CompanyProfile(company_id=c.id)
    c.profile = p
    db.add(p)
    p.researched_at = utcnow()
    p.source_urls = [x["url"] for x in pages]
    if not pages:
        p.generated_by = "unavailable"
        p.summary = p.summary or ""
        p.facts = []
        db.flush()
        raise RuntimeError(f"Could not research {c.url}: {err}. Fill in the profile manually.")
    # Verified facts = what the pages themselves say (title / meta description), each with its URL.
    p.facts = [{"text": x["description"] or x["title"], "url": x["url"]} for x in pages if x["description"] or x["title"]][:8]
    out = services.research_company(llm, company_ctx(db, c), pages)
    if out:
        p.summary, p.positioning, p.products, p.customers = out.summary, out.positioning, out.products[:10], out.customers[:10]
        p.keywords = [k.lower() for k in out.keywords][:15]
        p.generated_by = llm.label
    else:
        home = pages[0]
        p.summary = home["description"] or home["text"][:400]
        p.positioning = home["title"]
        p.products = [h for h in {h: 1 for x in pages for h in x["headings"]} if 3 < len(h) < 60][:8]
        p.customers = []
        p.keywords = keywords_from(" ".join([c.industry, c.context] + [x["title"] + " " + x["description"] for x in pages] + [h for x in pages for h in x["headings"]]), 15)
        p.generated_by = "heuristic (extracted from site metadata, no AI provider)"
    db.commit()
    return p
