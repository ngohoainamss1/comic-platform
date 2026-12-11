import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { DatabaseSync } from "node:sqlite";
import worker from "./worker.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const migrationsDir = path.resolve(__dirname, "../database/migrations");

function createMockD1() {
  const db = new DatabaseSync(":memory:");
  for (const file of ["0001_initial.sql", "0002_anonymous_sessions.sql", "0003_google_oauth.sql"]) {
    const sql = fs.readFileSync(path.join(migrationsDir, file), "utf8");
    db.exec(sql);
  }

  class PreparedStatement {
    constructor(sql) {
      this.sql = sql;
      this.params = [];
    }
    bind(...args) {
      this.params = args;
      return this;
    }
    async first() {
      const stmt = db.prepare(this.sql);
      const row = stmt.get(...this.params);
      return row === undefined ? null : { ...row };
    }
    async all() {
      const stmt = db.prepare(this.sql);
      const results = stmt.all(...this.params).map(r => ({ ...r }));
      return { results };
    }
    async run() {
      const stmt = db.prepare(this.sql);
      const info = stmt.run(...this.params);
      return {
        meta: {
          last_row_id: Number(info.lastInsertRowid || 0),
          changes: Number(info.changes || 0)
        }
      };
    }
  }

  return {
    raw: db,
    prepare(sql) {
      return new PreparedStatement(sql);
    },
    async batch(statements) {
      db.exec("BEGIN");
      try {
        const out = [];
        for (const s of statements) {
          out.push(await s.run());
        }
        db.exec("COMMIT");
        return out;
      } catch (err) {
        db.exec("ROLLBACK");
        throw err;
      }
    }
  };
}

function createMockR2(files = {}) {
  return {
    async get(key) {
      if (!(key in files)) return null;
      return {
        body: files[key].body,
        httpMetadata: { contentType: files[key].contentType || "image/webp" }
      };
    }
  };
}

function makeEnv(overrides = {}) {
  return {
    DB: createMockD1(),
    ADMIN_API_KEY: "super-secret-admin-key",
    ALLOWED_ORIGIN: "https://nebula-comics.pages.dev,http://localhost:8787",
    RATE_LIMIT_DISABLED: "true",
    ...overrides
  };
}

async function req(env, urlPath, options = {}) {
  const url = urlPath.startsWith("http") ? urlPath : `https://nebula-comics.pages.dev${urlPath}`;
  const request = new Request(url, options);
  return worker.fetch(request, env);
}

test("GET /api/v1/health returns DB and R2 status", async () => {
  const env = makeEnv({ ASSETS: createMockR2() });
  const res = await req(env, "/api/v1/health");
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.data.status, "ok");
  assert.equal(body.data.bindings.db, "connected");
  assert.equal(body.data.bindings.assets, "configured");
});

test("Admin authorization blocks unauthenticated & non-admin users (prevents privilege escalation)", async () => {
  const env = makeEnv();

  // Unauthenticated POST /admin/series -> 401
  const res1 = await req(env, "/api/v1/admin/series", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ title: "Hack" })
  });
  assert.equal(res1.status, 401);

  // Wrong Bearer token -> 401
  const res2 = await req(env, "/api/v1/admin/series", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      authorization: "Bearer wrong-key"
    },
    body: JSON.stringify({ title: "Hack" })
  });
  assert.equal(res2.status, 401);

  // Guest session calling admin endpoint -> 403 and remains 'reader'
  const bm = await req(env, "/api/v1/series/1/bookmark", { method: "POST" });
  const cookie = bm.headers.get("set-cookie").split(";")[0];
  const res3 = await req(env, "/api/v1/admin/series", {
    method: "POST",
    headers: { "content-type": "application/json", cookie },
    body: JSON.stringify({ title: "Hack" })
  });
  assert.equal(res3.status, 403);
});

