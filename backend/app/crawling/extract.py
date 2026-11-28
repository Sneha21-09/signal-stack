"""HTML -> structured page data. Pure functions (no network)."""
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from .urls import absolute, canonical_url, same_site

NAV_KEYWORDS = ("blog", "news", "press", "newsroom", "media", "careers", "jobs", "pricing", "about", "product", "solution", "changelog", "release", "investor", "resources", "events", "case-stud", "customers", "partners")


@dataclass
class Page:
    title: str = ""
    description: str = ""
    text: str = ""
    headings: list[str] = field(default_factory=list)
    links: list[tuple[str, str]] = field(default_factory=list)  # (anchor text, absolute href)
    feeds: list[str] = field(default_factory=list)
    published: datetime | None = None
    noindex: bool = False


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    value = value.strip().replace("Z", "+0000")
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S %Z"):
        try:
            d = datetime.strptime(value, fmt)
        except ValueError:
            continue
        if d.tzinfo:
            d = d.astimezone(timezone.utc).replace(tzinfo=None)
        return d
    return None


def _published(soup: BeautifulSoup) -> datetime | None:
    for attrs in ({"property": "article:published_time"}, {"name": "date"}, {"itemprop": "datePublished"}):
        m = soup.find("meta", attrs=attrs)
        if m and m.get("content") and (d := parse_date(m["content"])):
            return d
    t = soup.find("time", attrs={"datetime": True})
    if t and (d := parse_date(t["datetime"])):
        return d
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
        except (ValueError, TypeError):
            continue
        for item in data if isinstance(data, list) else [data]:
            if isinstance(item, dict) and (d := parse_date(item.get("datePublished"))):
                return d
    return None


def extract_page(html: str, base_url: str) -> Page:
    soup = BeautifulSoup(html, "html.parser")
    page = Page()
    page.title = soup.title.get_text(strip=True) if soup.title else ""
    md = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
    page.description = (md.get("content") or "").strip() if md else ""
    robots = soup.find("meta", attrs={"name": "robots"})
    page.noindex = bool(robots and "noindex" in (robots.get("content") or "").lower())
    page.published = _published(soup)
    for link in soup.find_all("link", attrs={"rel": "alternate"}):
        if any(t in (link.get("type") or "") for t in ("rss", "atom")) and link.get("href"):
            page.feeds.append(absolute(base_url, link["href"]))
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        page.links.append((a.get_text(" ", strip=True)[:120], absolute(base_url, href)))
    page.headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"]) if h.get_text(strip=True)][:40]
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "form", "svg", "iframe"]):
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    page.text = re.sub(r"\s+", " ", root.get_text(" ", strip=True))
    return page


def strip_html(html: str) -> str:
    return re.sub(r"\s+", " ", BeautifulSoup(html or "", "html.parser").get_text(" ", strip=True))


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\s{2,}", text)
    return [p.strip() for p in parts if len(p.strip()) >= 25]


def added_sentences(old_text: str, new_text: str, limit: int = 8) -> list[str]:
    """Sentences present in new_text but not in old_text (case/space-insensitive)."""
    norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
    seen = {norm(s) for s in sentences(old_text)}
    out = []
    for s in sentences(new_text):
        if norm(s) not in seen:
            out.append(s)
        if len(out) >= limit:
            break
    return out


def pick_nav_links(page: Page, base_url: str, limit: int = 8) -> list[tuple[str, str]]:
    """Same-site links whose URL or anchor looks like blog/news/pricing/etc. (deduplicated)."""
    seen, out = set(), []
    for text, href in page.links:
        if not href.startswith("http") or not same_site(href, base_url):
            continue
        if any(k in (href + " " + text).lower() for k in NAV_KEYWORDS):
            c = canonical_url(href)
            if c not in seen and c != canonical_url(base_url):
                seen.add(c)
                out.append((text or href, href))
        if len(out) >= limit:
            break
    return out
