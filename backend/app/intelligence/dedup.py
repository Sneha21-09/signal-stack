import hashlib
import re

from ..crawling.urls import canonical_url

_STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "at", "by", "from", "is", "are", "as", "its", "it", "this", "that"}


def title_tokens(title: str) -> list[str]:
    # Google News titles end with " - Publisher"; drop that suffix before comparing.
    title = re.sub(r"\s[-|–—]\s[^-|–—]{2,60}$", "", title)
    return sorted({t for t in re.findall(r"[a-z0-9]+", title.lower()) if t not in _STOP and len(t) > 1})


def dedup_key(title: str, url: str = "") -> str:
    toks = " ".join(title_tokens(title))
    return hashlib.sha1((toks or canonical_url(url)).encode()).hexdigest()


def jaccard(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def find_duplicate(tokens: list[str], existing: list[tuple[int, list[str]]], threshold: float = 0.75) -> tuple[int | None, float]:
    """Return (id of best near-duplicate or None, best similarity). Similarity also drives the novelty score."""
    best_id, best = None, 0.0
    for sid, toks in existing:
        s = jaccard(tokens, toks)
        if s > best:
            best_id, best = sid, s
    return (best_id if best >= threshold else None), best
