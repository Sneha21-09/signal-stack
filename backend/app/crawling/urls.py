import re
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

_TRACKING = re.compile(r"^(utm_|fbclid|gclid|mc_|ref$|ref_)")


def normalize_company_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        raise ValueError("URL is required")
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    p = urlparse(url)
    if not p.netloc or "." not in p.netloc:
        raise ValueError("Invalid URL")
    return urlunparse((p.scheme.lower(), p.netloc.lower(), p.path or "/", "", p.query, ""))


def canonical_url(url: str) -> str:
    """Strip fragments, tracking params, trailing slashes and 'www.' so equal pages compare equal."""
    p = urlparse(url.strip())
    q = [(k, v) for k, v in parse_qsl(p.query) if not _TRACKING.match(k.lower())]
    host = p.netloc.lower().removeprefix("www.")
    path = p.path.rstrip("/") or "/"
    return urlunparse((p.scheme.lower(), host, path, "", urlencode(q), ""))


def domain_of(url: str) -> str:
    return urlparse(url).netloc.lower().removeprefix("www.")


def same_site(a: str, b: str) -> bool:
    da, db = domain_of(a), domain_of(b)
    return da == db or da.endswith("." + db) or db.endswith("." + da)


def absolute(base: str, href: str) -> str:
    return urljoin(base, href)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "company"
