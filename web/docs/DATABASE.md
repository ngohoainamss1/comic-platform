# Thiết kế database gọn và có thể dự toán

## Mục tiêu và giới hạn
Database chỉ lưu dữ liệu có cấu trúc và chỉ mục cần thiết; ảnh bìa/trang truyện, file export và manifest lớn nằm ở object storage. Tối ưu schema giúp giảm dung lượng và số thao tác, nhưng không thể bảo đảm web chạy miễn phí trọn một năm nếu chưa biết lưu lượng và quota thực tế. Gói miễn phí, giá và chính sách nội dung thay đổi; xác minh lại trước khi triển khai và theo dõi trong vận hành.

## Bảng MVP

| Bảng | Dữ liệu | Quy tắc tiết kiệm |
|---|---|---|
| `series` | Tên, slug, mô tả ngắn, tác giả, trạng thái, timestamps | ID số nguyên; giới hạn độ dài; không lưu HTML dựng sẵn hay bản sao metadata không dùng |
| `chapters` | `series_id`, nhãn chương, số thứ tự, ngôn ngữ, thời điểm đăng | ID số nguyên; `sequence_no` là số thứ tự ổn định; không lặp lại tiêu đề bộ truyện trong từng chương |
| `chapter_assets` hoặc manifest | Khóa object, số trang, checksum/phiên bản | Ưu tiên lưu manifest trang trong object storage; DB chỉ giữ object key, số trang và checksum |
| `tags`, `series_tags` | Thể loại và liên kết N:N | Một bảng tag dùng chung; khóa ghép cho bảng liên kết |
| `users` | Tài khoản tối thiểu cần cho đăng nhập | Không thu thập hồ sơ, email hoặc trường cá nhân không cần thiết |
| `comments` | Nội dung, bộ/chương, tác giả, trạng thái kiểm duyệt, ngày tạo | Giới hạn nội dung khoảng 2.000 ký tự; không lưu IP; xóa mềm để kiểm duyệt/khôi phục |
| `series_likes`, `comment_likes` | Một lượt thích theo người dùng và mục tiêu | Unique constraint `(user_id, target_id)` để chống trùng; không ghi một event mới mỗi lần người dùng bấm bật/tắt |
| `bookmarks` | Truyện người dùng lưu để đọc sau | Unique `(user_id, series_id)`; không dùng chung với tiến độ đọc |
| `reading_progress` | Chương/trang đọc gần nhất theo người dùng và bộ | Một dòng `(user_id, series_id)`, cập nhật bằng upsert; không lưu lịch sử từng lần lật trang |
| `content_reports` | Báo cáo bình luận/truyện cần kiểm duyệt | Chỉ giữ trạng thái và lý do ngắn; xóa/ẩn theo retention policy |
| `series_daily_stats` | Lượt xem/ngày theo bộ | Lưu tổng hợp theo ngày, không lưu từng page view; giữ các chỉ số cần cho BXH |
| `leaderboard_snapshots` | Kết quả top theo kỳ | Tạo định kỳ; lưu top N, không tính lại toàn bộ khi từng khách mở trang |

Tùy cách triển khai, `chapter_assets` có thể thay bằng một `manifest_key` trên chương và manifest JSON ngoài database. Không đặt danh sách hàng trăm URL ảnh trong một cột database nếu có thể tạo key object có quy tắc hoặc đọc manifest từ storage.

## Khóa và chỉ mục
- Dùng `INTEGER PRIMARY KEY` cho ID nội bộ ở SQLite; dùng khóa ghép cho bảng nối nhỏ. Nếu cần ID từ nguồn nhập, đặt unique constraint trên `(source_id, external_id)` thay vì lưu URL dài làm khóa.
- Tạo chỉ mục theo truy vấn thật, ví dụ `chapters(series_id, sequence_no)`, `comments(series_id, created_at, id)`, `comments(chapter_id, created_at, id)`, `series_daily_stats(day, series_id)`.
- Dùng unique index cho `series.slug`, external ID, liên kết tag, lượt thích và khóa chống trùng chương.
- Không tạo index cho mọi cột; index làm tăng dung lượng và chi phí ghi. Đo truy vấn chậm rồi mới bổ sung.
- Phân trang bằng cursor (`created_at`, `id`) thay cho `OFFSET` sâu. Chỉ chọn cột cần thiết, không tải toàn bộ comment hay trang ảnh cùng lúc.
- Lưu nội dung văn bản một lần, giới hạn độ dài, không lưu JSON lớn, HTML render, log debug hoặc dữ liệu analytics thô trong DB chính.