test("Admin CRUD: Vietnamese slugify, chapters, tags, stats, and delete series", async () => {
  const env = makeEnv();
  const adminHeaders = {
    "content-type": "application/json",
    authorization: `Bearer ${env.ADMIN_API_KEY}`
  };

  // Create series with Vietnamese diacritics & đ
  const createRes = await req(env, "/api/v1/admin/series", {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({
      title: "Đường Đời Cô Đơn",
      author: "Minh An",
      status: "Tạm ngưng",
      genres: ["Đời thường", "Hành động"],
      summary: "Truyện thử nghiệm"
    })
  });
  assert.equal(createRes.status, 201);
  const created = await createRes.json();
  assert.ok(created.data.slug.startsWith("duong-doi-co-don-"));
  assert.equal(created.data.status, "hiatus");
  const seriesId = created.data.id;

  // Update series
  const updateRes = await req(env, `/api/v1/admin/series/${seriesId}`, {
    method: "PUT",
    headers: adminHeaders,
    body: JSON.stringify({ status: "Hoàn thành", genres: ["Phiêu lưu"] })
  });
  assert.equal(updateRes.status, 200);
  assert.equal((await updateRes.json()).data.status, "completed");

  // Create 2 chapters
  const ch1Res = await req(env, `/api/v1/admin/series/${seriesId}/chapters`, {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({ sequenceNo: 1, title: "Mở đầu", pageCount: 2, manifestKey: "series/1/ch-1" })
  });
  assert.equal(ch1Res.status, 201);
  const ch1Id = (await ch1Res.json()).data.id;

  const ch2Res = await req(env, `/api/v1/admin/series/${seriesId}/chapters`, {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({ sequenceNo: 2, title: "Tiếp nối", pageCount: 5 })
  });
  assert.equal(ch2Res.status, 201);
  const ch2Id = (await ch2Res.json()).data.id;

  // Check chapter navigation & R2 proxy URLs
  const envWithR2 = makeEnv({
    DB: env.DB,
    ASSETS: createMockR2({ "series/1/ch-1/001.webp": { body: "fake-webp-bytes", contentType: "image/webp" } })
  });
  const ch1Get = await req(envWithR2, `/api/v1/chapters/${ch1Id}`);
  assert.equal(ch1Get.status, 200);
  const ch1Data = (await ch1Get.json()).data;
  assert.equal(ch1Data.nextChapterId, ch2Id);
  assert.equal(ch1Data.prevChapterId, null);
  assert.equal(ch1Data.assetAccess, "proxy");
  assert.deepEqual(ch1Data.pages, [`/api/v1/chapters/${ch1Id}/pages/1`, `/api/v1/chapters/${ch1Id}/pages/2`]);

  const pageRes = await req(envWithR2, `/api/v1/chapters/${ch1Id}/pages/1`);
  assert.equal(pageRes.status, 200);
  assert.equal(pageRes.headers.get("content-type"), "image/webp");
  assert.equal(await pageRes.text(), "fake-webp-bytes");

  // Check tags endpoint
  const tagsRes = await req(env, "/api/v1/tags");
  assert.equal(tagsRes.status, 200);
  const tagsData = (await tagsRes.json()).data;
  assert.ok(tagsData.some(t => t.slug === "phieu-luu" && t.seriesCount === 1));

  // Check admin stats
  const statsRes = await req(env, "/api/v1/admin/stats", { headers: adminHeaders });
  assert.equal(statsRes.status, 200);
  const stats = (await statsRes.json()).data;
  assert.equal(stats.totalSeries, 1);
  assert.equal(stats.totalChapters, 2);

  // Delete series (previously threw ReferenceError: request is not defined)
  const delRes = await req(env, `/api/v1/admin/series/${seriesId}`, {
    method: "DELETE",
    headers: adminHeaders
  });
  assert.equal(delRes.status, 200);
  assert.equal((await delRes.json()).data.deletedId, seriesId);
});

