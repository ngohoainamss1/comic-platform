# Hướng dẫn Deploy lên Cloudflare

> Cập nhật: 2026-11-03 | Stack: Cloudflare Pages (frontend) + Workers (backend) + D1 (database) + R2 (assets)

---

## Tổng quan kiến trúc

`
Người dùng
  │
  ▼
Cloudflare Pages (index.html, styles.css, extras.css, app.js)
  │  └─ _headers / _redirects được Pages đọc tự động
  │
  ▼  fetch("/api/v1/..." hoặc "/auth/...")
Cloudflare Worker  (backend/worker.js)
  ├─ D1  Database  (schema + migrations)
  └─ R2  Bucket    (ảnh bìa, trang truyện — private)
`

Frontend và Worker nên dùng **cùng một domain** để cookie SameSite=Lax hoạt động và
tránh CORS. Cách đơn giản nhất là dùng Cloudflare Pages + Worker đính kèm Pages
(Pages Functions / "Service Binding" không cần Workers routes riêng).

---

## Yêu cầu

| Công cụ | Phiên bản tối thiểu | Ghi chú |
|---|---|---|
| Node.js | 18+ | chạy Wrangler |
| Wrangler CLI | 3.x | 
pm i -g wrangler |
| Tài khoản Cloudflare | Free tier đủ dùng | xác minh email |

---

## Bước 1 — Cài Wrangler & đăng nhập

`ash
npm install -g wrangler
wrangler login
# Trình duyệt mở, đăng nhập Cloudflare rồi đóng lại.
wrangler whoami   # kiểm tra Account ID
`

Lưu **Account ID** — cần dùng ở bước sau.

---

## Bước 2 — Tạo D1 Database

`ash
wrangler d1 create nebula-comics
`

Output trả về:
`
✅ Successfully created DB 'nebula-comics'
[[d1_databases]]
binding = "DB"
database_name = "nebula-comics"
database_id = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
`

Sao chép database_id để điền vào wrangler.toml.

---

## Bước 3 — Tạo R2 Bucket

`ash
wrangler r2 bucket create nebula-comics-assets
# KHÔNG bật public access — Worker sẽ kiểm tra quyền trước khi trả asset.
`

---

## Bước 4 — Tạo ackend/wrangler.toml

Sao chép file mẫu rồi điền các giá trị thật:

`ash
cp backend/wrangler.example.toml backend/wrangler.toml
`

Chỉnh sửa ackend/wrangler.toml:

`	oml
name = "nebula-comics-api"
main = "worker.js"
compatibility_date = "2026-11-03"

[[d1_databases]]
binding = "DB"
database_name = "nebula-comics"
database_id = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"   # ← paste từ bước 2

[[r2_buckets]]
binding = "ASSETS"
bucket_name = "nebula-comics-assets"

[vars]
GOOGLE_CLIENT_ID     = "xxxxxx.apps.googleusercontent.com"   # ← từ Google Console
GOOGLE_REDIRECT_URI  = "https://TEN_MIEN_CUAR_BAN/auth/google/callback"
ALLOWED_ORIGIN       = "https://TEN_MIEN_CUAR_BAN"
`

> **Không commit file này vào git.** Đã được thêm vào .gitignore.

---

## Bước 5 — Đặt Secret (không ghi vào file)

`ash
wrangler secret put GOOGLE_CLIENT_SECRET --config backend/wrangler.toml
# Dán client secret từ Google Console, Enter.

wrangler secret put SESSION_SECRET --config backend/wrangler.toml
# Tạo chuỗi ngẫu nhiên: openssl rand -hex 32
`

---

## Bước 6 — Áp dụng Migrations

`ash
# Local (kiểm tra trước)
wrangler d1 execute nebula-comics --local --file=database/migrations/0001_initial.sql
wrangler d1 execute nebula-comics --local --file=database/migrations/0002_anonymous_sessions.sql
wrangler d1 execute nebula-comics --local --file=database/migrations/0003_google_oauth.sql

# Production
wrangler d1 execute nebula-comics --file=database/migrations/0001_initial.sql
wrangler d1 execute nebula-comics --file=database/migrations/0002_anonymous_sessions.sql
wrangler d1 execute nebula-comics --file=database/migrations/0003_google_oauth.sql

# Seed demo (tuỳ chọn — KHÔNG chạy trên production thật)
# wrangler d1 execute nebula-comics --file=database/seeds/0001_demo.sql
`

---

## Bước 7 — Chạy Worker local (kiểm tra)

`ash
cd backend
wrangler dev --local
# Worker lắng nghe http://localhost:8787
# Thử: curl http://localhost:8787/api/v1/series
`

