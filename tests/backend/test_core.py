from datetime import datetime, timedelta

from app.crawling.extract import added_sentences, extract_page, pick_nav_links
from app.crawling.fetcher import parse_robots
from app.crawling.urls import canonical_url, normalize_company_url
from app.intelligence.dedup import find_duplicate, title_tokens
from app.intelligence.heuristics import classify, select_questions, sentiment
from app.intelligence.scoring import rank_score, recency_score, relevance_score, source_reliability

HTML = """<html><head><title>Acme</title><meta name="description" content="Acme helps students."/>
<link rel="alternate" type="application/rss+xml" href="/feed.xml"/>
<script type="application/ld+json">{"datePublished":"2026-11-01"}</script></head>
<body><nav>skip</nav><main><h1>Acme</h1><p>Acme launches a brand new platform for students today.</p>
<a href="/blog">Blog</a><a href="/pricing">Pricing</a><a href="https://other.com/blog">x</a></main></body></html>"""


def test_extract_page():
    p = extract_page(HTML, "https://acme.com/")
    assert p.title == "Acme" and p.feeds == ["https://acme.com/feed.xml"]
    assert p.published == datetime(2026, 11, 1) and "skip" not in p.text
    assert [h for _, h in pick_nav_links(p, "https://acme.com/")] == ["https://acme.com/blog", "https://acme.com/pricing"]


def test_added_sentences():
    old = "We offer admissions counselling for students. Our team is based in Delhi."
    new = old + " We now launch a new scholarship programme for engineering students."
    assert added_sentences(old, new) == ["We now launch a new scholarship programme for engineering students."]


def test_urls():
    assert canonical_url("https://www.X.com/a/?utm_source=z&id=1#frag") == "https://x.com/a?id=1"
    assert normalize_company_url("Example.com") == "https://example.com/"


def test_robots():
    rp = parse_robots("User-agent: *\nDisallow: /private\nCrawl-delay: 3", 200)
    assert rp.can_fetch("bot", "https://a.com/x") and not rp.can_fetch("bot", "https://a.com/private/1")
    assert not parse_robots("", 403).can_fetch("bot", "https://a.com/")
    assert not parse_robots("", 503).can_fetch("bot", "https://a.com/")
    assert parse_robots("", 404).can_fetch("bot", "https://a.com/")


def test_dedup_ignores_publisher_suffix():
    a = title_tokens("Acme raises $10M in Series A - TechCrunch")
    b = title_tokens("Acme raises $10M in Series A - Mint")
    c = title_tokens("Globex opens new campus")
    assert find_duplicate(a, [(1, c), (2, b)])[0] == 2
    assert find_duplicate(a, [(1, c)])[0] is None


def test_scoring():
    now = datetime(2026, 11, 28)
    assert recency_score(now, now) > 0.99 > recency_score(now - timedelta(days=14), now) > 0.49
    assert source_reliability("https://www.reuters.com/x") > source_reliability("https://reddit.com/r/x") 
    assert source_reliability("https://ugc.gov.in/") == 0.9
    hi = rank_score(0.9, 0.8, 0.8, 0.8, 1, 1, 0.9)
    lo = rank_score(0.2, 0.3, 0.3, 0.3, 0.2, 0.5, 0.3)
    assert 0 <= lo < hi <= 1
    s, hits = relevance_score("Acme launches new tool", {"tool"}, {"acme"})
    assert s > 0.3 and "acme" in hits


def test_heuristics():
    assert classify("RBI issues new compliance guideline")[0] == "regulation"
    assert classify("Startup raises Series B funding")[0] == "funding"
    assert sentiment("terrible slow refund, worst") < 0 < sentiment("great and helpful")
    qs = select_questions("MeetUniversity", "Education", "university admissions for students")
    assert len(qs) == 10 and any("students" in q["text"] for q in qs)
