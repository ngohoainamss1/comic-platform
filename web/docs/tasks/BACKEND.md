# Nhiệm vụ: Backend và database

## Mục tiêu
Thay dữ liệu demo bằng API có xác thực, migration và database gọn theo `DATABASE.md`.

## Đã sẵn sàng
- `database/migrations/0001_initial.sql`: schema SQLite portable.
- `database/seeds/0001_demo.sql`: dữ liệu demo trung tính.
- `backend/API.md`: contract endpoint MVP.

## Thứ tự
1. Chọn một DB và tạo migration cho series, chapters, tags, users, bookmarks, progress.
2. Thêm read API cho catalog, search, chi tiết và reader.
3. Thêm write API có auth cho bookmark, progress, comment/report.
4. Thêm daily aggregates và snapshot BXH; không ghi từng page view.

## Không làm ngay
Không làm importer, full-text search, recommendation hay nhiều database trước khi CRUD/backup chạy ổn.
