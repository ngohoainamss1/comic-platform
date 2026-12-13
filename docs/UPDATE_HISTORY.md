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

### 5. Tiến trình Cào chương Tự động & Quản lý Task Nền (Tháng 12, 2026)
- Hoàn thành cào thành công thêm các chương mới (tổng số chapters đạt 61+), tự động cập nhật Edge Catalog và đồng bộ dữ liệu quản trị D1 thành công.
- Đảm bảo tuân thủ quy tắc strict project scope (`project/comic-platform` only) và duy trì ghi chép đầy đủ trong mọi tác vụ.
