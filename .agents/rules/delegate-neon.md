# Quy tắc giao việc cho Gemini Web (Model Neon)

Áp dụng khi người dùng yêu cầu hỏi ý kiến, thiết kế giải pháp, review kiến trúc hoặc viết code bằng **Gemini Web / Neon** qua MCP `gemini-web-browser`.

## 1. Khóa đúng tab Gemini Web (Bắt buộc)
- Gọi `list_pages` để tìm tab có URL chứa `gemini.google.com`.
- Gọi `select_page` chuyển sang đúng `pageId` đó.
- **TUYỆT ĐỐI KHÔNG** dùng `new_page` hoặc tải lại trang (`navigate_page`) để tránh làm giao diện reset khỏi model **Neon** đang chọn sẵn.
- Nếu không thấy tab `gemini.google.com`, dừng ngay và báo người dùng mở tab Gemini, chọn model Neon trước.

## 2. Đóng gói đề bài chuẩn hóa trước khi gửi
Trước khi gửi prompt sang Neon, Model A phải gom đủ ngữ cảnh cần thiết (cấu trúc thư mục liên quan, nội dung các file cần sửa, ràng buộc kỹ thuật) và **luôn chèn đoạn yêu cầu định dạng sau vào cuối prompt gửi cho Neon**:
> "Trả lời ngắn gọn phương án thực hiện. Với mỗi file cần tạo mới hoặc chỉnh sửa, đặt toàn bộ mã nguồn hoàn chỉnh vào một khối code block chuẩn Markdown, dòng đầu tiên trong mỗi block ghi đúng đường dẫn file theo mẫu `// FILE: path/to/file.ext` (hoặc `# FILE: ...` với Python/YAML)."

## 3. Đếm số phản hồi cũ và gửi prompt
1. Gọi `evaluate_script` để lưu số lượng phản hồi cũ (`beforeCount`):
   ```js
   () => document.querySelectorAll('model-response, message-content').length
   ```
2. Gọi `take_snapshot` lấy `uid` của ô nhập liệu (`textbox` / `contenteditable`) ở cuối trang.
3. Dùng `fill` dán toàn bộ prompt vào ô nhập liệu, sau đó nhấn `Enter` hoặc `click` nút Gửi (`Send` / `Gửi`).

## 4. Chờ Neon viết xong hoàn toàn và lấy code sạch
KHÔNG gọi `take_snapshot` ngay sau khi gửi. Gọi `evaluate_script` với đoạn mã sau (thay `BEFORE_COUNT` bằng số đếm ở mục 3):

```js
async () => {
  const beforeCount = BEFORE_COUNT;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const maxWaitMs = 180000;
  const start = Date.now();
  let lastLen = -1;
  let stableTicks = 0;

  while (Date.now() - start < maxWaitMs) {
    await sleep(1500);

    const stopBtn = document.querySelector(
      'button[aria-label*="Stop"], button[aria-label*="Dừng"]'
    );
    const responses = document.querySelectorAll('model-response, message-content');
    const copyBtns = document.querySelectorAll(
      'button[aria-label*="Copy"], button[aria-label*="Sao chép"]'
    );

    if (responses.length <= beforeCount) continue;

    const latest = responses[responses.length - 1];
    const currentText = (latest.innerText || '').trim();
    const isFinished = !stopBtn && copyBtns.length > 0 && currentText.length > 0;

    if (isFinished) {
      if (currentText.length === lastLen) {
        stableTicks++;
        if (stableTicks >= 3) {
          const codeBlocks = Array.from(latest.querySelectorAll('pre code')).map(
            (el, index) => {
              const langClass = Array.from(el.classList).find((c) =>
                c.startsWith('language-')
              );
              return {
                index,
                language: langClass ? langClass.replace('language-', '') : 'text',
                code: el.textContent || ''
              };
            }
          );

          return {
            status: 'done',
            turnCount: responses.length,
            summaryText: currentText,
            codeBlocks
          };
        }
      } else {
        stableTicks = 0;
      }
    }
    lastLen = currentText.length;
  }

  return { status: 'timeout' };
}
```

## 5. Thực thi kết quả trên workspace cục bộ
- Nếu `status === "timeout"`: Gọi `take_snapshot` kiểm tra xem trang có hiện CAPTCHA, lỗi mạng hay đăng xuất không rồi báo người dùng xử lý tay.
- If `status === "done"`:
  - Chỉ lấy mã nguồn từ `codeBlocks[i].code` (không copy thủ công từ `summaryText` để tránh dính chữ giao diện).
  - Xóa dòng comment đánh dấu `// FILE: ...` nếu không cần thiết, rồi tạo/cập nhật file đúng đường dẫn trong dự án.
  - Báo cáo ngắn gọn các file đã tạo/sửa theo phương án của Neon.
