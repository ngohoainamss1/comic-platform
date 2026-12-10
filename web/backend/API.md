# API contract MVP

API đọc là public. Endpoint ghi tạo session ẩn danh bằng cookie `HttpOnly`, `Secure`, `SameSite=Lax` cho mọi độc giả nên không bắt buộc đăng nhập. Session này định danh thiết bị để lưu bookmark/tiến độ và gắn bình luận/báo cáo. Người dùng có thể đăng nhập Google để chuyển dữ liệu session hiện tại sang tài khoản và dùng trên nhiều thiết bị. Không trả `manifest_key` hay object URL ký riêng trong endpoint list catalog.

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/auth/google` | Bắt đầu Google OAuth tùy chọn |
| `GET` | `/auth/google/callback` | Callback OAuth; chuyển dữ liệu guest sang tài khoản Google |
| `GET` | `/auth/me` | Trạng thái đăng nhập và handle hiện tại |
| `POST` | `/auth/logout` | Xóa session trên thiết bị hiện tại |
| `GET` | `/series?cursor=&q=&tag=&status=` | Catalog cursor pagination, bộ lọc và tìm kiếm cơ bản |
| `GET` | `/series/:slug` | Chi tiết truyện, tags và chương đã publish |
| `GET` | `/chapters/:id` | Metadata chương và URL manifest được cấp theo quyền truy cập |
| `GET` | `/leaderboard?period=week` | Snapshot BXH đã cache |
| `GET` | `/series/:id/comments?cursor=` | Bình luận `visible`, cursor pagination |
| `POST` | `/series/:id/bookmark` | Bật/tắt bookmark của user hiện tại |
| `PUT` | `/series/:id/progress` | Upsert `{chapterId, pageNo}` |
| `POST` | `/series/:id/comments` | Thêm bình luận `{body, chapterId?}`, giới hạn 2.000 ký tự |
| `POST` | `/reports` | Báo cáo `{reason, commentId?, seriesId?}`; phải có ít nhất một đối tượng |

Mọi response lỗi dùng `{ "error": { "code": "...", "message": "..." } }`. Endpoint ghi validate JSON/input, kiểm tra quan hệ series/chapter ở server, và không nhận URL download tùy ý. Google OAuth yêu cầu `GOOGLE_CLIENT_ID`, `GOOGLE_REDIRECT_URI` và secret `GOOGLE_CLIENT_SECRET` chỉ được đặt trong secret manager. Trước khi deploy public, cấu hình rate-limit/WAF cho các route `POST`/`PUT` và `/auth/*`.
