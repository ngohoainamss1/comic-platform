# scripts/pipeline/uploader.py
import os
import re
import json
import time
import base64
import random
import threading
from concurrent.futures import ThreadPoolExecutor
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


class RateLimitError(Exception):
    pass


_HTTP_POOL = httpx.Client(
    timeout=httpx.Timeout(90.0, connect=15.0),
    limits=httpx.Limits(max_connections=256, max_keepalive_connections=128),
)


def parse_bot_tokens(bot_token: str = "") -> list[str]:
    """Thu thập toàn bộ Telegram bot tokens từ tham số và biến môi trường.

    Hỗ trợ mở rộng không giới hạn số lượng bot qua:
    - TG_BOT_TOKEN (1 hoặc nhiều token phân cách bởi dấu phẩy / khoảng trắng / xuống dòng)
    - TG_BOT_TOKENS (danh sách token bổ sung)
    - TG_BOT_TOKEN_1, TG_BOT_TOKEN_2, ..., TG_BOT_TOKEN_N
    """
    raw_sources: list[str] = []
    if bot_token:
        raw_sources.append(bot_token)
    for env_key in ("TG_BOT_TOKEN", "TG_BOT_TOKENS"):
        val = os.getenv(env_key, "").strip()
        if val and val not in raw_sources:
            raw_sources.append(val)

    numbered_keys: list[tuple[int, str]] = []
    for k, v in os.environ.items():
        m = re.fullmatch(r"TG_BOT_TOKEN_(\d+)", k.strip(), re.IGNORECASE)
        if m and v.strip():
            numbered_keys.append((int(m.group(1)), v.strip()))
    numbered_keys.sort(key=lambda item: item[0])
    for _, val in numbered_keys:
        raw_sources.append(val)

    tokens: list[str] = []
    seen: set[str] = set()
    for src in raw_sources:
        for part in re.split(r"[\s,;]+", src.strip()):
            tok = part.strip()
            if tok and tok not in seen:
                seen.add(tok)
                tokens.append(tok)
    return tokens


class _TelegramBotPool:
    """Quản lý pool đa bot Telegram: chia tải đều, cách ly cooldown 429 theo từng bot."""

    def __init__(self, max_inflight_per_bot: int = 4):
        self._lock = threading.Lock()
        self._max_inflight = max(1, max_inflight_per_bot)
        self._rr_idx = 0
        self._cooldown_until: dict[str, float] = {}
        self._bad_tokens: set[str] = set()
        self._inflight: dict[str, int] = {}

    def pick_token(self, tokens: list[str]) -> str:
        if not tokens:
            raise RuntimeError("Không có Telegram bot token nào được cấu hình.")

        while True:
            now = time.monotonic()
            wait_secs = 0.0
            with self._lock:
                healthy = [t for t in tokens if t not in self._bad_tokens]
                if not healthy:
                    healthy = list(tokens)

                ready = [
                    t
                    for t in healthy
                    if self._cooldown_until.get(t, 0.0) <= now
                    and self._inflight.get(t, 0) < self._max_inflight
                ]
                if ready:
                    # Ưu tiên bot ít inflight nhất, xoay vòng để chia đều tải
                    start = self._rr_idx % len(ready)
                    ordered = ready[start:] + ready[:start]
                    chosen = min(ordered, key=lambda t: self._inflight.get(t, 0))
                    self._rr_idx = (self._rr_idx + 1) % max(1, len(tokens))
                    self._inflight[chosen] = self._inflight.get(chosen, 0) + 1
                    return chosen

                # Nếu tất cả đang cooldown, tính thời gian chờ ngắn nhất
                cooled = [self._cooldown_until.get(t, 0.0) - now for t in healthy if self._cooldown_until.get(t, 0.0) > now]
                if cooled and len(cooled) == len(healthy):
                    wait_secs = min(max(0.1, min(cooled)), 5.0)
                else:
                    wait_secs = 0.05

            time.sleep(wait_secs)

    def release(self, token: str):
        with self._lock:
            cur = self._inflight.get(token, 0)
            if cur > 0:
                self._inflight[token] = cur - 1

    def mark_rate_limited(self, token: str, retry_after: float):
        with self._lock:
            self._cooldown_until[token] = max(
                self._cooldown_until.get(token, 0.0),
                time.monotonic() + min(max(1.0, retry_after), 45.0),
            )

    def mark_bad_token(self, token: str):
        with self._lock:
            self._bad_tokens.add(token)


