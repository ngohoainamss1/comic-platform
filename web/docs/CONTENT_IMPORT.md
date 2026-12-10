# Nhập và đồng bộ truyện

## Phạm vi
Tính năng này nhập nội dung người vận hành sở hữu hoặc được chủ sở hữu cấp quyền phân phối. Nguồn hợp lệ gồm API/feed/export có tài liệu và quyền sử dụng rõ ràng. Không tạo crawler để lấy truyện, chương hay ảnh từ website bên thứ ba khi chưa được cho phép; robots.txt hoặc truy cập công khai không thay thế giấy phép.

## Manifest quyền trước khi kết nối
Mỗi nguồn cần ghi:
- Chủ sở hữu và người cấp phép, liên hệ xử lý khiếu nại.
- Cơ sở quyền sử dụng; loại dữ liệu/tài sản được nhập; khu vực, thời hạn và điều kiện ghi công.
- URL/tên API hoặc định dạng export chính thức, ngày kiểm tra điều khoản và ngày hết hạn quyền.
- Có cho phép lưu trữ, chuyển đổi định dạng ảnh, cache/CDN và đồng bộ định kỳ hay không.

Không chạy import nếu manifest thiếu quyền phân phối cho trường dữ liệu hoặc file sẽ được công khai.

## Quy tắc khớp bộ truyện
1. Ưu tiên khóa ổn định từ nguồn đã cấp phép (`source_id` + `source_series_id`). Đặt unique constraint trên cặp này.
2. Nếu nguồn không cấp ID, tìm ứng viên bằng tiêu đề chuẩn hóa, tác giả, ngôn ngữ và năm; chỉ gợi ý cho quản trị viên xác nhận, không tự gộp bằng fuzzy match.
3. Nếu chưa có bộ đã xác nhận, tạo bộ mới và ghi `source_id`, giấy phép, thời điểm import và external ID.
4. Nếu đã có, cập nhật metadata được cấp quyền khi có thay đổi; không thay nội dung/ảnh đang xuất bản một cách âm thầm.

## Quy tắc chương và chống trùng
- Khóa duy nhất ưu tiên `(series_id, source_chapter_id)`. Nếu không có external ID, dùng số chương chuẩn hóa + ngôn ngữ + nhánh/phiên bản; cho phép kiểm tra thủ công khi có xung đột.
- Mỗi lần chạy là idempotent: cùng một đầu vào chạy lại nhiều lần vẫn tạo đúng một bộ và một bản ghi cho mỗi chương.
- Với bộ đã tồn tại, mặc định chỉ thêm chương hợp lệ chưa có. Chương có checksum giống nhau được xem là không đổi; checksum khác đưa vào trạng thái cần xem xét, không ghi đè ảnh đã phát hành tự động.
- Không xóa chương khi nguồn bỏ chúng, không tự đổi số thứ tự, không ghi đè bản dịch/metadata biên tập nội bộ. Sửa hoặc gỡ nội dung cần thao tác có log của quản trị viên.
- Lưu ngày phát hành của nguồn, thời điểm đồng bộ, trạng thái import và checksum cho từng ảnh/chương.

## Luồng chạy an toàn
1. **Preview**: lấy trang metadata cần thiết, hiển thị bộ/chương sẽ tạo, bổ sung, thay đổi hoặc xung đột; chưa ghi dữ liệu công khai.
2. **Validate**: kiểm tra manifest quyền còn hiệu lực, schema, MIME bằng bytes, kích thước, thứ tự trang và giới hạn tệp.
3. **Stage**: tải tài sản được cấp quyền vào vùng tạm, chuẩn hóa ảnh, tính checksum; không nhận URL do người dùng tùy ý.
4. **Commit**: trong transaction, upsert bộ/chương theo khóa ổn định; chỉ publish khi toàn bộ file của chương vượt kiểm tra.
5. **Audit**: ghi người chạy, nguồn, kết quả, ID được thêm/bỏ qua, lỗi và thời điểm; cung cấp nút rollback metadata và dọn object tạm.

Giới hạn kết nối bằng allowlist host HTTPS, timeout, giới hạn redirect và dung lượng; chặn loopback, private/link-local IP và địa chỉ metadata để tránh SSRF. Tôn trọng giới hạn/API terms, `Retry-After`, backoff có jitter và nút dừng đồng bộ. Lưu token nguồn trong secret store, không trong database công khai hay frontend.

## Tiêu chí hoàn thành
- Chạy import lần đầu tạo được bộ và chương hợp lệ; chạy lại không tạo bản trùng.
- Bộ đã có chỉ nhận chương mới; thay đổi nội dung cũ được báo để duyệt, không âm thầm ghi đè.
- Không có quyền hoặc manifest hết hạn thì import bị chặn trước khi tải/publish.
- Có preview, log, giới hạn tải, xử lý lỗi có thể retry và hướng dẫn khôi phục.
