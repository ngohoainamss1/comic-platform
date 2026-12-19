# Quy tắc bảo vệ phiên Gemini Web và tránh CAPTCHA

## 1. Gộp yêu cầu thành gói việc lớn (Không spam)
- Tuyệt đối không gửi từng câu hỏi lặt vặt hoặc từng hàm nhỏ liên tiếp sang Gemini Web.
- Luôn gom toàn bộ bối cảnh, yêu cầu chức năng và danh sách file cần thiết kế thành **1 prompt đầy đủ** cho mỗi tác vụ lớn.

## 2. Cảnh báo làm mới hội thoại khi DOM nặng
- Kiểm tra giá trị `turnCount` trả về từ script ở quy tắc `delegate-neon.md`.
- Khi `turnCount >= 15`, sau khi hoàn thành tác vụ hiện tại, nhắc người dùng bấm **New chat** trên tab Gemini Chrome và chọn lại model **Neon** để tránh trình duyệt bị chậm hoặc lỗi timeout script.

## 3. Dừng an toàn khi gặp xác minh
- Nếu `take_snapshot` phát hiện màn hình yêu cầu đăng nhập Google, CAPTCHA, thông báo hết hạn mức hoặc lỗi kết nối, **dừng ngay lập tức** mọi thao tác tự động trên trình duyệt và thông báo để người dùng xử lý trực tiếp trên cửa sổ Chrome.