_BOT_POOL = _TelegramBotPool(
    max_inflight_per_bot=int(os.getenv("TG_MAX_INFLIGHT_PER_BOT", "4"))
)


def _handle_tg_response(res: httpx.Response, token: str = ""):
    if res.status_code == 429:
        retry_after = 5
        try:
            retry_after = int(res.json().get("parameters", {}).get("retry_after", 5))
        except Exception:
            pass
        if token:
            _BOT_POOL.mark_rate_limited(token, retry_after)
        else:
            time.sleep(min(retry_after, 30))
        raise RateLimitError(f"Telegram 429 Too Many Requests (cooldown {retry_after}s)")
    res.raise_for_status()
    payload = res.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram lỗi: {payload}")
    return payload["result"]


@retry(
    stop=stop_after_attempt(6),
    wait=wait_exponential(multiplier=1.2, min=1, max=20),
    retry=retry_if_exception_type((RateLimitError, httpx.RequestError)),
)
def upload_to_telegram(file_path: str, bot_token: str, channel_id: str, caption: str = "") -> str:
    tokens = parse_bot_tokens(bot_token)
    if not tokens:
        tokens = [bot_token]

    filename = os.path.basename(file_path)
    last_err = None

    for _ in range(len(tokens)):
        token = _BOT_POOL.pick_token(tokens)
        url = f"https://api.telegram.org/bot{token}/sendDocument"
        try:
            with open(file_path, "rb") as f:
                files = {"document": (filename, f, "image/avif")}
                data = {"chat_id": channel_id, "caption": caption[:1000]}
                res = _HTTP_POOL.post(url, data=data, files=files, timeout=45.0)

            if res.status_code in (401, 403, 404):
                _BOT_POOL.mark_bad_token(token)
                last_err = RuntimeError(f"Telegram HTTP {res.status_code}: {res.text[:200]}")
                continue

            result = _handle_tg_response(res, token=token)
            doc = result.get("document") or result.get("sticker") or result.get("photo") or result.get("video")
            if not doc or "file_id" not in doc:
                for _, v in result.items():
                    if isinstance(v, list) and v and isinstance(v[-1], dict) and "file_id" in v[-1]:
                        return v[-1]["file_id"]
                    if isinstance(v, dict) and "file_id" in v:
                        return v["file_id"]
                raise RuntimeError(f"Không nhận được file_id từ Telegram: {result}")
            return doc["file_id"]
        except RateLimitError:
            raise
        except httpx.RequestError as req_err:
            last_err = req_err
            continue
        except Exception as e:
            if "404" in str(e) or "401" in str(e) or "403" in str(e):
                _BOT_POOL.mark_bad_token(token)
                last_err = e
                continue
            raise
        finally:
            _BOT_POOL.release(token)

    raise RuntimeError(f"Tất cả các bot token đều thất bại khi upload ảnh lên Telegram. Lỗi cuối: {last_err}")


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1.2, min=1, max=20),
    retry=retry_if_exception_type((RateLimitError, httpx.RequestError)),
)
def _send_telegram_media_chunk(
    chunk: list[tuple[str, str]],
    tokens: list[str],
    channel_id: str,
) -> list[str]:
    if len(chunk) == 1:
        fp, cap = chunk[0]
        return [upload_to_telegram(fp, ",".join(tokens), channel_id, caption=cap)]

    token = _BOT_POOL.pick_token(tokens)
    url = f"https://api.telegram.org/bot{token}/sendMediaGroup"
    media_payload = []
    opened_files = []
    files_dict = {}

    try:
        for idx, (fp, cap) in enumerate(chunk):
            attach_key = f"file_{idx}"
            media_payload.append(
                {
                    "type": "document",
                    "media": f"attach://{attach_key}",
                    "caption": cap[:1000],
                }
            )
            fh = open(fp, "rb")
            opened_files.append(fh)
            files_dict[attach_key] = (os.path.basename(fp), fh, "image/avif")

        data = {
            "chat_id": channel_id,
            "media": json.dumps(media_payload, ensure_ascii=False),
        }
        res = _HTTP_POOL.post(url, data=data, files=files_dict, timeout=90.0)
    finally:
        for fh in opened_files:
            try:
                fh.close()
            except Exception:
                pass
        if "res" not in locals():
            _BOT_POOL.release(token)

    try:
        if res.status_code in (401, 403, 404):
            _BOT_POOL.mark_bad_token(token)
            raise httpx.RequestError(f"Bot token invalid HTTP {res.status_code}")

        results = _handle_tg_response(res, token=token)
        file_ids: list[str] = []
        for msg in results:
            doc = msg.get("document") or msg.get("sticker")
            if not doc or "file_id" not in doc:
                raise RuntimeError(f"Thiếu file_id trong phản hồi sendMediaGroup: {msg}")
            file_ids.append(doc["file_id"])
        if len(file_ids) != len(chunk):
            raise RuntimeError(f"sendMediaGroup trả về {len(file_ids)}/{len(chunk)} file_id")
        return file_ids
    finally:
        _BOT_POOL.release(token)


