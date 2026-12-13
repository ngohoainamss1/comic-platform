# 💬 Comic Platform - Nhật ký Hội thoại & Hướng dẫn Tác vụ AI (AI Chat Context Log)

Tài liệu này tổng hợp bối cảnh các yêu cầu trọng tâm của Người dùng (User) và giải pháp kỹ thuật đã triển khai, giúp các phiên làm việc của AI sau này nắm bắt chính xác ngữ cảnh, quy tắc và trạng thái hệ thống.

---

## 1. Các Yêu cầu & Quyết định Kiến trúc Quan trọng từ User

### A. Vấn đề "Mất dữ liệu truyện/chương khi cào"
- **Ngữ cảnh**: User phàn nàn rằng sau mỗi đợt chạy GitHub Actions workflow (`auto-ingest.yml` / `crawl-queue.yml`), một số truyện hoặc chương mới cào ở local bị biến mất.
- **Nguyên nhân**: Các workflow chạy lệnh `--restore-sqlite` từ GitHub Backup, ghi đè file `comic.db` cũ lên local.
- **Giải pháp**: Xây dựng quy trình đồng bộ liên tục sau mỗi đợt cào lớn (`python scripts/backup_d1_and_sqlite.py --source sqlite --best-effort`) và cải tiến cơ chế backup/restore an toàn.

### B. Vấn đề "Trang Admin chưa hiển thị chính xác & lỗi 500"
- **Ngữ cảnh**: Trang quản trị Admin báo lỗi *"Không thể tải thống kê hệ thống"* hoặc lỗi ràng buộc cơ sở dữ liệu D1.
- **Giải pháp**: Tạo script `sync_db_to_d1_admin.py` đồng bộ SQLite sang Cloudflare D1, đồng thời sửa câu lệnh chèn thành `INSERT OR REPLACE INTO comics` để tránh xung đột khóa chính `comics.id`.

### C. Vấn đề "Cần tốc độ cào siêu tốc x100 / x1000"
- **Ngữ cảnh**: User yêu cầu tối ưu hóa tối đa tốc độ cào hàng vạn chương truyện.
- **Giải pháp**: Xây dựng kiến trúc **1000x Ultra-Parallel Sharding** trong `.github/workflows/crawl-queue.yml` (12 shards đồng thời, mỗi shard 32 Chapter/Image workers, tổng cộng 384 luồng song song), kèm theo cơ chế retry/backoff chống lỗi GitHub API 403.

### E. Vấn đề "Giao diện web thay đổi / mất trạng thái UI chuẩn VinaHentai"
- **Ngữ cảnh**: User yêu cầu kiểm tra phần giao diện bị thay đổi và khôi phục lại các bản sửa đổi UI mới nhất (Floating bottom pill navigation, Leaderboard 1:1, Genres directory, Vinahentai Hot).
- **Giải pháp**: Xác nhận các commit UI chuẩn (`7fd815d`, `eaf6fe8`, `ae783e2`), đồng thời bump `EDGE_CATALOG_CACHE_VERSION` lên `v5` (`2026-12-14-recovery-v5-exact-vinahentai-ui`) để ép Cloudflare Worker xóa cache cũ, đồng bộ D1 và tải lại toàn bộ giao diện chuẩn VinaHentai.


---

## 2. Quy tắc Làm việc dành cho AI (Guidelines for AI Agents)
1. **Quality First**: Luôn ưu tiên độ chính xác, an toàn dữ liệu và tính ổn định của hệ thống lên trên hết.
2. **Zero D1 Quota Cost**: Ưu tiên đọc catalog qua GitHub Edge JSON Store (`comics.json`, `comics/<slug>.json`) để tiết kiệm tối đa quota D1.
3. **Robust Fallback**: Mọi thao tác uploader Telegram hoặc backup GitHub đều phải có cơ chế retry/fallback tự động.
