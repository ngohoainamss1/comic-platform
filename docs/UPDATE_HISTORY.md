# 🚀 Comic Platform - Lịch sử Cập nhật & Tiến trình Phát triển (Update History)

## Các Cột mốc & Bản cập nhật Chính

### 1. Nâng cấp Hiệu năng X1000 Ultra-Parallel Sharding (Tháng 12, 2026)
- **Sharding Ma trận 12 Shards**: Phân phối hàng đợi `sync_jobs` cho 12 GitHub Actions runners chạy song song.
- **384 Luồng đồng thời**: Mỗi shard vận hành 32 Chapter Workers và 32 Image Workers, kết hợp cơ chế retry/backoff cho GitHub git/blobs API để triệt tiêu lỗi 403 Forbidden.

### 2. Tối ưu hóa GitHub Edge Store & Zero-D1-Quota Architecture
- Đưa GitHub Edge JSON Store (`comics.json`, `comics/<slug>.json`, `chapters/<id>.json`, `full-snapshot.json.gz`) làm nguồn dữ liệu chính cho Cloudflare Worker API.
- Đạt **0 D1 reads/writes** cho các endpoint catalog công khai, giúp trang web đọc cực nhanh và không bao giờ bị nghẽn quota database.
- Cải tiến script `backup_d1_and_sqlite.py` hỗ trợ khôi phục và sao lưu tự động an toàn (`--best-effort`).

### 3. Nâng cấp Trang Quản trị Admin & Sửa lỗi D1 Insert Constraint
- Thêm script `sync_db_to_d1_admin.py` để đồng bộ SQLite sang Cloudflare D1.
- Sửa lỗi `UNIQUE constraint failed: comics.id` bằng cách sử dụng `INSERT OR REPLACE INTO comics`, giúp trang quản trị Admin hiển thị đầy đủ thống kê, danh sách truyện và chương mà không gặp lỗi HTTP 500.

### 6. Nâng cấp Crawl Queue & Auto-Ingest 6 Tiếng + Pool Đa Bot Telegram (Tháng 12, 2026)
- **Đa Bot Telegram Mở rộng vô hạn (`uploader.py` & `imageProxy.ts`)**: Hỗ trợ đồng thời 4 bot (và mở rộng không giới hạn qua `TG_BOT_TOKEN`, `TG_BOT_TOKENS`, `TG_BOT_TOKEN_1..N`). Bỏ global `_TG_LOCK`, chuyển sang `_TelegramBotPool` cách ly cooldown HTTP 429 theo từng bot kết hợp `sendMediaGroup` (gom tối đa 10 trang/request) và `fetchFromTelegramMultiBot` trên Cloudflare Worker.
- **Chạy liên tục 6 Tiếng (`crawl-queue.yml`, `auto-ingest.yml`, `sync_manager.py`)**: 20 shards song song (`timeout-minutes: 360`, `CRAWLER_MAX_RUNTIME_SECONDS: 20400`), chế độ `CRAWLER_CONTINUOUS=1` tự hồi sinh job lỗi và quét tịnh tiến thêm trang catalog khi hết hàng đợi, cùng job `finalize` hợp nhất toàn bộ shard DB an toàn không xung đột Git.
- **Đồng bộ & Chống ghi đè `auto-ingest.yml`**: Nâng cấp `auto-ingest.yml` dùng chung đa bot Telegram, sửa lỗi thiếu `--merge-remote` (chống ghi đè dữ liệu của `crawl-queue.yml`), sửa `inputs.mode` và chuẩn hóa cấu hình `SLICE_TARGET_HEIGHT`/`SLICE_MAX_HEIGHT`.
- **Tối ưu Pipeline & Discovery**: Song song hóa `oldest_first` discovery, dùng chung `_DOWNLOAD_POOL` (48 luồng) và cache `StandardHtmlRssAdapter` theo origin.
