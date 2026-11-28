import os
import tempfile
from datetime import datetime, timezone
from email.utils import format_datetime

_tmp = tempfile.mkdtemp()
os.environ.update(DATABASE_URL=f"sqlite:///{_tmp}/test.db", SCHEDULER_ENABLED="false", AI_PROVIDER="none", CRAWL_MIN_INTERVAL="0")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.crawling.fetcher import FetchResult, Fetcher  # noqa: E402

HOME = """<html><head><title>Acme Learning</title><meta name="description" content="Acme helps students apply to universities abroad."/></head>
<body><main><h1>Acme Learning</h1><h2>Admissions counselling</h2><h2>Scholarship finder</h2><a href="/blog">Blog</a><a href="/pricing">Pricing</a></main></body></html>"""


def rss(items):
    now = format_datetime(datetime.now(timezone.utc))
    body = "".join(f"<item><title>{t}</title><link>{l}</link><pubDate>{now}</pubDate><source url='{su}'>{s}</source></item>" for t, l, s, su in items)
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>{body}</channel></rss>'


FEED = rss([
    ("Acme Learning launches AI scholarship finder for students - Economic Times", "https://news.example/a1", "Economic Times", "https://economictimes.indiatimes.com"),
    ("Acme Learning launches AI scholarship finder for students - Mint", "https://news.example/a2", "Mint", "https://livemint.com"),
    ("Students complain about slow refund from Acme Learning", "https://forum.example/a3", "Reddit", "https://reddit.com"),
    ("Cricket final draws record crowd", "https://sports.example/a4", "Sports Daily", "https://sports.example"),
])


def fake_get(self, url):
    if "news.google" in url or "bing.com" in url or "reddit.com" in url:
        return FetchResult(url, 200, FEED, "application/rss+xml")
    return FetchResult(url, 200, HOME, "text/html")


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(Fetcher, "get", fake_get)
    import app.api.companies as ac
    import app.api.intel as ai_
    import app.api.briefs as ab
    from app.db import SessionLocal

    def sync(fn, *args):
        db = SessionLocal()
        try:
            fn(db, *args)
        finally:
            db.close()

    for mod in (ac, ai_, ab):
        monkeypatch.setattr(mod, "run_bg", sync)
    from app.main import app
    with TestClient(app) as c:
        yield c
