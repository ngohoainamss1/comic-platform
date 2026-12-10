# Hướng dẫn Hợp tác 2 Tab Antigravity CLI (Mặc định Tiếng Việt)

Tài liệu này hướng dẫn cách thiết lập và vận hành hệ thống **2 Tab Antigravity CLI (`agy`) mặc định chạy bằng Tiếng Việt** sử dụng script Python chống lỗi cú pháp batch.

---

## 1. Tổng quan kiến trúc & Vai trò
- **Tab 1 (Kiến trúc sư trưởng / Lập kế hoạch - Architect)**: Chạy Antigravity CLI (`agy`) ở `--mode plan`, giao tiếp và lập kế hoạch hoàn toàn bằng **Tiếng Việt**.
- **Tab 2 (Lập trình viên cao cấp / Thực thi - Developer)**: Chạy Antigravity CLI (`agy`) ở `--mode auto`, thực thi code, chạy test và báo cáo bằng **Tiếng Việt**.

---

## 2. Cách khởi chạy nhanh (Mặc định Tiếng Việt)
Chạy file batch launcher từ thư mục `COGNITIVE-MESH/`:
```powershell
.\COGNITIVE-MESH\launch_agy_tabs.bat
```
Hoặc chạy trực tiếp script Python:
```powershell
python COGNITIVE-MESH\launch_agy_tabs.py
```
