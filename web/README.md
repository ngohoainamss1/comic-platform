# Nebula Comics MVP

Bản MVP giao diện đọc truyện tranh thuần HTML, CSS và JavaScript (`index.html`, `styles.css`, `extras.css`, `app.js`), không có dependency hay bước build.

## Chạy local

Mở `index.html` bằng trình duyệt. Nếu cần server tĩnh cục bộ, dùng extension Live Server trong VS Code hoặc bất kỳ static server nào.

## Có sẵn

- Cổng xác nhận tuổi, menu mobile và tìm kiếm/lọc catalog.
- Card truyện, trang chi tiết, trình đọc mô phỏng, chọn chương, tiến độ đọc cục bộ.
- Bookmark, lịch sử đọc, bảng xếp hạng theo kỳ và bình luận minh họa.
- Dữ liệu demo trung tính, được giữ trong `app.js`; không kết nối API hay lấy nội dung từ website khác.

## Backend foundation

- `backend/worker.js` có read API D1 theo contract tại `backend/API.md`.
- `database/migrations/0001_initial.sql` và `database/seeds/0001_demo.sql` dùng SQLite portable, tương thích D1.
- Endpoint ghi hiện trả `auth_not_configured`; endpoint chương không trả object key hay URL ảnh khi object storage chưa được cấu hình.

## Chưa có

- Authentication, object storage, endpoint ghi hoạt động, upload/import, kiểm duyệt, đồng bộ đa thiết bị và triển khai hosting.

Quy ước dữ liệu và lộ trình backend ở `docs/DATABASE.md`, `docs/CONTENT_IMPORT.md` và `docs/WORKFLOW.md`.