test("Reader flow: bookmark, progress, comments (201), profile, views, reports & moderation", async () => {
  const env = makeEnv();
  const adminHeaders = {
    "content-type": "application/json",
    authorization: `Bearer ${env.ADMIN_API_KEY}`
  };

  // Seed a series + chapter
  const sRes = await req(env, "/api/v1/admin/series", {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({ title: "Thành phố dưới vệt sao", author: "Minh An", genres: ["Fantasy"] })
  });
  const sData = (await sRes.json()).data;
  const cRes = await req(env, `/api/v1/admin/series/${sData.id}/chapters`, {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({ sequenceNo: 1, title: "Chương 1", pageCount: 10 })
  });
  const chId = (await cRes.json()).data.id;

  // Track view
  const viewRes = await req(env, `/api/v1/series/${sData.id}/view`, { method: "POST" });
  assert.equal(viewRes.status, 200);

  // Bookmark creates anonymous session cookie
  const bmRes = await req(env, `/api/v1/series/${sData.id}/bookmark`, { method: "POST" });
  assert.equal(bmRes.status, 200);
  assert.equal((await bmRes.json()).data.bookmarked, true);
  const cookie = bmRes.headers.get("set-cookie").split(";")[0];

  // Save reading progress
  const progRes = await req(env, `/api/v1/series/${sData.id}/progress`, {
    method: "PUT",
    headers: { "content-type": "application/json", cookie },
    body: JSON.stringify({ chapterId: chId, pageNo: 4 })
  });
  assert.equal(progRes.status, 200);

  // Check /me/bookmarks and /me/history
  const myBm = await (await req(env, "/api/v1/me/bookmarks", { headers: { cookie } })).json();
  assert.equal(myBm.data.length, 1);
  assert.equal(myBm.data[0].id, sData.id);

  const myHist = await (await req(env, "/api/v1/me/history", { headers: { cookie } })).json();
  assert.equal(myHist.data.length, 1);
  assert.equal(myHist.data[0].pageNo, 4);

  // Update profile handle
  const profRes = await req(env, "/api/v1/me/profile", {
    method: "PATCH",
    headers: { "content-type": "application/json", cookie },
    body: JSON.stringify({ handle: "LokiReader" })
  });
  assert.equal(profRes.status, 200);

  // Create comment -> must return HTTP 201!
  const commentRes = await req(env, `/api/v1/series/${sData.id}/comments`, {
    method: "POST",
    headers: { "content-type": "application/json", cookie },
    body: JSON.stringify({ body: "Truyện rất hay!", chapterId: chId })
  });
  assert.equal(commentRes.status, 201);
  const commentId = (await commentRes.json()).data.id;

  // Report comment -> must return HTTP 201!
  const reportRes = await req(env, "/api/v1/reports", {
    method: "POST",
    headers: { "content-type": "application/json", cookie },
    body: JSON.stringify({ commentId, reason: "Spam test" })
  });
  assert.equal(reportRes.status, 201);
  const reportId = (await reportRes.json()).data.id;

  // Admin resolves report and hides comment
  const modRes = await req(env, `/api/v1/admin/reports/${reportId}`, {
    method: "PATCH",
    headers: adminHeaders,
    body: JSON.stringify({ status: "resolved", hideComment: true })
  });
  assert.equal(modRes.status, 200);
  assert.equal((await modRes.json()).data.commentHidden, true);

  // Visible comments should now be empty
  const listCommentsRes = await (await req(env, `/api/v1/series/${sData.id}/comments`)).json();
  assert.equal(listCommentsRes.data.length, 0);

  // Refresh leaderboard & query it
  const lbRefresh = await req(env, "/api/v1/admin/leaderboard/refresh", {
    method: "POST",
    headers: adminHeaders
  });
  assert.equal(lbRefresh.status, 200);
  const lb = await (await req(env, "/api/v1/leaderboard?period=week")).json();
  assert.equal(lb.data.length, 1);
  assert.equal(lb.data[0].series.id, sData.id);
  assert.equal(lb.data[0].score, 6); // 1 view + 1 bookmark * 5
});

test("Admin import validates SSRF URLs and imports JSON manifest", async () => {
  const env = makeEnv();
  const adminHeaders = {
    "content-type": "application/json",
    authorization: `Bearer ${env.ADMIN_API_KEY}`
  };

  // SSRF attempt blocked
  const ssrfRes = await req(env, "/api/v1/admin/import", {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({ url: "http://169.254.169.254/latest/meta-data/" })
  });
  assert.equal(ssrfRes.status, 400);

  // Valid structured manifest import
  const importRes = await req(env, "/api/v1/admin/import", {
    method: "POST",
    headers: adminHeaders,
    body: JSON.stringify({
      sourceId: "partner-v1",
      series: [
        {
          externalId: "ext-101",
          title: "Hành tinh cô độc",
          author: "Gia Huy",
          genres: ["Sci-Fi"],
          chapters: [{ sequenceNo: 1, title: "Khởi hành", pageCount: 8 }]
        }
      ]
    })
  });
  assert.equal(importRes.status, 200);
  const imp = (await importRes.json()).data;
  assert.equal(imp.importedSeries, 1);
  assert.equal(imp.importedChapters, 1);
});

test("CORS respects ALLOWED_ORIGIN and Rate Limiter enforces 429", async () => {
  const env = makeEnv({ RATE_LIMIT_DISABLED: "false" });
  const allowedOrigin = "https://nebula-comics.pages.dev";

  const okCors = await req(env, "/api/v1/health", {
    headers: { origin: allowedOrigin }
  });
  assert.equal(okCors.headers.get("access-control-allow-origin"), allowedOrigin);
  assert.equal(okCors.headers.get("access-control-allow-credentials"), "true");

  const blockedCors = await req(env, "/api/v1/health", {
    headers: { origin: "https://evil.example.com" }
  });
  assert.notEqual(blockedCors.headers.get("access-control-allow-origin"), "https://evil.example.com");
  assert.equal(blockedCors.headers.get("access-control-allow-credentials"), null);

  // Trigger rate limit on /auth/google (max 20 per minute)
  let hit429 = false;
  for (let i = 0; i < 25; i++) {
    const r = await req(env, "/auth/google", { headers: { "cf-connecting-ip": "1.2.3.4" } });
    if (r.status === 429) {
      hit429 = true;
      break;
    }
  }
  assert.equal(hit429, true);
});