def _chunk_items_by_count_and_size(
    items: list[tuple[str, str]],
    max_items: int = 10,
    max_bytes: int = 50 * 1024 * 1024,
) -> list[list[tuple[str, str]]]:
    chunks: list[list[tuple[str, str]]] = []
    cur: list[tuple[str, str]] = []
    cur_bytes = 0
    for fp, cap in items:
        try:
            sz = os.path.getsize(fp)
        except OSError:
            sz = 0
        if cur and (len(cur) >= max_items or (cur_bytes + sz) > max_bytes):
            chunks.append(cur)
            cur = []
            cur_bytes = 0
        cur.append((fp, cap))
        cur_bytes += sz
    if cur:
        chunks.append(cur)
    return chunks


def upload_batch_to_telegram(
    items: list[tuple[str, str]],
    bot_token: str,
    channel_id: str,
    chunk_size: int = 10,
) -> list[str]:
    """Tải lên đồng thời theo nhóm (sendMediaGroup x10) trên nhiều bot Telegram để đạt tốc độ tối đa."""
    if not items:
        return []

    tokens = parse_bot_tokens(bot_token)
    if not tokens:
        tokens = [bot_token]

    use_media_group = os.getenv("TG_USE_MEDIA_GROUP", "1").strip() != "0"
    if use_media_group and len(items) >= 2:
        chunks = _chunk_items_by_count_and_size(items, max_items=max(2, min(10, chunk_size)))

        def _upload_chunk(idx_chunk: tuple[int, list[tuple[str, str]]]) -> tuple[int, list[str]]:
            c_idx, chunk = idx_chunk
            try:
                fids = _send_telegram_media_chunk(chunk, tokens, channel_id)
                return c_idx, fids
            except Exception:
                # Fallback an toàn về upload từng ảnh nếu sendMediaGroup gặp lỗi cục bộ
                fids = [
                    upload_to_telegram(fp, ",".join(tokens), channel_id, caption=cap)
                    for fp, cap in chunk
                ]
                return c_idx, fids

        max_workers = max(1, min(len(chunks), len(tokens) * 3, 24))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_upload_chunk, (i, ch)) for i, ch in enumerate(chunks)]
            chunk_results = [f.result() for f in futures]
        chunk_results.sort(key=lambda x: x[0])
        out_ids: list[str] = []
        for _, fids in chunk_results:
            out_ids.extend(fids)
        return out_ids

    def _upload_single_indexed(idx_item: tuple[int, tuple[str, str]]) -> tuple[int, str]:
        idx, (fp, cap) = idx_item
        fid = upload_to_telegram(fp, ",".join(tokens), channel_id, caption=cap)
        return idx, fid

    max_workers = min(max(8, len(tokens) * 4), len(items), 32)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_upload_single_indexed, (i, item)) for i, item in enumerate(items)]
        results = [f.result() for f in futures]
    results.sort(key=lambda x: x[0])
    return [fid for _, fid in results]


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type(httpx.RequestError),
)
def upload_to_github_backup(
    file_path: str,
    repo_path: str,
    gh_repo: str,
    gh_token: str,
) -> str:
    if not gh_repo or not gh_token:
        return ""

    clean_path = repo_path.lstrip("/")
    api_url = f"https://api.github.com/repos/{gh_repo}/contents/{clean_path}"
    headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    with open(file_path, "rb") as f:
        b64_content = base64.b64encode(f.read()).decode("utf-8")

    existing = _HTTP_POOL.get(api_url, headers=headers)
    sha = existing.json().get("sha") if existing.status_code == 200 else None
    body = {"message": f"backup: {clean_path}", "content": b64_content, "branch": "main"}
    if sha:
        body["sha"] = sha
    put_res = _HTTP_POOL.put(api_url, headers=headers, json=body)
    if put_res.status_code in (200, 201):
        return clean_path

    return ""


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
)
def _create_github_blob(
    local_path: str,
    clean_repo_path: str,
    gh_repo: str,
    headers: dict,
) -> tuple[str, str]:
    with open(local_path, "rb") as f:
        b64_content = base64.b64encode(f.read()).decode("utf-8")
    blob_url = f"https://api.github.com/repos/{gh_repo}/git/blobs"
    res = _HTTP_POOL.post(blob_url, headers=headers, json={"content": b64_content, "encoding": "base64"})
    res.raise_for_status()
    return clean_repo_path, res.json()["sha"]


