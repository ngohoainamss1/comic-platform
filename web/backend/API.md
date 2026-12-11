# API contract — Nebula Comics Backend (v1)

API đọc là public. Endpoint ghi tạo session ẩn danh bằng cookie `HttpOnly`, `SameSite=Lax` (tự động bật `Secure` trên HTTPS) cho mọi độc giả nên không bắt buộc đăng nhập. Session này định danh thiết bị để lưu bookmark/tiến độ và gắn bình luận/báo cáo. Người dùng có thể đăng nhập Google để chuyển dữ liệu session hiện tại sang tài khoản và dùng trên nhiều thiết bị. Không trả `manifest_key` trực tiếp ra API public.

## Auth & Session

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/auth/google` | Bắt đầu Google OAuth tùy chọn |
| `GET` | `/auth/google/callback` | Callback OAuth; chuyển dữ liệu guest sang tài khoản Google |
| `GET` | `/auth/me` | Trạng thái đăng nhập, handle và role hiện tại |
| `POST` | `/auth/logout` | Xóa session trên thiết bị hiện tại |

## Public Read & Reader Endpoints (`/api/v1`)

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/health` | Kiểm tra trạng thái service, D1 DB và R2 binding |
| `GET` | `/tags` | Danh sách thể loại kèm số lượng truyện đã publish |
| `GET` | `/series?cursor=&q=&tag=&status=&sort=` | Catalog cursor pagination, bộ lọc, tìm kiếm và sắp xếp (`latest`, `updated`, `title`, `popular`) |
| `GET` | `/series/:slug` | Chi tiết truyện, tags, chương, thống kê và `userState` (nếu có session) |
| `GET` | `/chapters/:id` | Metadata chương, `prevChapterId`/`nextChapterId`, và danh sách URL `/pages/:page` nếu R2 đã cấu hình |
| `GET` | `/chapters/:id/pages/:page` | Proxy ảnh trang chương từ private R2 bucket |
| `GET` | `/leaderboard?period=week` | Snapshot BXH đã cache (`week`, `month`, `all`) |
| `GET` | `/series/:id/comments?cursor=` | Bình luận `visible`, cursor pagination |
| `GET` | `/me/bookmarks` | Danh sách truyện đã bookmark của user hiện tại |
| `GET` | `/me/history` | Lịch sử đọc gần đây của user hiện tại |
| `PATCH` | `/me/profile` | Cập nhật tên hiển thị `{handle}` (3–40 ký tự) |
| `POST` | `/series/:id/view` | Ghi nhận lượt xem vào `series_daily_stats` |
| `POST` | `/series/:id/bookmark` | Bật/tắt bookmark của user hiện tại |
| `PUT` | `/series/:id/progress` | Upsert `{chapterId, pageNo}` |
| `DELETE` | `/series/:id/progress` | Xóa tiến độ đọc của truyện |
| `POST` | `/series/:id/comments` | Thêm bình luận `{body, chapterId?}`, giới hạn 2.000 ký tự |
| `POST` | `/reports` | Báo cáo `{reason, commentId?, seriesId?}`; phải có ít nhất một đối tượng |

## Admin & Moderation Endpoints (`/api/v1/admin/*`)

Yêu cầu `Authorization: Bearer <ADMIN_API_KEY>` hoặc session có role `admin` (hoặc `moderator` cho `/admin/reports*`).

| Method | Path | Mục đích |
|---|---|---|
| `GET` | `/admin/stats` | Thống kê tổng quan hệ thống (truyện, chương, tags, users, comments, reports, lượt xem hôm nay) |
| `POST` | `/admin/series` | Tạo truyện mới kèm tags |
| `PUT` | `/admin/series/:id` | Cập nhật thông tin truyện và tags |
| `DELETE` | `/admin/series/:id` | Xóa truyện cùng chương và tags liên quan |
| `POST` | `/admin/series/:id/chapters` | Tạo chương mới cho truyện |
| `DELETE` | `/admin/chapters/:id` | Xóa chương |
| `POST` | `/admin/tags` | Tạo thể loại mới |
| `DELETE` | `/admin/tags/:id` | Xóa thể loại |
| `GET` | `/admin/reports?status=open` | Danh sách báo cáo vi phạm |
| `PATCH` | `/admin/reports/:id` | Cập nhật trạng thái báo cáo (`reviewing`, `resolved`, `dismissed`) và tùy chọn `hideComment: true` |
| `POST` | `/admin/leaderboard/refresh` | Tính lại snapshot BXH (`week`, `month`, `all`) |
| `POST` | `/admin/import` | Import manifest JSON trực tiếp hoặc từ HTTPS URL công khai hợp lệ (chống SSRF) |

Mọi response lỗi dùng `{ "error": { "code": "...", "message": "..." } }`. Worker tích hợp rate limiting cho các route ghi (`POST`/`PUT`/`PATCH`/`DELETE`) và `/auth/*`, giới hạn kích thước JSON body (128 KB), và security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
