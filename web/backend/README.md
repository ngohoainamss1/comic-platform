# Backend foundation

Các migration SQLite portable tương thích D1: `0001_initial.sql` tạo dữ liệu nghiệp vụ, `0002_anonymous_sessions.sql` tạo session ẩn danh và `0003_google_oauth.sql` tạo OAuth state ngắn hạn. `database/seeds/0001_demo.sql` chỉ chứa dữ liệu demo trung tính.

Stack đã chọn là Cloudflare Workers + D1 + R2. `worker.js` triển khai API bằng D1 binding `DB`; R2 sẽ dùng binding `ASSETS`. `wrangler.example.toml` là mẫu cấu hình, không chứa database ID thật hay secret. Endpoint ghi tự tạo cookie session ẩn danh cho mọi độc giả để lưu bookmark, tiến độ, bình luận và báo cáo. Đăng nhập Google là tùy chọn: dữ liệu của thiết bị sẽ được gộp vào tài khoản để đồng bộ đa thiết bị.

Chưa triển khai production. Trước khi deploy, kiểm tra điều khoản nội dung, quota, backup/export, tạo D1 database và R2 bucket rồi áp dụng migration/seed bằng công cụ của Cloudflare. Giữ R2 private: chỉ Worker được phép đọc bucket và phải kiểm tra quyền trước khi cấp asset. API chương hiện cố ý không trả object key hoặc URL asset.

## Khởi tạo D1 (sau khi cài Wrangler và tạo database)

1. Tạo một D1 database và một R2 bucket riêng tư. Không bật public access cho bucket asset.
2. Sao chép `wrangler.example.toml` thành `wrangler.toml`, rồi thay `database_id` và `bucket_name` bằng tên/ID thật. Không commit file có ID hoặc secret thật.
3. Áp dụng lần lượt mọi file trong `database/migrations/` theo thứ tự tên: `0001_initial.sql`, `0002_anonymous_sessions.sql`, rồi `0003_google_oauth.sql`. Sau đó mới áp dụng `database/seeds/0001_demo.sql` nếu cần dữ liệu demo.
4. Trong Google Cloud Console, tạo OAuth client loại **Web application** và khai báo chính xác Authorized redirect URI: `https://TEN_MIEN/auth/google/callback`.
5. Điền `GOOGLE_CLIENT_ID` và `GOOGLE_REDIRECT_URI` trong `wrangler.toml`, sau đó đặt client secret qua `wrangler secret put GOOGLE_CLIENT_SECRET`. Không đưa client secret vào git.
6. Chạy Worker local và gọi `GET /api/v1/series`; sau đó thử `GET /auth/google` với redirect URI local đã khai báo trong Google.

Không chạy seed trên production nếu không chủ ý tạo dữ liệu mẫu. Cấu hình rate-limit/WAF cho API ghi và object storage trước khi mở asset reader.
