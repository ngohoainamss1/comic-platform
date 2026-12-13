"""Dynamic Source Domain Resolver & Auto-Failover.

Automatically detects when a source site changes its TLD/domain (e.g. .com -> .love -> .vip),
follows redirects, probes candidate TLDs/mirrors, validates real comic HTML,
and rewrites URLs transparently.
"""

from __future__ import annotations

import os
import re
import threading
from urllib.parse import urlparse, urlunparse

import httpx

try:
    from curl_cffi import requests as curl_requests, CurlOpt
except ImportError:
    curl_requests = None
    CurlOpt = None

DEFAULT_CANDIDATE_TLDS = [
    "love",
    "com",
    "net",
    "org",
    "vip",
    "top",
    "site",
    "xyz",
    "club",
    "online",
    "fun",
    "me",
    "cc",
    "tv",
    "io",
    "pro",
    "one",
    "info",
    "wiki",
    "live",
    "bz",
    "ink",
]

_LOCK = threading.Lock()
# Maps original netloc (e.g. "vinahentai.com") -> active netloc (e.g. "vinahentai.love")
_DOMAIN_MAP: dict[str, str] = {}


def _is_valid_comic_html(html: str) -> bool:
    if not html or len(html) < 1500:
        return False
    low = html.lower()
    if "cf-browser-verification" in low or "<title>just a moment...</title>" in low:
        return False
    parked_markers = (
        "domain is for sale",
        "buy this domain",
        "sedoparking",
        "hugedomains",
        "dan.com",
        "afternic",
        "this site can’t be reached",
    )
    if any(m in low for m in parked_markers):
        return False
    comic_markers = (
        "/truyen-hentai/",
        "/truyen-tranh/",
        "/manga/",
        "/the-loai",
        "/danh-sach",
        "chap-",
        "chapter",
    )
    return any(m in low for m in comic_markers)


def _probe_url(url: str, timeout: float = 12.0) -> tuple[bool, str, str]:
    """Returns (is_ok, final_url, html_snippet)."""
    proxy = os.getenv("CRAWLER_PROXY", "").strip() or None
    cookie = os.getenv("CRAWLER_COOKIE", "").strip()
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    }
    if cookie:
        headers["Cookie"] = cookie

    try:
        if curl_requests is not None:
            proxies = {"http": proxy, "https": proxy} if proxy else None
            curl_opts = {CurlOpt.DOH_URL: "https://1.1.1.1/dns-query"} if (CurlOpt and not proxy) else {}
            res = curl_requests.get(
                url,
                headers=headers,
                impersonate="chrome",
                timeout=timeout,
                allow_redirects=True,
                proxies=proxies,
                curl_options=curl_opts,
            )
            status = int(getattr(res, "status_code", 0) or 0)
            final_url = str(getattr(res, "url", url) or url)
            text = res.text or ""
        else:
            with httpx.Client(timeout=timeout, follow_redirects=True, proxy=proxy) as client:
                res = client.get(url, headers=headers)
                status = res.status_code
                final_url = str(res.url)
                text = res.text or ""

        if 200 <= status < 400 and _is_valid_comic_html(text):
            # Also check <link rel="canonical"> or <meta http-equiv="refresh"> redirect
            m_refresh = re.search(
                r'<meta[^>]+http-equiv=["\']refresh["\'][^>]+content=["\'][^"\']*url=([^"\'>\s]+)',
                text,
                re.IGNORECASE,
            )
            if m_refresh:
                redir = m_refresh.group(1).strip()
                if redir.startswith("http"):
                    final_url = redir
            return True, final_url, text
    except Exception:
        pass
    return False, url, ""


def get_candidate_origins(origin_url: str) -> list[str]:
    parsed = urlparse(origin_url)
    scheme = parsed.scheme or "https"
    host = parsed.netloc.lower()
    if not host:
        return []

    candidates: list[str] = [f"{scheme}://{host}"]

    # Env-configured explicit mirror domains (comma-separated, e.g. "https://vinahentai.top,vinahentai.vip")
    env_mirrors = os.getenv("CRAWLER_MIRROR_DOMAINS", "").strip()
    if env_mirrors:
        for item in env_mirrors.split(","):
            item = item.strip().rstrip("/")
            if not item:
                continue
            if "://" not in item:
                item = f"{scheme}://{item}"
            if item not in candidates:
                candidates.append(item)

    # TLD variations on the same SLD (e.g., vinahentai.love -> vinahentai.com, vinahentai.vip...)
    host_no_www = host[4:] if host.startswith("www.") else host
    parts = host_no_www.split(".")
    if len(parts) >= 2:
        brand = ".".join(parts[:-1])
        current_tld = parts[-1]
        for tld in DEFAULT_CANDIDATE_TLDS:
            if tld == current_tld:
                continue
            cand = f"{scheme}://{brand}.{tld}"
            if cand not in candidates:
                candidates.append(cand)
            if host.startswith("www."):
                wcand = f"{scheme}://www.{brand}.{tld}"
                if wcand not in candidates:
                    candidates.append(wcand)

    return candidates


def rewrite_url_host(url: str, new_origin: str) -> str:
    if not url or not new_origin:
        return url
    p_orig = urlparse(url)
    p_new = urlparse(new_origin)
    if not p_new.netloc:
        return url
    return urlunparse((p_new.scheme or p_orig.scheme or "https", p_new.netloc, p_orig.path, p_orig.params, p_orig.query, p_orig.fragment))


def get_cached_origin(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if not host:
        return url
    with _LOCK:
        mapped = _DOMAIN_MAP.get(host)
    if mapped and mapped != host:
        p = urlparse(url)
        return urlunparse((p.scheme or "https", mapped, p.path, p.params, p.query, p.fragment))
    return url


def resolve_live_source_origin(base_url: str, feed_url: str = "") -> tuple[str, str, bool]:
    """Checks base_url/feed_url and fails over to a working mirror TLD if dead or redirected.

    Returns (active_base_url, active_feed_url, changed).
    """
    base_clean = base_url.rstrip("/")
    orig_host = urlparse(base_clean).netloc.lower()
    if not orig_host:
        return base_clean, feed_url, False

    with _LOCK:
        if orig_host in _DOMAIN_MAP:
            cached_host = _DOMAIN_MAP[orig_host]
            if cached_host == orig_host:
                return base_clean, feed_url, False
            new_origin = f"{urlparse(base_clean).scheme or 'https'}://{cached_host}"
            return new_origin, rewrite_url_host(feed_url, new_origin) if feed_url else "", True

    probe_path = urlparse(feed_url).path if feed_url else ""
    candidates = get_candidate_origins(base_clean)

    for cand_origin in candidates:
        test_url = f"{cand_origin}{probe_path}" if probe_path else cand_origin
        ok, final_url, _ = _probe_url(test_url)
        if not ok and probe_path:
            ok, final_url, _ = _probe_url(cand_origin)
        if ok:
            fp = urlparse(final_url)
            live_host = fp.netloc.lower() or urlparse(cand_origin).netloc.lower()
            live_origin = f"{fp.scheme or 'https'}://{live_host}"
            with _LOCK:
                _DOMAIN_MAP[orig_host] = live_host
                _DOMAIN_MAP[live_host] = live_host
            changed = live_host != orig_host
            if changed:
                print(f"[Domain Failover] Nguồn '{orig_host}' đã tự động chuyển sang '{live_host}'!")
            new_feed = rewrite_url_host(feed_url, live_origin) if feed_url else ""
            return live_origin, new_feed, changed

    return base_clean, feed_url, False
