"""Polite HTTP fetcher: robots.txt, per-host rate limiting, size/type limits."""
import time
from dataclasses import dataclass
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from ..config import get_settings

ALLOWED_TYPES = ("text/html", "application/xhtml", "application/xml", "text/xml", "application/rss", "application/atom", "text/plain", "application/json")


@dataclass
class FetchResult:
    url: str
    status: int | None = None
    text: str = ""
    content_type: str = ""
    error: str = ""
    blocked_by_robots: bool = False

    @property
    def ok(self) -> bool:
        return self.status is not None and 200 <= self.status < 300 and not self.error


def parse_robots(text: str, status: int) -> RobotFileParser:
    """404/410 -> allow all. 401/403/5xx or network failure -> disallow all (conservative)."""
    rp = RobotFileParser()
    if status in (404, 410):
        rp.allow_all = True
    elif status != 200:
        rp.disallow_all = True
    else:
        rp.parse(text.splitlines())
    return rp


class Fetcher:
    def __init__(self, client: httpx.Client | None = None):
        s = get_settings()
        self.ua = s.crawler_user_agent
        self.min_interval = s.crawl_min_interval
        self.max_bytes = s.crawl_max_bytes
        self.client = client or httpx.Client(
            timeout=s.crawl_timeout, follow_redirects=True, headers={"User-Agent": self.ua, "Accept": "text/html,application/xml,application/rss+xml,*/*;q=0.8"}
        )
        self._robots: dict[str, RobotFileParser] = {}
        self._last: dict[str, float] = {}

    def close(self):
        self.client.close()

    def _wait(self, host: str, delay: float):
        gap = time.monotonic() - self._last.get(host, 0)
        if gap < delay:
            time.sleep(delay - gap)
        self._last[host] = time.monotonic()

    def _robots_for(self, url: str) -> RobotFileParser:
        p = urlparse(url)
        origin = f"{p.scheme}://{p.netloc}"
        if origin not in self._robots:
            self._wait(p.netloc, self.min_interval)
            try:
                r = self.client.get(origin + "/robots.txt")
                self._robots[origin] = parse_robots(r.text if r.status_code == 200 else "", r.status_code)
            except httpx.HTTPError:
                self._robots[origin] = parse_robots("", 599)
        return self._robots[origin]

    def robots_allowed(self, url: str) -> bool:
        return self._robots_for(url).can_fetch(self.ua, url)

    def get(self, url: str) -> FetchResult:
        host = urlparse(url).netloc
        rp = self._robots_for(url)
        if not rp.can_fetch(self.ua, url):
            return FetchResult(url, error="Disallowed by robots.txt", blocked_by_robots=True)
        delay = max(self.min_interval, float(rp.crawl_delay(self.ua) or 0))
        self._wait(host, delay)
        try:
            with self.client.stream("GET", url) as r:
                ctype = r.headers.get("content-type", "").lower()
                if r.status_code >= 400:
                    return FetchResult(url, r.status_code, content_type=ctype, error=f"HTTP {r.status_code}")
                if ctype and not any(ctype.startswith(t) for t in ALLOWED_TYPES):
                    return FetchResult(url, r.status_code, content_type=ctype, error=f"Unsupported content type {ctype}")
                chunks, size = [], 0
                for chunk in r.iter_bytes():
                    size += len(chunk)
                    chunks.append(chunk)
                    if size > self.max_bytes:
                        break
                body = b"".join(chunks)[: self.max_bytes]
                enc = r.encoding or "utf-8"
                return FetchResult(str(r.url), r.status_code, body.decode(enc, errors="replace"), ctype)
        except httpx.HTTPError as e:
            return FetchResult(url, error=f"{type(e).__name__}: {e}"[:300])