def upload_batch_to_github_backup(
    files: list[tuple[str, str]],
    gh_repo: str,
    gh_token: str,
    commit_message: str = "backup: batch chapter pages",
) -> dict[str, str]:
    if not files or not gh_repo or not gh_token:
        return {}

    headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    base_api = f"https://api.github.com/repos/{gh_repo}"

    try:
        clean_items = [(lp, rp.lstrip("/")) for lp, rp in files]
        tree_entries = []
        uploaded_map: dict[str, str] = {}

        with ThreadPoolExecutor(max_workers=12) as pool:
            futures = [
                pool.submit(_create_github_blob, lp, rp, gh_repo, headers)
                for lp, rp in clean_items
            ]
            for fut in futures:
                clean_rp, blob_sha = fut.result()
                tree_entries.append(
                    {"path": clean_rp, "mode": "100644", "type": "blob", "sha": blob_sha}
                )
                uploaded_map[clean_rp] = clean_rp

        for attempt in range(1, 6):
            ref_res = _HTTP_POOL.get(f"{base_api}/git/ref/heads/main", headers=headers)
            ref_res.raise_for_status()
            latest_commit_sha = ref_res.json()["object"]["sha"]

            commit_res = _HTTP_POOL.get(f"{base_api}/git/commits/{latest_commit_sha}", headers=headers)
            commit_res.raise_for_status()
            base_tree_sha = commit_res.json()["tree"]["sha"]

            tree_res = _HTTP_POOL.post(
                f"{base_api}/git/trees",
                headers=headers,
                json={"base_tree": base_tree_sha, "tree": tree_entries},
            )
            tree_res.raise_for_status()
            new_tree_sha = tree_res.json()["sha"]

            new_commit_res = _HTTP_POOL.post(
                f"{base_api}/git/commits",
                headers=headers,
                json={
                    "message": commit_message,
                    "tree": new_tree_sha,
                    "parents": [latest_commit_sha],
                },
            )
            new_commit_res.raise_for_status()
            new_commit_sha = new_commit_res.json()["sha"]

            patch_res = _HTTP_POOL.patch(
                f"{base_api}/git/refs/heads/main",
                headers=headers,
                json={"sha": new_commit_sha},
            )
            if patch_res.status_code in (409, 422) and attempt < 5:
                time.sleep(0.4 * attempt + random.uniform(0.1, 0.8))
                continue
            patch_res.raise_for_status()
            return uploaded_map

        return {}
    except Exception as e:
        print(f"[Cảnh báo GitHub Backup Batch] {e}")
        return {}
