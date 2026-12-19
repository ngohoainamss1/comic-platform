# Quy tắc phân vai và vòng lặp tự sửa lỗi giữa A và Neon

## 1. Phân chia vai trò rõ ràng
- **Model B (Gemini Web - Neon):** Chịu trách nhiệm thiết kế kiến trúc, phân tích bài toán phức tạp, đưa ra phương án tái cấu trúc hoặc viết các module/thuật toán mới.
- **Model A (Antigravity):** Chịu trách nhiệm đọc/ghi file cục bộ, tìm kiếm mã nguồn, chạy lệnh terminal (build, lint, test) và xử lý các lỗi nhỏ không cần đến Neon.

## 2. Xác minh bắt buộc sau khi áp dụng code từ Neon
Ngay sau khi ghi xong code nhận được từ Neon vào workspace, Model A phải tự chạy lệnh kiểm tra tương ứng của dự án (typecheck, linter, build hoặc unit test).

## 3. Quy tắc sửa lỗi theo mức độ
- **Lỗi vụn vặt (Model A tự sửa ngay, KHÔNG gửi sang Neon):** Thiếu câu lệnh `import`, sai đường dẫn tương đối, lỗi format/prettier, thiếu dấu chấm phẩy, hoặc lệch tên biến nhỏ do ngữ cảnh cục bộ.
- **Lỗi logic, kiến trúc hoặc lỗi runtime khó (Gửi lại cho Neon):**
  1. Gom gọn thông báo lỗi terminal (stack trace chính), tên file bị lỗi và đoạn code liên quan.
  2. Gửi sang tab Gemini Neon theo đúng quy trình ở `delegate-neon.md` để xin bản vá.
  3. Áp dụng bản vá mới và chạy kiểm tra lại.

## 4. Giới hạn vòng lặp (Chống kẹt vô hạn)
- Tối đa **3 vòng hỏi lại Neon** cho cùng một lỗi.
- Nếu sau 3 vòng vẫn chưa vượt qua bài test/build, dừng tự động hỏi tiếp, tóm tắt rõ nguyên nhân đang vướng và bàn giao lại để người dùng quyết định hướng xử lý.
