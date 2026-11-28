"""Setup / regeneration orchestration: research -> interview -> competitors -> sources."""
import logging

from sqlalchemy.orm import Session

from .. import models as m
from ..ai.provider import get_llm
from ..crawling.fetcher import Fetcher
from .competitors import discover_competitors
from .discovery import discover_sources
from .interview import create_interview
from .research import crawl_site, research_company

log = logging.getLogger("signalstack.bootstrap")


def bootstrap_company(db: Session, company_id: int, regenerate: bool = False):
    c = db.get(m.Company, company_id)
    if not c:
        return
    llm, fetcher, notes = get_llm(), Fetcher(), []
    c.bootstrap_status, c.bootstrap_message = "running", "Researching website"
    db.commit()
    try:
        if regenerate:
            # Context changed: drop stale machine suggestions; anything the user approved or added by hand is kept.
            for comp in [x for x in c.competitors if x.status == "suggested" and x.origin != "manual"]:
                db.delete(comp)
            for s in [x for x in c.sources if x.status == "suggested" and x.origin != "manual"]:
                db.delete(s)
            db.commit()
            db.refresh(c)
        pages, _, err = crawl_site(fetcher, c.url)
        try:
            research_company(db, c, fetcher, llm, pages or [])
        except RuntimeError as e:
            notes.append(str(e))
        steps = [("Generating interview", lambda: create_interview(db, c, llm)), ("Discovering competitors", lambda: discover_competitors(db, c, fetcher, llm)),
                 ("Discovering sources", lambda: discover_sources(db, c, fetcher, llm))]
        for label, fn in steps:
            c.bootstrap_message = label
            db.commit()
            try:
                fn()
            except Exception as e:
                log.exception(label)
                notes.append(f"{label} failed: {e}"[:200])
                db.rollback()
        if not llm.available():
            notes.append(f"No AI provider reachable ({llm.provider}); heuristic mode used. Competitors come only from your interview answers or manual entry.")
        c.bootstrap_status, c.bootstrap_message = "done", " ".join(notes)
    except Exception as e:
        log.exception("bootstrap failed")
        db.rollback()
        c = db.get(m.Company, company_id)
        c.bootstrap_status, c.bootstrap_message = "error", str(e)[:300]
    finally:
        fetcher.close()
        db.commit()
