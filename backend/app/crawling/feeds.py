from dataclasses import dataclass
from datetime import datetime, timezone

import feedparser

from .extract import strip_html


@dataclass
class FeedEntry:
    title: str
    link: str
    summary: str
    published: datetime | None
    publisher: str = ""
    publisher_url: str = ""


def _dt(struct) -> datetime | None:
    if not struct:
        return None
    return datetime(*struct[:6], tzinfo=timezone.utc).replace(tzinfo=None)


def parse_feed(text: str, limit: int = 40) -> list[FeedEntry]:
    parsed = feedparser.parse(text)
    out = []
    for e in parsed.entries[:limit]:
        title = strip_html(e.get("title", ""))
        link = e.get("link", "")
        if not title or not link:
            continue
        src = e.get("source") or {}  # Google News exposes the real publisher here
        publisher = src.get("title", "") if isinstance(src, dict) else ""
        summary = strip_html(e.get("summary", ""))
        if summary.lower().startswith(title.lower()[:40]):  # Google News repeats the title as summary
            summary = ""
        out.append(FeedEntry(title, link, summary[:600], _dt(e.get("published_parsed") or e.get("updated_parsed")), publisher, src.get("href", "") if isinstance(src, dict) else ""))
    return out
