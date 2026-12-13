# 📚 Comic Platform - System Specification & Architecture

## 1. Tổng quan Hệ thống
Comic Platform là nền tảng đọc truyện tranh (Manga/Hentai/Webtoon) hiện đại, tối ưu hóa tốc độ cao, hoạt động với mô hình **Zero-Cost Serverless & Edge Architecture**, loại bỏ hoàn toàn các ràng buộc chi phí cloud database truyền thống.

## 2. Các Thành phần Cốt lõi (Core Architecture)

```mermaid
graph TD
    A[Nguồn Truyện (VinaHentai / NetTruyen)] -->|Crawler / sync_manager.py| B[(Local SQLite DB: comic.db)]
    B -->|Backup & Restore| C[(GitHub Edge Backup Repo: comic-backup)]
    C -->|Static JSON / Gzip Snapshot| D[Cloudflare Worker API]
    D -->|Edge Cache & Static Fallback| E[Vite React SPA / Admin Panel]
    F[Telegram Storage Channel] -->|Image Proxy & Multi-Token Batch Upload| E
```

### A. Crawler Pipeline (`scripts/crawler/sync_manager.py`)
- **Oldest-First Discovery**: Quét catalog từ truyện cũ đến mới, lưu con trỏ tiến trình tự động (`site_settings`).
- **Ưu tiên chương ngắn**: Hàng đợi `sync_jobs` tự động sắp xếp các bộ $\le 10$ chương lên trước để lấp đầy catalog nhanh chóng.
- **Đa luồng hiệu năng cao**: Hỗ trợ 16-32 Chapter Workers và 16-32 Image Workers, kết hợp ma trận sharding GitHub Actions (12 shards) cho tốc độ cào tối đa.

### B. Lưu trữ Hình ảnh & Cloud Storage (`uploader.py`)
- Lưu trữ file ảnh trang truyện trực tiếp vào **Telegram Channel** (`TG_STORAGE_CHANNEL_ID`) với hệ thống xoay vòng và tự động fallback đa token (`TG_BOT_TOKEN`) khi gặp lỗi 401/403/404.
- Dự phòng backup trên GitHub repository (`GH_BACKUP_REPO`).

### C. Giao diện & Frontend (`apps/web` & Cloudflare Worker API)
- Giao diện VinaHentai UI tối ưu mobile/desktop, tính năng đọc truyện phân trang/slicing, lịch sử đọc, bình luận, và hệ thống tìm kiếm thông minh.
- Trang quản trị Admin đồng bộ trực tiếp qua Cloudflare D1 và GitHub Edge Store.
