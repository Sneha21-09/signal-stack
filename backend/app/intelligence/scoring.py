"""Pure scoring functions. Source reliability, evidence strength and strategic relevance are kept separate."""
import math
import re
from datetime import datetime

from ..crawling.urls import domain_of

HIGH_TRUST_SUFFIX = (".gov", ".gov.in", ".gov.uk", ".edu", ".ac.in", ".ac.uk", ".nic.in", ".europa.eu")
TRUSTED_OUTLETS = {
    "reuters.com", "bloomberg.com", "ft.com", "wsj.com", "economist.com", "apnews.com", "bbc.com", "bbc.co.uk", "nytimes.com", "theguardian.com",
    "economictimes.indiatimes.com", "livemint.com", "business-standard.com", "thehindu.com", "indianexpress.com", "hindustantimes.com",
    "techcrunch.com", "theverge.com", "wired.com", "forbes.com", "cnbc.com", "inc42.com", "yourstory.com", "moneycontrol.com", "timeshighereducation.com",
    "insidehighered.com", "chronicle.com", "thepienews.com", "hbr.org", "mckinsey.com", "gartner.com", "nature.com", "science.org",
}
LOW_TRUST = {"reddit.com": 0.35, "quora.com": 0.3, "medium.com": 0.4, "substack.com": 0.4, "blogspot.com": 0.3, "wordpress.com": 0.3, "x.com": 0.3, "twitter.com": 0.3, "facebook.com": 0.25}
WEIGHTS = {"relevance": 0.25, "impact": 0.20, "urgency": 0.15, "credibility": 0.15, "recency": 0.15, "novelty": 0.10}


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def source_reliability(url: str, source_type: str = "page", own_site: bool = False) -> float:
    d = domain_of(url) if url.startswith("http") else url.lower()
    if d.endswith(HIGH_TRUST_SUFFIX):
        return 0.9
    if any(d == o or d.endswith("." + o) for o in TRUSTED_OUTLETS):
        return 0.8
    for k, v in LOW_TRUST.items():
        if d == k or d.endswith("." + k):
            return v
    if own_site:
        return 0.7  # authoritative for its own claims, but promotional
    if source_type == "reddit_query":
        return 0.35
    if source_type == "news_query":
        return 0.55  # aggregator; item-level score uses the real publisher
    return 0.5


def recency_score(published: datetime | None, now: datetime, half_life_days: float = 14.0) -> float:
    if not published:
        return 0.3
    age = max((now - published).total_seconds() / 86400, 0)
    return clamp(math.exp(-math.log(2) * age / half_life_days))


def evidence_strength(has_date: bool, has_url: bool, snippet_len: int, corroborations: int, reliability: float, is_document: bool = False) -> float:
    s = 0.15 + (0.2 if has_date else 0) + (0.15 if has_url or is_document else 0)
    s += min(snippet_len, 300) / 300 * 0.2
    s += min(max(corroborations - 1, 0), 3) * 0.08  # independent repeats raise confidence
    s += reliability * 0.1
    return clamp(s)


def rank_score(relevance: float, impact: float, urgency: float, credibility: float, recency: float, novelty: float, evidence: float) -> float:
    parts = dict(relevance=relevance, impact=impact, urgency=urgency, credibility=credibility, recency=recency, novelty=novelty)
    base = sum(WEIGHTS[k] * v for k, v in parts.items())
    return round(clamp(base * (0.7 + 0.3 * evidence)), 4)


def relevance_score(text: str, keywords: set[str], strong_terms: set[str], base: float = 0.0) -> tuple[float, list[str]]:
    """Strategic relevance: weak overlap with profile keywords, strong overlap with company/competitor names."""
    low = text.lower()
    toks = set(re.findall(r"[a-z0-9]+", low))
    hits = sorted(k for k in keywords if k in toks)
    strong = sorted(t for t in strong_terms if t and t in low)
    return clamp(base + min(len(hits), 6) * 0.06 + min(len(strong), 2) * 0.3), strong + hits
