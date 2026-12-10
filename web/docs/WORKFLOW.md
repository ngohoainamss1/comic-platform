# Quy trình và lộ trình

## Cách làm việc
1. Đọc `PROJECT_STATUS.md` và chỉ tài liệu liên quan tới tác vụ.
2. Chọn một đầu ra nhỏ, xác định tiêu chí hoàn thành trước khi sửa.
3. Làm thay đổi tập trung; không thêm thư viện nếu nền tảng đã đáp ứng.
4. Cập nhật trạng thái, quyết định và việc tiếp theo trong `PROJECT_STATUS.md`.
5. Báo lại thay đổi và giới hạn còn tồn tại. Chạy kiểm tra khi người dùng yêu cầu hoặc khi cần để tránh lỗi rõ ràng.

## Các giai đoạn

### 0. Chốt nội dung và điều kiện vận hành
- Xác định nguồn truyện, quyền sử dụng, độ tuổi người dùng và khu vực phục vụ. Với đồng bộ, lấy API/feed/export và quyền sử dụng từ chủ sở hữu nguồn.
- Kiểm tra điều khoản của host, DB, object storage, CDN và domain cho nội dung dự kiến.
- Hoàn thành khi có quyết định bằng văn bản về nội dung và dịch vụ.

### 1. MVP giao diện
- Trang chủ, danh sách/thể loại, tìm kiếm thường/nâng cao, chi tiết truyện, trình đọc responsive, truyện ngẫu nhiên và BXH theo kỳ.
- Lịch sử/tiến độ đọc, bookmarks, bình luận có báo cáo/kiểm duyệt và các trang chính sách cơ bản.
- Dữ liệu demo hợp pháp, trạng thái rỗng/loading/lỗi, điều hướng bàn phím và mobile.
- Hoàn thành khi luồng từ trang chủ tới đọc chương dùng được trên điện thoại và desktop.

### 2. Quản trị và lưu trữ
- Schema catalog/chương/trang truyện, bình luận, báo cáo, bookmarks, lượt thích, tiến độ đọc, thống kê/BXH; upload ảnh, tối ưu ảnh, phân quyền admin và importer theo `CONTENT_IMPORT.md` cùng `DATABASE.md`.
- Hoàn thành khi có thể thêm thủ công hoặc import nguồn được cấp phép; chạy lại import không tạo truyện/chương trùng, chỉ chương mới được thêm và có log kiểm toán.

### 3. An toàn và hiệu năng
- Rà soát quyền, upload, rate limit, cache, ảnh responsive, SEO cơ bản và khả năng truy cập.
- Đo tải trang/ảnh trên mạng di động; sửa nút thắt theo số liệu.

### 4. Triển khai và vận hành
- Deploy staging, cấu hình domain/HTTPS, backup/restore, cảnh báo hạn mức, dự toán dung lượng 12 tháng và quy trình gỡ nội dung.
- Chỉ phát hành khi điều khoản dịch vụ và yêu cầu pháp lý đã được kiểm tra.

## Không làm trong MVP
- Microservices, nhiều database, tìm kiếm vector, recommendation AI, app native và hệ thống quảng cáo.
- Trò chơi, cửa hàng/gamification và BXH dịch giả nâng cao trước khi luồng đọc cốt lõi có người dùng.
- Chuyển đổi tên miền nhằm né lệnh chặn hoặc che giấu nguồn gốc vận hành.