---

## Bước 8 — Deploy Worker lên Cloudflare

`ash
cd backend
wrangler deploy
# Output: https://nebula-comics-api.<account>.workers.dev
`

Ghi lại URL worker — cần dùng khi cấu hình Pages (nếu dùng proxy route).

---

## Bước 9 — Deploy Frontend lên Cloudflare Pages

### 9a. Dùng Cloudflare Dashboard (dễ nhất)

1. Vào [dash.cloudflare.com](https://dash.cloudflare.com) → **Pages** → **Create a project**
2. Chọn **"Upload assets"** (không cần git nếu chưa muốn CI/CD)
3. Upload các file: index.html, styles.css, extras.css, pp.js, _headers, _redirects
4. Build settings: để trống (site tĩnh thuần)
5. Deploy

### 9b. Dùng Wrangler CLI

`ash
# Từ thư mục gốc dự án
wrangler pages deploy . \
  --project-name nebula-comics \
  --commit-dirty=true \
  -- include index.html styles.css extras.css app.js _headers _redirects
`

Pages tự phát hiện _headers và _redirects trong thư mục gốc.

---

## Bước 10 — Kết nối Worker với Pages (cùng domain)

Để /api/* và /auth/* được forward từ Pages sang Worker **trên cùng domain**:

1. Vào Pages project → **Settings** → **Functions**
2. Tạo file unctions/api/[[path]].js:

`js
export async function onRequest(context) {
  const url = new URL(context.request.url);
  // Proxy sang Worker
  const workerUrl = url.pathname + url.search;
  return fetch(https://nebula-comics-api.<ACCOUNT>.workers.dev, context.request);
}
`

**Hoặc** (đơn giản hơn) dùng Cloudflare **Worker Routes** trong dashboard:
- Route: 	en-mien.pages.dev/api/* → Worker 
ebula-comics-api
- Route: 	en-mien.pages.dev/auth/* → Worker 
ebula-comics-api

---

## Bước 11 — Custom Domain (tuỳ chọn)

1. Pages → **Custom domains** → Add domain → nhập tên miền
2. Cloudflare tự cấu hình DNS nếu domain đã dùng Cloudflare nameserver
3. HTTPS tự động, không cần cấu hình thêm

---

## Bước 12 — Google OAuth

1. Vào [console.cloud.google.com](https://console.cloud.google.com) → **APIs & Services** → **Credentials**
2. **Create credentials** → **OAuth client ID** → **Web application**
3. Authorized redirect URIs: https://TEN_MIEN/auth/google/callback
4. Sao chép Client ID và Client Secret
5. Điền vào wrangler.toml (Client ID) và wrangler secret put (Client Secret)
6. Cập nhật GOOGLE_REDIRECT_URI trong wrangler.toml rồi wrangler deploy lại

---

## Bước 13 — Rate Limiting & WAF (khuyến nghị trước khi public)

Trong Cloudflare Dashboard → **Security**:

| Rule | Điều kiện | Hành động |
|---|---|---|
| API Write limit | URI Path contains /api/v1 AND Method POST/PUT | Rate limit 30 req/min/IP |
| Auth limit | URI Path contains /auth/ | Rate limit 10 req/min/IP |
| Bot Fight Mode | Bật mặc định | On |

---

## Kiểm tra sau deploy

`ash
# Catalog
curl https://TEN_MIEN/api/v1/series

# Auth flow
curl https://TEN_MIEN/auth/me

# Headers (phải có CSP, X-Frame-Options)
curl -I https://TEN_MIEN/
`

---

## Giới hạn Free Tier cần chú ý

| Dịch vụ | Free Tier | Ghi chú |
|---|---|---|
| Workers | 100k req/ngày | Đủ cho MVP |
| D1 | 5M reads + 100k writes/ngày | Đủ dùng, cẩn thận N+1 query |
| R2 | 10GB storage, 1M Class-A ops/tháng | Không có egress fee |
| Pages | Không giới hạn bandwidth | 500 build/tháng |

---

## Thứ tự .gitignore cần thêm

`
backend/wrangler.toml
.wrangler/
`

---

## Troubleshooting nhanh

| Lỗi | Nguyên nhân | Xử lý |
|---|---|---|
| database_not_configured | Thiếu binding DB | Kiểm tra wrangler.toml có đúng database_id |
| Cookie không được lưu | CORS / domain khác | Đảm bảo frontend và Worker cùng domain |
| GOOGLE_CLIENT_SECRET not found | Chưa secret put | Chạy lại wrangler secret put |
| 404 khi refresh trang | Thiếu _redirects | Kiểm tra file _redirects đã upload |
