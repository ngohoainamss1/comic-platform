# Quy tắc thiết kế

## Tham chiếu
Nguồn quan sát: ảnh trong `mẫu web/` (chụp 2026-11-03) và HTML trang chủ `vinahentai.beer`. Dùng như tham khảo bố cục và nhịp thị giác, không sao chép nhận diện hoặc tài sản của trang đó.

## Hướng giao diện
- Mobile-first, nền xanh than rất tối, bề mặt card tối hơn một chút, chữ trắng/xám sáng; màu tím/hồng dùng cho CTA, tab đang chọn và liên kết. Giữ tương phản đủ đọc.
- Header gọn gồm logo dự án, tìm kiếm, menu; điều hướng chính gồm trang chủ, thể loại, xếp hạng và mục nổi bật.
- Trang chủ chia thành các khối rõ: truyện nổi bật dạng carousel, truyện mới dạng lưới 2 cột trên điện thoại, BXH có tab theo kỳ, bình luận gần đây và chân trang.
- Trang thể loại có ô tìm kiếm, chỉ mục chữ cái và danh sách thể loại có mô tả ngắn/số lượng.
- Menu di động dạng panel; trang tìm thể loại dùng lưới nhiều cột. Dùng dialog có nút đóng, focus rõ và hỗ trợ phím Escape.
- Trang truyện cần bìa, tên, tác giả, thể loại, mô tả, trạng thái, chương và hành động đọc/đọc tiếp.
- Trình đọc ưu tiên ảnh theo chiều dọc, điều khiển chương trước/sau, chế độ cuộn/trang, nhớ vị trí đọc và nút quay lại đầu trang.
- Cổng 18+ cần thông tin rõ, lựa chọn tiếp tục/rời trang và lưu lựa chọn tối thiểu cần thiết. Không coi cổng này là xác minh tuổi hay tư vấn pháp lý.

## Chức năng thấy trên trang tham khảo
Trang chủ hiện có link công khai cho tìm kiếm thường/nâng cao, đăng nhập/đăng ký, BXH, gọi truyện ngẫu nhiên, danh sách truyện, thể loại, cẩm nang và các trang điều khoản/quyền riêng tư/DMCA. Menu trong ảnh mẫu còn có lịch sử đọc, lọc thể loại không thích, trò xếp hình và cửa hàng. Trang chủ có các khu truyện hot/mới, bình luận, BXH dịch giả và bảng xếp hạng cộng đồng.

Các mục này được ghi nhận từ HTML trang chủ và ảnh menu ngày 2026-11-03. Chưa thao tác từng luồng sau đăng nhập; link công khai không chứng minh mọi tính năng còn hoạt động hay được bao gồm trong MVP.

## Phạm vi tính năng đề xuất
- **MVP cần có:** đăng ký/đăng nhập quản trị và độc giả nếu có tài khoản; tìm kiếm với thể loại/trạng thái/sắp xếp; danh sách và chi tiết truyện; trình đọc chương; lịch sử/tiến độ đọc; lưu truyện yêu thích; bình luận, báo cáo và kiểm duyệt; BXH theo kỳ; truyện ngẫu nhiên; trang quyền riêng tư, điều khoản, bản quyền và liên hệ.
- **Sau MVP:** hồ sơ độc giả, đánh giá, BXH dịch giả/cộng tác viên, thông báo chương mới, bộ lọc thể loại không thích, gợi ý truyện và công cụ quản lý danh sách đọc.
- **Tùy chọn, chỉ làm khi có nhu cầu:** trò chơi nhỏ, cửa hàng hoặc tính năng “triệu hồi”/gamification. Chúng tăng chi phí vận hành và kiểm duyệt, không giúp luồng đọc cốt lõi.
- Tìm kiếm nâng cao cần có phân trang và bộ lọc rõ; nếu catalog còn nhỏ, truy vấn chuẩn hóa/index đủ dùng. Chỉ thêm full-text search khi số liệu cho thấy tìm kiếm hiện tại không đáp ứng và dịch vụ DB hỗ trợ phù hợp.
- Danh sách thể loại không thích nên lưu cục bộ ở trình duyệt trước; đồng bộ lên tài khoản chỉ khi người dùng bật tính năng này.

## Chuyển động và tương tác
- Ưu tiên chuyển động ngắn, nhẹ: hover/focus trên card, chuyển tab, mở/đóng menu, carousel kéo ngang và trạng thái loading dạng skeleton.
- Chuyển động không được làm layout nhảy; tôn trọng `prefers-reduced-motion`; mọi thao tác có thể dùng bằng bàn phím và cảm ứng.
- Không tự động phát âm thanh/video. Không dùng parallax nặng hoặc animation liên tục làm chậm trình đọc.
- Ảnh mẫu không đủ chứng minh thư viện hay thời lượng animation của trang gốc. Trước khi chọn thư viện, kiểm tra trực tiếp hành vi trên trang và chỉ tái tạo hành vi cần thiết.

## Quy tắc ảnh và nội dung
- Dùng ảnh demo được cấp phép trong môi trường phát triển. Không lấy ảnh từ trang tham khảo.
- Bìa có tỉ lệ nhất quán; dùng placeholder giữ kích thước để tránh layout shift. Lazy-load ảnh dưới màn hình đầu, ưu tiên tải ảnh đầu trang.
- Phân biệt rõ nhãn nội dung người lớn; không đưa nội dung người lớn vào dữ liệu demo công khai.
- Không dùng hoặc lưu nội dung có người chưa thành niên trong bối cảnh tình dục. Mọi nội dung người lớn phải hợp pháp và có quyền phân phối.

## Responsive và khả năng tiếp cận
- Kiểm tra tối thiểu ở chiều rộng 360, 768 và 1280 px; nội dung không tràn ngang.
- Vùng chạm khoảng 44px trở lên; trạng thái focus nhìn thấy; tiêu đề có phân cấp; nút có nhãn dễ hiểu.
- Tương phản theo WCAG AA khi khả thi. Không chỉ dùng màu để truyền đạt trạng thái.
