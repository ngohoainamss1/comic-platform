# scripts/crawler/adapters/standard.py
import os
import re
import json
import time
import random
import threading
from urllib.parse import urljoin, urlparse, quote
import httpx
import feedparser
from bs4 import BeautifulSoup
from .base import BaseSourceAdapter, ComicSummary, ComicDetail, ChapterInfo
from scripts.crawler.domain_resolver import (
    get_cached_origin,
    resolve_live_source_origin,
    rewrite_url_host,
)

try:
    from curl_cffi import requests as curl_requests, CurlOpt
except ImportError:
    curl_requests = None
    CurlOpt = None



class SourceBlockedError(RuntimeError):
    def __init__(self, message: str, status_code: int = 0, host: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.host = host


class StandardHtmlRssAdapter(BaseSourceAdapter):
    def __init__(self, base_url: str, feed_url: str, delay_seconds: float = 0.2):
        super().__init__(base_url, feed_url)
        self.delay_seconds = delay_seconds
        self.cookie_header = os.getenv("CRAWLER_COOKIE", "").strip()
        self.proxy_url = os.getenv("CRAWLER_PROXY", "").strip()
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            "Upgrade-Insecure-Requests": "1",
        }
        if self.cookie_header:
            self.headers["Cookie"] = self.cookie_header

        self._tls = threading.local()
        self._httpx_client = httpx.Client(
            timeout=25.0,
            follow_redirects=True,
            proxy=self.proxy_url or None,
        )

    def _get_curl_session(self):
        if curl_requests is None:
            return None
        sess = getattr(self._tls, "curl_session", None)
        if sess is None:
            try:
                curl_opts = {CurlOpt.DOH_URL: "https://1.1.1.1/dns-query"} if (CurlOpt and not self.proxy_url) else {}
                sess = curl_requests.Session(curl_options=curl_opts)
            except TypeError:
                sess = curl_requests.Session()
            self._tls.curl_session = sess
        return sess

    def _origin_of(self, url: str) -> str:
        parsed = urlparse(url)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}/"
        return self.base_url.rstrip("/") + "/"

    def _normalize_url(self, raw_url: str, page_url: str) -> str:
        if not raw_url:
            return ""
        raw_url = raw_url.strip().strip("\"'")
        if raw_url.startswith("//"):
            return f"https:{raw_url}"
        return urljoin(page_url, raw_url)

    def _clean_meta_value(self, val: str) -> str:
        if not val:
            return ""
        for label in ["dịch giả", "translator", "tác giả", "author", "thể loại", "genres", "tình trạng", "status", "cập nhật", "updated", "tổng quan", "views", "lượt xem", "theo dõi", "doujinshi", "nhân vật"]:
            idx = val.lower().find(label)
            if idx > 0:
                val = val[:idx].strip(" ,;-|#/")
        val = re.sub(r"\s+", " ", val).strip(" ,;-|#/")
        low = val.lower()
        junk_tokens = [
            "trang chủ", "thể loại", "tổng quan", "đọc từ đầu", "danh sách",
            "cập nhật", "tình trạng", "theo dõi", "chia sẻ", "bình luận",
            "thông tin", "nội dung", "giới thiệu", "chương", "chap", "http", "www"
        ]
        if len(val) > 50 or any(t in low for t in junk_tokens):
            return ""
        if low in {"đang cập nhật", "updating", "unknown", "n/a", "chưa rõ", "none", "-", ""}:
            return ""
        return val

    def _get(self, url: str, referer: str = "", extra_headers: dict | None = None, _allow_failover: bool = True) -> str:
        url = get_cached_origin(url)
        if referer:
            referer = get_cached_origin(referer)
        origin = self._origin_of(url)
        referer_candidates = []
        for candidate in (referer, origin, ""):
            if candidate not in referer_candidates:
                referer_candidates.append(candidate)

        profiles = ["chrome", "edge", "safari"]
        last_err = None
        curl_sess = self._get_curl_session()

        host = urlparse(url).netloc.lower()
        blocked_err: SourceBlockedError | None = None

        for attempt in range(1, 4):
            if attempt > 1:
                time.sleep(self.delay_seconds * attempt + random.uniform(0.15, 0.45))
            req_headers = dict(self.headers)
            if extra_headers:
                req_headers.update(extra_headers)
            current_ref = referer_candidates[(attempt - 1) % len(referer_candidates)]
            if current_ref:
                req_headers["Referer"] = current_ref

            try:
                if curl_sess is not None:
                    proxies = {"http": self.proxy_url, "https": self.proxy_url} if self.proxy_url else None
                    res = curl_sess.get(
                        url,
                        headers=req_headers,
                        impersonate=profiles[(attempt - 1) % len(profiles)],
                        timeout=25,
                        allow_redirects=True,
                        proxies=proxies,
                    )
                else:
                    res = self._httpx_client.get(url, headers=req_headers)

                status = int(getattr(res, "status_code", 0) or 0)
                body = res.text or ""
                if status in (403, 429, 503):
                    blocked_err = SourceBlockedError(f"HTTP {status} tại {host}", status_code=status, host=host)
                    last_err = blocked_err
                    continue
                if "cf-browser-verification" in body or "<title>Just a moment...</title>" in body:
                    blocked_err = SourceBlockedError(f"Cloudflare challenge tại {host}", status_code=403, host=host)
                    last_err = blocked_err
                    continue

                res.raise_for_status()
                return body
            except SourceBlockedError as b_err:
                blocked_err = b_err
                last_err = b_err
            except Exception as err:
                last_err = err

        if _allow_failover:
            live_origin, live_feed, changed = resolve_live_source_origin(origin.rstrip("/"), self.feed_url)
            if changed:
                self.base_url = live_origin
                if live_feed:
                    self.feed_url = live_feed
                new_url = rewrite_url_host(url, live_origin)
                new_ref = rewrite_url_host(referer, live_origin) if referer else live_origin + "/"
                return self._get(new_url, referer=new_ref, extra_headers=extra_headers, _allow_failover=False)

        if blocked_err is not None:
            raise blocked_err
        raise RuntimeError(f"GET thất bại ({url}): {last_err}")

    def fetch_catalog_pages(self, max_pages: int = 1, oldest_first: bool = False, start_page: int = 1) -> list[ComicSummary]:
        """Quét catalog. oldest_first dùng thứ tự thời gian tăng dần của nguồn khi nguồn hỗ trợ sort=oldest."""
        all_results: list[ComicSummary] = []
        seen_urls: set[str] = set()
        orig_feed = get_cached_origin(self.feed_url)
        if oldest_first:
            sep = "&" if "?" in orig_feed else "?"
            orig_feed = f"{orig_feed}{sep}sort=oldest"

        start_page = max(1, int(start_page or 1))
        for page_num in range(start_page, start_page + max(1, max_pages)):
            if page_num == 1:
                page_url = orig_feed
            else:
                sep = "&" if "?" in orig_feed else "?"
                page_url = f"{orig_feed}{sep}page={page_num}"

            try:
                items = self._fetch_feed_page(page_url)
            except Exception as err:
                print(f"[Catalog Page {page_num}] Lỗi tải {page_url}: {err}")
                break

            if not items:
                break

            added_this_page = 0
            for item in items:
                clean_u = item.url.split("?")[0].rstrip("/")
                if clean_u not in seen_urls:
                    seen_urls.add(clean_u)
                    all_results.append(item)
                    added_this_page += 1
            if added_this_page == 0:
                break

        return all_results

    def fetch_latest_updates(self) -> list[ComicSummary]:
        return self.fetch_catalog_pages(max_pages=1)

    def _fetch_feed_page(self, target_url: str) -> list[ComicSummary]:
        if "/truyen-tranh/" in target_url or "/truyen-hentai/" in target_url:
            return [ComicSummary(title="", url=target_url)]

        if target_url.endswith(".xml") or "rss" in target_url or "feed" in target_url:
            feed = feedparser.parse(target_url)
            items: list[ComicSummary] = []
            for entry in feed.entries[:30]:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                if title and link:
                    items.append(ComicSummary(title=title, url=self._normalize_url(link, self.base_url)))
            return items

        html = self._get(target_url)
        soup = BeautifulSoup(html, "html.parser")
        results: list[ComicSummary] = []
        seen_urls: set[str] = set()

        for card in soup.select(".items .item, article, .comic-item, .item, .manga-item"):
            link_el = card.select_one("figure.clearfix .image a, .image a, a[href]")
            title_el = card.select_one("h3 a, h2, h3, .title, .comic-title")
            img_el = card.select_one("img")
            if not link_el:
                continue

            href = self._normalize_url(link_el.get("href", ""), target_url)
            title = (title_el.get_text(strip=True) if title_el else link_el.get("title", "")).strip()
            cover = ""
            if img_el:
                raw_cov = (
                    img_el.get("data-full-src")
                    or img_el.get("data-original")
                    or img_el.get("data-src")
                    or img_el.get("src")
                    or ""
                )
                if raw_cov and not raw_cov.startswith("data:"):
                    cover = self._normalize_url(raw_cov, target_url)

            if title and href and href not in seen_urls:
                seen_urls.add(href)
                results.append(ComicSummary(title=title, url=href, cover_url=cover))

        if results:
            return results[:50]

        # Fallback cho các trang Tailwind / React Router (vd: vinahentai.love)
        for a_el in soup.select("a[href*='/truyen-hentai/'], a[href*='/truyen-tranh/'], a[href*='/manga/']"):
            raw_href = (a_el.get("href") or "").strip()
            if not raw_href or any(seg in raw_href.lower() for seg in ("/chap", "/chuong", "/chapter", "/oneshot")):
                continue
            # Chỉ lấy link truyện gốc (2 segments path: /truyen-hentai/<slug>)
            path_segs = [s for s in urlparse(self._normalize_url(raw_href, target_url)).path.split("/") if s]
            if len(path_segs) > 2:
                continue
            href = self._normalize_url(raw_href, target_url)
            if href in seen_urls:
                continue
            img_el = a_el.select_one("img")
            title_node = a_el.select_one("h2, h3, .title, [class*='line-clamp']")
            title = (
                (title_node.get_text(" ", strip=True) if title_node else "")
                or (a_el.get("title") or "")
                or (img_el.get("alt") if img_el else "")
                or a_el.get_text(" ", strip=True)
            ).strip()
            if not title:
                continue
            cover = ""
            if img_el:
                raw_cov = (
                    img_el.get("data-full-src")
                    or img_el.get("data-original")
                    or img_el.get("data-src")
                    or img_el.get("src")
                    or ""
                )
                if raw_cov and not raw_cov.startswith("data:"):
                    cover = self._normalize_url(raw_cov, target_url)
            seen_urls.add(href)
            results.append(ComicSummary(title=title, url=href, cover_url=cover))

        return results[:50]

    def _parse_chapter_entries(self, soup: BeautifulSoup, page_url: str) -> list[ChapterInfo]:
        chapters: list[ChapterInfo] = []
        seen_nums: set[float] = set()

        chapter_links = soup.select(
            "#nt_listchapter nav ul li.row:not(.heading) .chapter a, "
            "#nt_listchapter .chapter a, #list-chapter a, .list-chapter a, "
            ".list_chapter a, .chapter-list a, .works-chapter-list a, "
            ".box-list-chapter a, .row-content-chapter a, .wp-manga-chapter a, "
            "ul.chapters a, .episode-list a"
        )
        if not chapter_links:
            chapter_links = [
                a
                for a in soup.select("a[href]")
                if any(
                    k in (a.get("href") or "").lower()
                    for k in ("/chuong-", "/chapter-", "chap-", "chap_", "-chuong-", "/oneshot", "oneshot")
                )
            ]

        for a in chapter_links:
            href = self._normalize_url(a.get("href", ""), page_url)
            text = a.get_text(" ", strip=True)
            low_text = text.lower()
            low_href = href.lower()

            num = None
            last_seg = urlparse(href).path.rstrip("/").split("/")[-1].lower()
            if "oneshot" in low_text or "oneshot" in last_seg:
                num = 1.0
            else:
                match = re.search(r"(?:chap(?:ter)?|chương|c)\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
                if not match:
                    match = re.search(r"(?:chuong|chapter|chap|c)[-_]?(\d+(?:\.\d+)?)", last_seg, re.IGNORECASE)
                if match:
                    num = float(match.group(1))

            if num is not None and href:
                if num not in seen_nums:
                    seen_nums.add(num)
                    chap_title = text.split("\n")[0].strip() if text else f"Chapter {num:g}"
                    chapters.append(ChapterInfo(chapter_number=num, title=chap_title, url=href))

        for opt in soup.select("select.select-chapter option, .chapter-nav select option, select[name*='chapter'] option"):
            raw_val = (opt.get("value") or opt.get("data-url") or "").strip()
            if not raw_val or raw_val.startswith("#"):
                continue
            href = self._normalize_url(raw_val, page_url)
            text = opt.get_text(" ", strip=True)
            match = re.search(r"(?:chap(?:ter)?|chương)\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
            if not match:
                match = re.search(r"(?:chuong|chapter|chap)[-_]?(\d+(?:\.\d+)?)", href, re.IGNORECASE)
            if match and href:
                num = float(match.group(1))
                if num not in seen_nums:
                    seen_nums.add(num)
                    chap_title = text if re.search(r"\d", text) else f"Chapter {num:g}"
                    chapters.append(ChapterInfo(chapter_number=num, title=chap_title, url=href))

        chapters.sort(key=lambda c: c.chapter_number)
        if not chapters:
            for a in soup.select("a[href]"):
                href = self._normalize_url(a.get("href", ""), page_url)
                text = a.get_text(" ", strip=True).lower()
                if "đọc ngay" in text or "oneshot" in href.lower() or "doc-ngay" in href.lower():
                    if href and href not in [c.url for c in chapters]:
                        chapters.append(ChapterInfo(chapter_number=1.0, title="Oneshot / Chap 1", url=href))
                        break
        if not chapters:
            chapters.append(ChapterInfo(chapter_number=1.0, title="Chapter 1", url=page_url))
        return chapters

    def _try_fetch_ajax_chapters(self, comic_url: str, soup: BeautifulSoup) -> list[ChapterInfo]:
        origin = self._origin_of(comic_url).rstrip("/")
        comic_id = ""
        id_match = re.search(r"-(\d+)(?:/)?$", comic_url)
        if id_match:
            comic_id = id_match.group(1)
        if not comic_id:
            el_with_id = soup.select_one("[data-id], input#comicId, input[name='comicId']")
            if el_with_id:
                comic_id = (el_with_id.get("data-id") or el_with_id.get("value") or "").strip()

        if not comic_id:
            return []

        ajax_endpoints = [
            f"{origin}/Comic/Services/ComicService.asmx/GetChapterList?comicId={comic_id}",
            f"{origin}/Comic/Services/ComicService.asmx/ProcessRequest?comicId={comic_id}",
        ]
        for ep in ajax_endpoints:
            try:
                raw_resp = self._get(
                    ep,
                    referer=comic_url,
                    extra_headers={"X-Requested-With": "XMLHttpRequest"},
                )
                if not raw_resp:
                    continue
                cleaned = raw_resp.replace("\\/", "/").replace('\\"', '"')
                sub_soup = BeautifulSoup(cleaned, "html.parser")
                parsed = self._parse_chapter_entries(sub_soup, comic_url)
                if len(parsed) > 2:
                    return parsed
            except Exception:
                continue
        return []

    def _resolve_rr_val(self, arr: list, val, depth: int = 0):
        if depth > 4:
            return None
        if isinstance(val, int):
            if val < 0:
                return None
            if 0 <= val < len(arr):
                v = arr[val]
                if isinstance(v, list):
                    if len(v) == 2 and v[0] == "D":
                        return v[1]
                    return [self._resolve_rr_val(arr, x, depth + 1) for x in v]
                if isinstance(v, dict):
                    return self._resolve_rr_dict(arr, v, depth + 1)
                return v
        if isinstance(val, list):
            return [self._resolve_rr_val(arr, x, depth + 1) for x in val]
        if isinstance(val, dict):
            return self._resolve_rr_dict(arr, val, depth + 1)
        return val

    def _resolve_rr_dict(self, arr: list, d: dict, depth: int = 0) -> dict:
        out = {}
        arr_len = len(arr)
        for rk, rv in d.items():
            if isinstance(rk, str) and rk.startswith("_") and rk[1:].isdigit():
                kidx = int(rk[1:])
                kname = arr[kidx] if 0 <= kidx < arr_len else rk
            else:
                kname = rk
            out[kname] = self._resolve_rr_val(arr, rv, depth)
        return out

    def _extract_rr_comic_metadata(self, soup: BeautifulSoup, comic_url: str) -> ComicDetail | None:
        """Giải mã React Router Turbo Stream để lấy metadata & danh sách chương chính xác 100%."""
        arrays = self._extract_rr_stream_arrays(soup)
        if not arrays:
            return None

        origin = self._origin_of(comic_url).rstrip("/")
        url_slug = urlparse(comic_url).path.rstrip("/").split("/")[-1].lower()

        for arr in arrays:
            for item in arr:
                if not isinstance(item, dict):
                    continue
                rd = self._resolve_rr_dict(arr, item, depth=0)
                if "manga" not in rd or "chapters" not in rd or not isinstance(rd.get("manga"), dict):
                    continue

                manga = rd["manga"]
                m_slug = str(manga.get("slug") or url_slug).strip()
                if url_slug and m_slug.lower() != url_slug:
                    continue

                title = str(manga.get("title") or "").strip()
                if not title:
                    continue

                alt_raw = manga.get("alternateTitle") or manga.get("otherNames") or ""
                if isinstance(alt_raw, list):
                    alt_titles = ", ".join(str(x).strip() for x in alt_raw if str(x).strip())
                else:
                    alt_titles = str(alt_raw or "").strip()

                description = str(manga.get("description") or "").strip()

                poster = str(manga.get("poster") or manga.get("shareImage") or "").strip()
                if not poster and isinstance(manga.get("posterVariants"), dict):
                    pv = manga["posterVariants"]
                    poster = str(pv.get("w575") or pv.get("w360") or pv.get("original") or "").strip()
                cover_url = self._normalize_url(poster, comic_url) if poster else ""

                raw_status = manga.get("status")
                status = "completed" if raw_status in (2, "2", "completed", "Completed") else "ongoing"

                genre_map = rd.get("genreDisplayMap") if isinstance(rd.get("genreDisplayMap"), dict) else {}
                raw_genres = manga.get("genres") or []
                genres: list[str] = []
                seen_g: set[str] = set()
                if isinstance(raw_genres, list):
                    for g_slug in raw_genres:
                        g_key = str(g_slug or "").strip()
                        if not g_key:
                            continue
                        g_display = str(genre_map.get(g_key) or g_key).strip()
                        low_g = g_display.lower()
                        if g_display and low_g not in seen_g:
                            seen_g.add(low_g)
                            genres.append(g_display)

                def _join_names(val) -> str:
                    if isinstance(val, list):
                        clean_items = [str(x).strip() for x in val if str(x).strip()]
                        return ", ".join(dict.fromkeys(clean_items))
                    return str(val or "").strip()

                author = _join_names(manga.get("authorNames")) or _join_names(manga.get("author"))
                translator = _join_names(manga.get("translatorNames")) or _join_names(manga.get("translationTeam"))
                doujinshi = _join_names(manga.get("doujinshiNames"))
                characters = _join_names(manga.get("characterNames"))

                likes_count = 0
                try:
                    likes_count = int(manga.get("likeNumber") or 0)
                except Exception:
                    likes_count = 0

                chapters: list[ChapterInfo] = []
                seen_nums: set[float] = set()
                raw_chaps = rd.get("chapters") or []
                if isinstance(raw_chaps, list):
                    for ch in raw_chaps:
                        if not isinstance(ch, dict):
                            continue
                        ch_slug = str(ch.get("slug") or "").strip()
                        if not ch_slug:
                            continue
                        try:
                            ch_num = float(ch.get("chapterNumber"))
                        except Exception:
                            continue
                        ch_title = str(ch.get("title") or f"Chap {ch_num:g}").strip()
                        ch_url = f"{origin}/truyen-hentai/{m_slug}/{quote(ch_slug, safe='-_')}"
                        if ch_num not in seen_nums:
                            seen_nums.add(ch_num)
                            chapters.append(ChapterInfo(chapter_number=ch_num, title=ch_title, url=ch_url))

                chapters.sort(key=lambda c: c.chapter_number)
                if chapters:
                    return ComicDetail(
                        title=title,
                        alt_titles=alt_titles,
                        description=description,
                        cover_url=cover_url,
                        status=status,
                        genres=genres,
                        chapters=chapters,
                        author=author,
                        translator=translator,
                        doujinshi=doujinshi,
                        characters=characters,
                        likes_count=likes_count,
                    )
        return None

    def fetch_comic_metadata(self, comic_url: str) -> ComicDetail:
        html = self._get(comic_url, referer=self._origin_of(comic_url))
        soup = BeautifulSoup(html, "html.parser")

        rr_detail = self._extract_rr_comic_metadata(soup, comic_url)
        if rr_detail is not None:
            return rr_detail

        title_el = soup.select_one("h1.title-detail, h1, .comic-title, .post-title")
        title = title_el.get_text(strip=True) if title_el else "Truyện Chưa Đặt Tên"

        alt_el = soup.select_one(".other-name, h2.other-name")
        alt_titles = alt_el.get_text(" ", strip=True) if alt_el else ""

        desc_el = soup.select_one(".detail-content p, .detail-content, .description, .summary, #summary")
        description = desc_el.get_text(" ", strip=True) if desc_el else ""

        cover_el = soup.select_one(
            ".detail-info .col-image img, .comic-cover img, .thumb img, .summary_image img, "
            "img[alt*='Bìa'], img[alt*='truyện'], img[alt*='Truyện'], .rounded-lg img, img.object-cover"
        )
        cover_url = ""
        if cover_el:
            raw_cover = (
                cover_el.get("data-full-src")
                or cover_el.get("data-original")
                or cover_el.get("data-src")
                or cover_el.get("data-lazy-src")
                or cover_el.get("src")
                or ""
            )
            if raw_cover and not raw_cover.startswith("data:"):
                cover_url = self._normalize_url(raw_cover, comic_url)

        status_el = soup.select_one(".status p.col-xs-8, .post-status .summary-content")
        status_text = status_el.get_text(strip=True).lower() if status_el else ""
        status = "completed" if ("hoàn thành" in status_text or "completed" in status_text) else "ongoing"

        raw_genres = [
            g.get_text(" ", strip=True)
            for g in soup.select(
                ".kind p.col-xs-8 a, .kind .col-xs-8 a, li.kind a, .kind a, "
                ".genres a, .genres-content a, .genre-list a, .category a, .categories a, "
                ".tags a, .tag-list a, .list01 a, .list-tag a, "
                ".list-info a[href*='the-loai'], .detail-info a[href*='the-loai'], "
                ".comic-info a[href*='the-loai'], a[href*='/the-loai'], "
                "a[href*='/genre/'], a[href*='/genres/'], a[href*='/tag/'], a[href*='/category/']"
            )
            if g.get_text(" ", strip=True)
        ]
        if not raw_genres:
            for row in soup.select(".list-info li, .detail-info li, .info-item, tr, .meta-data"):
                txt = re.sub(r"\s+", " ", row.get_text(" ", strip=True))
                m_gen = re.match(r"^(?:thể loại|genres?|categories?|tags?)\s*[:：]\s*(.+)$", txt, re.IGNORECASE)
                if m_gen:
                    parts = [p.strip() for p in re.split(r"[,;/|•·]", m_gen.group(1)) if p.strip()]
                    raw_genres.extend(parts)
                    break

        skip_genre_tokens = {
            "tất cả", "all", "đang cập nhật", "truyện tranh", "thể loại",
            "home", "trang chủ", "hot", "mới cập nhật", "full", "hoàn thành",
        }
        genres: list[str] = []
        seen_g: set[str] = set()
        for g_name in raw_genres:
            clean_g = re.sub(r"\s+", " ", g_name).strip(" ,;-|#")
            low_g = clean_g.lower()
            if not clean_g or len(clean_g) > 45 or low_g in skip_genre_tokens or low_g in seen_g:
                continue
            seen_g.add(low_g)
            genres.append(clean_g)
        if not genres:
            print(f"[Cảnh báo thể loại] Không bóc tách được thể loại tại {comic_url}")

        author = ""
        author_el = soup.select_one(
            ".author p.col-xs-8, .author .col-xs-8, .author-content, "
            ".info-item .author, li.author p:last-child, "
            ".detail-info a[href*='tac-gia'], a[href*='/tac-gia/'], a[href*='/author/'], "
            "a[href*='/authors/']"
        )
        if author_el:
            author = re.sub(r"\s+", " ", author_el.get_text(" ", strip=True)).strip()
        if not author:
            for li in soup.select(".list-info li, .detail-info li, .info-item, tr"):
                txt = re.sub(r"\s+", " ", li.get_text(" ", strip=True))
                m_au = re.match(r"^(?:tác giả|author)\s*[:：]?\s*(.+)$", txt, re.IGNORECASE)
                if m_au:
                    author = m_au.group(1).strip()
                    break
        author = self._clean_meta_value(author)

        translator = ""
        translator_el = soup.select_one(
            ".translator p.col-xs-8, .translator .col-xs-8, .translator-content, "
            ".info-item .translator, li.translator p:last-child, "
            ".detail-info a[href*='dich-gia'], a[href*='/dich-gia/'], a[href*='/translator/'], "
            "a[href*='/translators/']"
        )
        if translator_el:
            translator = re.sub(r"\s+", " ", translator_el.get_text(" ", strip=True)).strip()
        if not translator:
            for li in soup.select(".list-info li, .detail-info li, .info-item, tr"):
                txt = re.sub(r"\s+", " ", li.get_text(" ", strip=True))
                m_tr = re.match(r"^(?:dịch giả|translator)\s*[:：]?\s*(.+)$", txt, re.IGNORECASE)
                if m_tr:
                    translator = m_tr.group(1).strip()
                    break
        translator = self._clean_meta_value(translator)

        likes_count = 0
        likes_el = soup.select_one(".like-count, .likes-count, [aria-label*='thích'], [aria-label*='likes']")
        if likes_el:
            m_l = re.search(r"(\d+)", likes_el.get_text())
            if m_l:
                likes_count = int(m_l.group(1))

        chapters = self._parse_chapter_entries(soup, comic_url)

        if len(chapters) <= 2:
            ajax_chapters = self._try_fetch_ajax_chapters(comic_url, soup)
            if len(ajax_chapters) > len(chapters):
                chapters = ajax_chapters

        if len(chapters) <= 2 and chapters:
            try:
                sample_chap_html = self._get(chapters[0].url, referer=comic_url)
                sample_soup = BeautifulSoup(sample_chap_html, "html.parser")
                dropdown_chapters = self._parse_chapter_entries(sample_soup, chapters[0].url)
                if len(dropdown_chapters) > len(chapters):
                    chapters = dropdown_chapters
            except Exception:
                pass

        return ComicDetail(
            title=title,
            alt_titles=alt_titles,
            description=description,
            cover_url=cover_url,
            status=status,
            genres=genres,
            chapters=chapters,
            author=author,
            translator=translator,
            likes_count=likes_count,
        )

    def _extract_rr_stream_arrays(self, soup: BeautifulSoup) -> list[list]:
        """Giải mã các chunk React Router Turbo Stream (window.__reactRouterContext.streamController.enqueue)."""
        chunks: list[str] = []
        prefix = 'window.__reactRouterContext.streamController.enqueue("'
        for sc in soup.find_all("script"):
            txt = sc.string or ""
            if prefix in txt:
                start = txt.find(prefix) + len(prefix)
                end = txt.rfind('");')
                if end > start:
                    try:
                        chunks.append(json.loads(f'"{txt[start:end]}"'))
                    except Exception:
                        pass
        if not chunks:
            return []
        full_stream = "".join(chunks)
        arrays: list[list] = []
        for line in full_stream.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, list):
                    arrays.append(obj)
            except Exception:
                continue
        return arrays

    def _extract_rr_chapter_images(self, soup: BeautifulSoup, chapter_url: str) -> list[str]:
        """Lấy đúng mảng URL ảnh của chương hiện tại từ React Router Turbo Stream theo đúng thứ tự gốc."""
        arrays = self._extract_rr_stream_arrays(soup)
        if not arrays:
            return []

        url_parts = [p.lower() for p in urlparse(chapter_url).path.rstrip("/").split("/") if p]
        chap_slug = url_parts[-1] if url_parts else ""
        manga_slug = url_parts[-2] if len(url_parts) >= 2 else ""

        best_match: list[str] = []
        best_score = -1

        for arr in arrays:
            arr_len = len(arr)
            for item in arr:
                if not isinstance(item, dict):
                    continue
                resolved: dict = {}
                for rk, rv in item.items():
                    if isinstance(rk, str) and rk.startswith("_") and rk[1:].isdigit():
                        kidx = int(rk[1:])
                        kname = arr[kidx] if 0 <= kidx < arr_len else rk
                    else:
                        kname = rk
                    resolved[kname] = rv

                for key_cand in ("contentUrls", "chapterImages", "images", "pages"):
                    if key_cand not in resolved:
                        continue
                    raw_val = resolved[key_cand]
                    raw_list = None
                    if isinstance(raw_val, int) and 0 <= raw_val < arr_len and isinstance(arr[raw_val], list):
                        raw_list = arr[raw_val]
                    elif isinstance(raw_val, list):
                        raw_list = raw_val
                    if not raw_list:
                        continue

                    urls: list[str] = []
                    for elem in raw_list:
                        u = arr[elem] if isinstance(elem, int) and 0 <= elem < arr_len else elem
                        if isinstance(u, str) and (u.startswith("http") or u.startswith("/")):
                            norm = self._normalize_url(u, chapter_url)
                            if norm and norm not in urls:
                                urls.append(norm)
                    if not urls:
                        continue

                    # Chấm điểm khớp chapter hiện tại
                    score = 1
                    c_slug_val = resolved.get("slug")
                    if isinstance(c_slug_val, int) and 0 <= c_slug_val < arr_len:
                        c_slug_val = arr[c_slug_val]
                    if isinstance(c_slug_val, str) and chap_slug and c_slug_val.lower() == chap_slug:
                        score += 10

                    m_slug_val = resolved.get("mangaSlug")
                    if isinstance(m_slug_val, int) and 0 <= m_slug_val < arr_len:
                        m_slug_val = arr[m_slug_val]
                    if isinstance(m_slug_val, str) and manga_slug and m_slug_val.lower() == manga_slug:
                        score += 10

                    if key_cand == "contentUrls":
                        score += 5

                    if score > best_score or (score == best_score and len(urls) > len(best_match)):
                        best_score = score
                        best_match = urls

        return best_match

    def fetch_chapter_images(self, chapter_url: str, referer_url: str = "") -> list[str]:
        ref = referer_url or self._origin_of(chapter_url)
        html = self._get(chapter_url, referer=ref)
        soup = BeautifulSoup(html, "html.parser")
        page_title = soup.title.get_text(strip=True) if soup.title else "No Title"

        if "login" in page_title.lower() or "đăng nhập" in page_title.lower():
            raise RuntimeError(
                f"Trang bị chuyển hướng sang Login ('{page_title}') tại {chapter_url}. "
                "Nguồn chặn IP nước ngoài của GitHub Actions hoặc yêu cầu Cookie đăng nhập (CRAWLER_COOKIE)."
            )

        skip_keywords = (
            "logo", "loading", "loader", "spinner", "icon",
            "ads", "advert", "donate", "credit", "avatar", "facebook",
            "zalo", "telegram", "discord", "qr", "placeholder", "1x1", "blank"
        )

        def _is_valid(url_str: str) -> bool:
            low = url_str.lower()
            if not low or low.startswith("data:") or low.startswith("blob:"):
                return False
            if any(k in low for k in skip_keywords):
                return False
            if low.endswith(".svg") or low.endswith(".gif"):
                return False
            return True

        def _dedupe_preserve_order(url_items: list[str]) -> list[str]:
            seen_final = set()
            clean_final = []
            for item in url_items:
                sub_urls = [u.strip() for u in item.split("|") if u.strip()]
                valid_sub = []
                for u in sub_urls:
                    if not _is_valid(u):
                        continue
                    base_p = u.split("?")[0].lower()
                    if base_p not in seen_final:
                        seen_final.add(base_p)
                        valid_sub.append(u)
                if valid_sub:
                    clean_final.append("|".join(valid_sub))
            return clean_final

        # 1. Ưu tiên cao nhất: React Router Turbo Stream (giữ nguyên 100% thứ tự và đủ toàn bộ trang)
        rr_imgs = self._extract_rr_chapter_images(soup, chapter_url)
        if rr_imgs:
            cleaned_rr = _dedupe_preserve_order(rr_imgs)
            if cleaned_rr:
                return cleaned_rr

        imgs: list[str] = []
        img_attrs = (
            "data-full-src", "data-original", "data-src", "data-cdn", "data-sv1", "data-sv2",
            "data-lazy-src", "data-lazy", "data-url", "data-image",
            "data-img", "data-echo", "data-cfsrc", "src",
        )

        def _extract_candidates(img_tag) -> list[str]:
            found: list[str] = []
            for srcset_attr in ("data-srcset", "srcset"):
                srcset = (img_tag.get(srcset_attr) or "").strip()
                if srcset:
                    best_entry = srcset.split(",")[-1].strip().split(" ")[0].strip()
                    if best_entry and not best_entry.startswith("data:") and best_entry not in found:
                        found.append(best_entry)
            for attr in img_attrs:
                val = (img_tag.get(attr) or "").strip()
                if val and not val.startswith("data:") and val not in found:
                    found.append(val)
            onerror_js = (img_tag.get("onerror") or "").strip()
            if onerror_js:
                for m in re.finditer(r"""(?:this\.src|src)\s*=\s*['"]([^'"]+)['"]""", onerror_js):
                    cand = m.group(1).strip()
                    if cand and not cand.startswith("data:") and cand not in found:
                        found.append(cand)
            return found

        reader_selectors = (
            ".reading-detail .page-chapter img, .reading-detail img, "
            ".reading-content img, .reading-box img, .read-content img, .reading img, "
            ".chapter-content img, .chapter_content img, .chapter-c img, .chapter-detail img, "
            ".page-chapter img, .page-break img, .box-reading img, .content-chapter img, "
            ".container-chapter img, .list-img img, .chapter-imgs img, .img-chapter img, "
            "#chapter_content img, #chapter-content img, #vungdoc img, #vung-doc img, "
            ".vung-doc img, .vung_doc img, #reader img, .viewer img, .comic-viewer img, "
            "article img, main img, .container img, .content img"
        )
        matched_dom_tags = soup.select(reader_selectors)
        lazy_placeholder_count = sum(
            1
            for im in matched_dom_tags
            if (im.get("src") or "").strip().startswith("data:")
            and not any((im.get(a) or "").strip() for a in img_attrs[:-1])
        )
        for img in matched_dom_tags:
            cands = [self._normalize_url(c, chapter_url) for c in _extract_candidates(img) if _is_valid(c)]
            if cands:
                packed = "|".join(dict.fromkeys(cands))
                if packed not in imgs:
                    imgs.append(packed)

        # Chỉ dùng kết quả DOM nếu không bị lazy-load placeholder che mất trang sau
        if imgs and lazy_placeholder_count == 0:
            return _dedupe_preserve_order(imgs)

        # 2. Fallback: tìm trong script (loại bỏ thumbnail -w200/-w360/-w575 trong story-images, giữ nguyên thứ tự)
        script_imgs: list[str] = []
        thumb_re = re.compile(r"/story-images/.*?-w(?:150|200|300|360|400|575)-", re.IGNORECASE)
        for script in soup.find_all("script"):
            script_text = str(script)
            if script_text:
                cleaned_script = script_text.replace("\\/", "/")
                matches = re.findall(r'https?://[^\s\"<>\\]+?\.(?:jpg|jpeg|png|webp|avif)', cleaned_script, re.IGNORECASE)
                for raw_u in matches:
                    if _is_valid(raw_u) and not thumb_re.search(raw_u):
                        normalized = self._normalize_url(raw_u, chapter_url)
                        if normalized not in script_imgs and any(k in normalized.lower() for k in ("/manga-images/", "/storage/", "/uploads/", "/images/", "/cdn/", "/data/")):
                            script_imgs.append(normalized)

        if script_imgs:
            return _dedupe_preserve_order(script_imgs)

        if imgs:
            return _dedupe_preserve_order(imgs)

        excluded_tags = {"header", "footer", "nav", "aside"}
        excluded_tokens = (
            "header", "footer", "navbar", "sidebar", "related", "recommend",
            "comment", "modal", "popup", "menu", "breadcrumb", "social", "ads"
        )
        for img in soup.find_all("img"):
            if any(
                p.name in excluded_tags
                or any(
                    tok in (" ".join(p.get("class") or []) + " " + (p.get("id") or "")).lower()
                    for tok in excluded_tokens
                )
                for p in img.parents
            ):
                continue

            cands = [self._normalize_url(c, chapter_url) for c in _extract_candidates(img) if _is_valid(c)]
            if not cands:
                continue

            meta_hint = (
                f"{img.get('alt') or ''} {img.get('id') or ''} "
                f"{' '.join(img.get('class') or [])} {cands[0]}"
            ).lower()
            if any(
                h in meta_hint
                for h in ("trang", "page", "chap", "chuong", "comic", "manga", "truyen", "cdn", "storage", "/0", "/1", "/manga-images/")
            ):
                packed = "|".join(dict.fromkeys(cands))
                if packed not in imgs:
                    imgs.append(packed)

        if imgs:
            return _dedupe_preserve_order(imgs)

        url_pattern = re.compile(
            r"""["']((?:https?:)?//[^"'\s<>\\]+\.(?:jpg|jpeg|png|webp|avif)(?:\?[^"'\s<>\\]*)?)["']""",
            re.IGNORECASE,
        )
        for script in soup.find_all("script"):
            script_text = str(script)
            if script_text:
                cleaned_script = script_text.replace("\\/", "/")
                for match in url_pattern.finditer(cleaned_script):
                    raw_u = match.group(1)
                    if _is_valid(raw_u) and not thumb_re.search(raw_u):
                        normalized = self._normalize_url(raw_u, chapter_url)
                        if normalized not in imgs:
                            imgs.append(normalized)

        if not imgs:
            total_imgs = len(soup.find_all("img"))
            raise RuntimeError(
                f"Không tìm thấy ảnh nào trong chương (URL={chapter_url}, Title='{page_title}', TotalImgTags={total_imgs})."
            )

        return _dedupe_preserve_order(imgs)
