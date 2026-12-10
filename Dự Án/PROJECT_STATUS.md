# Handoff du an

Ngay cap nhat: 2026-11-03

## Hien trang
- MVP tinh: `index.html`, `styles.css`, `extras.css`, `app.js`.
- Co UI mobile, catalog/search/filter, reader mock, bookmark/lich su local, BXH, cong tuoi va muc dang nhap/dang xuat Google tuy chon. UI hien van dung mock/localStorage cho catalog va reader den khi duoc noi voi API production.
- Da chon Cloudflare Workers + D1 + R2. Worker co API doc/ghi cho moi doc gia qua session an danh cookie (bookmark, tien do, binh luan, report), va Google OAuth tuy chon de gop du lieu guest, dong bo da thiet bi. Migration `0002` tao session, `0003` tao OAuth state. R2 binding mau da duoc khai bao, nhung chua tao tai nguyen that, chua co deploy hoac reader asset.
- **Deploy Cloudflare da san sang:** `_headers`, `_redirects`, `functions/api/[[path]].js`, `functions/auth/[[path]].js`, `.gitignore` da co. Xem `docs/DEPLOY.md` de biet cac buoc cu the.

## Viec tiep theo (theo thu tu)
1. **Cai Wrangler, tao D1 va R2** — xem `docs/DEPLOY.md` Buoc 1-3. Kiem tra dieu khoan noi dung va quota truoc khi deploy.
2. **Dien `backend/wrangler.toml`** tu mau `wrangler.example.toml`; dat secret qua `wrangler secret put`.
3. **Ap dung migration** — chay 3 file `database/migrations/` len D1 production.
4. **Deploy Worker** (`wrangler deploy`) roi **deploy Pages** (`wrangler pages deploy .`).
5. **Cau hinh Service Binding** trong Pages dashboard: `API` -> Worker `nebula-comics-api` de /api/* va /auth/* hoat dong cung domain.
6. **Google OAuth** — tao Web client, khai bao redirect URI, dien vao wrangler.toml va secret.
7. **Rate limit/WAF** cho route ghi va /auth/* truoc khi mo public.
8. **R2 private + reader asset** — chi them importer khi co nguon API/feed/export duoc cap phep.

Chi tiet nhiem vu nam trong `docs/` va `docs/tasks/`. Huong dan deploy day du trong `docs/DEPLOY.md`.