## Bình luận, lượt đọc và BXH
- Bình luận cần giới hạn độ dài, phân trang mới nhất, trạng thái `visible/hidden/deleted` và công cụ báo cáo/kiểm duyệt. Rate limit ở tầng edge/API; không dùng database làm bộ đếm request tức thời.
- Lượt thích yêu cầu user đã đăng nhập hoặc cơ chế chống lạm dụng có thời hạn; chỉ lưu một trạng thái hiện tại cho mỗi user/mục tiêu. Không lưu IP để chống spam.
- Bookmarks là trạng thái riêng với `reading_progress`: một cái ghi danh sách muốn đọc, cái kia giữ vị trí đọc gần nhất.
- Có thể giữ tag blacklist trong local storage để tiết kiệm DB; chỉ lưu theo tài khoản nếu cần đồng bộ đa thiết bị và người dùng đồng ý.
- Báo cáo nội dung đi vào hàng đợi kiểm duyệt với trạng thái và log xử lý; giới hạn tần suất gửi, không lưu IP hoặc thông tin thừa.
- Không ghi một row cho từng lượt xem. Gộp lượt xem theo ngày và bộ qua worker/queue hoặc analytics có quota phù hợp; nếu chưa có queue, chỉ tăng bộ đếm sau khi rate limit/cache và chấp nhận số liệu xấp xỉ.
- Tạo snapshot BXH theo giờ/ngày từ thống kê tổng hợp, rồi cache kết quả. Tuần/tháng được tính từ daily aggregates; không quét toàn bộ comments/views trên mỗi request.
- BXH dịch giả/cộng tác viên chỉ làm sau MVP: lưu credit theo chương/vai trò và tổng hợp định kỳ, không cộng điểm bằng cách quét từng chương trong request trang chủ.
- Giữ `series_daily_stats` theo thời hạn đủ cho bảng tuần/tháng và xu hướng cần thiết; sau đó gộp thành tổng tháng hoặc xóa theo chính sách lưu giữ đã công bố.
- Đặt giới hạn bình luận/page, top N và kết quả tìm kiếm. Đừng lưu mọi sự kiện đọc, tìm kiếm hay cuộn trang nếu không dùng chúng.

## Dung lượng ảnh và database
- Binary ảnh không nằm trong DB. DB lưu object key/version/checksum; object storage chịu phần lớn dung lượng truyện.
- Dùng ảnh WebP/AVIF ở chất lượng đủ đọc, giữ bản gốc riêng nếu có quyền và cần biên tập lại. Đặt cache immutable bằng URL có version.
- Cân nhắc manifest ảnh theo chương trong object storage để không tạo một row DB cho từng trang khi catalog lớn. Vẫn lưu số trang và checksum trong DB để kiểm tra toàn vẹn.
- Không nén từng trường text tùy tiện: gây phức tạp truy vấn và thường không đáng với metadata ngắn. Đo kích thước database/index thực tế trước khi đổi định dạng.

## Ước tính mục tiêu 12 tháng
Trước khi chọn nhà cung cấp, điền dự báo theo tháng cho số bộ truyện mới, chương mới, số trang ảnh, lượt xem, bình luận và tài khoản. Tách hai ngân sách:

```text
DB 12 tháng ≈ metadata bộ + metadata chương + comment giữ lại
             + user/likes/progress + daily aggregates + indexes + backup headroom
Object storage 12 tháng ≈ tổng bytes ảnh mới mỗi tháng × 12
                         + bìa/thumbnail + bản gốc cần giữ
Bandwidth 12 tháng ≈ số lượt tải trang ảnh × bytes ảnh trung bình
```

- Đưa 100–500 bộ/chương dữ liệu mẫu vào DB, đo bytes trên mỗi bộ/chương/comment và kích thước index; ngoại suy theo dự báo, rồi cộng dự phòng tối thiểu 30%.
- Ước lượng riêng lưu trữ, số lần đọc/ghi, request object, bandwidth/egress, build và backup; quota “free” ở một mục không có nghĩa toàn bộ hệ thống miễn phí.
- Đặt cảnh báo ở 50%, 75% và 90% quota. Khi gần hạn mức, giảm analytics/BXH chi tiết và tần suất đồng bộ trước; ưu tiên giữ trang đọc, dữ liệu đã đăng và quy trình backup hoạt động.
- Tự động xóa log tạm/cache hết hạn theo chính sách; không tự xóa truyện, bình luận cần lưu hoặc bản gốc có quyền mà không có retention policy.
- Sao lưu ngoài nhà cung cấp chính và thử restore định kỳ. Theo dõi quota theo tháng; không giả định một mức miễn phí cố định trong cả năm.

## Điều kiện chọn SQLite/D1 hay Postgres
- D1/SQLite phù hợp catalog quan hệ nhỏ, thao tác CRUD và truy vấn đơn giản; cần kiểm tra quota reads/writes, giới hạn kích thước DB, transaction, backup/export và chính sách nội dung.
- Postgres/Supabase phù hợp khi cần truy vấn/quan hệ mạnh hơn hoặc tính năng auth tích hợp; có thể tốn quota hơn và gói miễn phí có thể giới hạn hoạt động/egress.
- Chỉ chọn sau khi chạy thử schema và workload đại diện trên gói dự kiến. Lưu SQL migrations và công cụ export để chuyển đổi; không viết phụ thuộc độc quyền trước khi cần.
