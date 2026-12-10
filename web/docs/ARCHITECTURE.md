# Đề xuất kiến trúc và chi phí

## Nguyên tắc
Không có cách bảo đảm website có lưu lượng lớn luôn miễn phí. Gói miễn phí thường giới hạn dung lượng, lượt đọc/ghi, băng thông, build, CPU và có thể cấm nội dung người lớn. Đọc điều khoản và giá hiện hành trước khi đăng nội dung; đặt cảnh báo hạn mức và kế hoạch xuất dữ liệu.

## Phương án MVP đã chọn
- Frontend: giữ MVP tĩnh hiện tại và phục vụ cùng Worker/Pages; chỉ chuyển sang framework khi có yêu cầu SEO/SSR cụ thể.
- API/edge: Cloudflare Workers. Xác minh điều khoản nội dung, giới hạn request/CPU và chi phí tại thời điểm triển khai.
- Database: Cloudflare D1 là nguồn dữ liệu chính, dùng schema SQLite hiện có; xem `DATABASE.md`.
- Ảnh: Cloudflare R2 private, binding `ASSETS`. Không lưu ảnh nhị phân trong D1, không bật public bucket, và không trả object key/URL trực tiếp từ catalog.
- Domain: bắt đầu với một tên miền chính thức và HTTPS. Giữ bản sao dữ liệu, mã nguồn và quy trình khôi phục; chỉ dùng tên miền thay thế cho sự cố hoặc chuyển đổi được phép, không nhằm tránh chặn.

## Tối ưu ảnh
- Giữ bản gốc có quyền sử dụng trong kho riêng; tạo bản phục vụ web bằng pipeline tự động.
- Bìa/thumbnail: resize đúng kích thước hiển thị, tạo WebP và AVIF khi thiết bị hỗ trợ; khai báo `srcset`/`sizes`, width/height, lazy-load ảnh ngoài màn hình đầu.
- Trang truyện: giữ độ phân giải đủ đọc chữ; thử WebP trước, so sánh trực quan với bản gốc. Không giảm chất lượng quá mức hoặc chuyển AVIF mù quáng nếu chữ nét bị nhòe.
- Không tạo mọi biến thể trước khi biết nhu cầu. Theo dõi bytes/trang, cache hit, thời gian tải ở mạng di động và dung lượng lưu.
- CDN cache ảnh theo URL có version/hash; thay ảnh thì đổi URL. Không proxy ảnh không rõ quyền từ website khác.

## Nhập truyện và đồng bộ chương
- Chỉ kết nối nguồn mà chủ sở hữu cho phép, qua API/feed/export được tài liệu hóa; xem `CONTENT_IMPORT.md` cho quy tắc chống trùng và cập nhật an toàn.
- Mỗi nguồn có adapter riêng để đổi dữ liệu nguồn thành schema nội bộ. Không cho phép URL tùy ý để tránh SSRF; allowlist host, chỉ HTTPS, chặn IP nội bộ/metadata và giới hạn redirect, kích thước, thời gian tải.
- Ghi nguồn, chủ sở hữu quyền, phạm vi cấp phép và thời hạn vào manifest trước khi import. Chạy preview trước lần đầu; giữ log về nội dung được tạo/cập nhật.
- Import metadata DB và object ảnh theo hai bước: upload vào khu vực tạm, kiểm tra checksum, rồi commit bản ghi trong transaction. Dọn object tạm mồ côi theo lịch.
- Khóa duy nhất theo ID ổn định của nguồn; nếu nguồn không có ID, dùng khóa thay thế có kiểm tra thủ công. Không tự gộp chỉ vì tên truyện giống nhau.
- Đồng bộ gia tăng chỉ thêm chương chưa có. Không xóa chương khi nguồn biến mất và không ghi đè trang ảnh hiện có nếu checksum khác mà chưa có quy tắc được cấp phép.

## Bảo mật và vận hành
- Tách quyền đọc công khai và quản trị; bật MFA cho admin, kiểm tra quyền ở server, giới hạn tốc độ login/API và ghi log thao tác quản trị.
- Upload qua endpoint có xác thực; giới hạn kích thước/số lượng, kiểm tra định dạng bằng nội dung file, đổi tên ngẫu nhiên, loại bỏ metadata EXIF và lưu ở vùng không chạy mã.
- Dùng truy vấn tham số hóa, validate input theo schema, encode output, CSRF protection cho session cookie, CSP và HTTPS.
- Không đưa khóa bí mật vào frontend, git hay tài liệu. Dùng secret manager/env của host; luân chuyển khóa nếu bị lộ.
- Sao lưu DB định kỳ và thử khôi phục; kiểm tra checksum/cỡ file trước khi xóa bản gốc. Xuất manifest metadata để chuyển nhà cung cấp.
- Theo dõi uptime, lỗi 4xx/5xx, dung lượng/băng thông, request ảnh và chi phí. Đặt giới hạn để tránh hóa đơn bất ngờ.

## Rủi ro cần xác minh trước khi chọn dịch vụ
- Chính sách nhà cung cấp về nội dung 18+ và nội dung có bản quyền; nhiều nền tảng, cổng thanh toán hoặc CDN có hạn chế riêng.
- Gói miễn phí có thể đổi điều khoản, ngừng dịch vụ hoặc không gồm băng thông ảnh lớn.
- Cổng xác nhận 18+ không đảm bảo đáp ứng luật tại nơi vận hành/phục vụ.
- Không thể bảo đảm tránh việc ISP hoặc cơ quan có thẩm quyền chặn truy cập. Phương án an toàn là tuân thủ quy định, phản hồi yêu cầu hợp lệ và có kế hoạch khôi phục khi lỗi hạ tầng.
- Không thể cam kết gói miễn phí đủ một năm khi chưa biết lượt xem, số chương/trang, số bình luận và chính sách nhà cung cấp. Lập dự toán theo `DATABASE.md`, đo dữ liệu thật và rà soát quota/điều khoản hàng tháng.
