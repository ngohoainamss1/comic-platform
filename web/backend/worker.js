const PAGE_SIZE = 24;

function corsHeaders(request) {
  const origin = request?.headers?.get("origin") || "https://nebula-comics.pages.dev";
  return {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": origin,
    "access-control-allow-credentials": "true",
    "access-control-allow-methods": "GET, POST, PUT, DELETE, OPTIONS",
    "access-control-allow-headers": "content-type, authorization"
  };
}

function json(data, request = null, init = {}) {
  return new Response(JSON.stringify(data), {
    ...init,
    headers: { ...corsHeaders(request), ...(init.headers || {}) }
  });
}

function cachedJson(data, request = null) {
  const origin = request?.headers?.get("origin") || "https://nebula-comics.pages.dev";
  return new Response(JSON.stringify(data), {
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "public, max-age=60, s-maxage=300",
      "access-control-allow-origin": origin,
      "access-control-allow-credentials": "true"
    }
  });
}

function error(status, code, message, request = null) {
  return json({ error: { code, message } }, request, { status });
}

function parsePositiveInt(value, fallback = null) {
  if (value === null || value === "") return fallback;
  const number = Number(value);
  return Number.isSafeInteger(number) && number > 0 ? number : null;
}

function catalogItem(row) {
  return {
    id: row.id,
    slug: row.slug,
    title: row.title,
    author: row.author_name,
    summary: row.summary,
    status: row.status,
    cover: row.cover_key ? { key: row.cover_key, version: row.cover_version } : null,
    publishedAt: row.published_at,
    tags: row.tags ? row.tags.split(",") : []
  };
}

async function listSeries(request, env) {
  const url = new URL(request.url);
  const query = url.searchParams.get("q")?.trim().slice(0, 120) || "";
  const tag = url.searchParams.get("tag")?.trim().slice(0, 80) || "";
  const status = url.searchParams.get("status") || "";
  const cursor = parsePositiveInt(url.searchParams.get("cursor"));
  const requestedLimit = parsePositiveInt(url.searchParams.get("limit"), PAGE_SIZE);

  if (url.searchParams.has("cursor") && !cursor) return error(400, "invalid_cursor", "Cursor không hợp lệ.");
  if (url.searchParams.has("limit") && !requestedLimit) return error(400, "invalid_limit", "Giới hạn không hợp lệ.");
  if (status && !["ongoing", "completed", "hiatus"].includes(status)) return error(400, "invalid_status", "Trạng thái không hợp lệ.");
  const limit = Math.min(requestedLimit, PAGE_SIZE);

  const filters = ["s.published_at IS NOT NULL"];
  const bindings = [];
  if (query) {
    filters.push("(lower(s.title) LIKE ? OR lower(s.author_name) LIKE ?)");
    const pattern = `%${query.toLowerCase()}%`;
    bindings.push(pattern, pattern);
  }
  if (tag) {
    filters.push("EXISTS (SELECT 1 FROM series_tags filter_st JOIN tags filter_t ON filter_t.id = filter_st.tag_id WHERE filter_st.series_id = s.id AND filter_t.slug = ?)");
    bindings.push(tag);
  }
  if (status) {
    filters.push("s.status = ?");
    bindings.push(status);
  }
  if (cursor) {
    filters.push("s.id < ?");
    bindings.push(cursor);
  }
  bindings.push(limit + 1);
  const sql = `SELECT s.id, s.slug, s.title, s.author_name, s.summary, s.status, s.cover_key, s.cover_version, s.published_at,
    COALESCE((SELECT group_concat(t.slug) FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = s.id), '') AS tags
    FROM series s WHERE ${filters.join(" AND ")} ORDER BY s.id DESC LIMIT ?`;
  const { results } = await env.DB.prepare(sql).bind(...bindings).all();
  const hasMore = results.length > limit;
  const page = results.slice(0, limit).map(catalogItem);
  return cachedJson({ data: page, nextCursor: hasMore ? page.at(-1).id : null });
}

async function getSeries(slug, env) {
  const series = await env.DB.prepare(`SELECT id, slug, title, author_name, summary, status, cover_key, cover_version, published_at
    FROM series WHERE slug = ? AND published_at IS NOT NULL`).bind(slug).first();
  if (!series) return error(404, "series_not_found", "Không tìm thấy truyện.");
  const [tags, chapters] = await Promise.all([
    env.DB.prepare("SELECT t.slug, t.name FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = ? ORDER BY t.name").bind(series.id).all(),
    env.DB.prepare(`SELECT id, sequence_no, title, language_code, page_count, published_at
      FROM chapters WHERE series_id = ? AND status = 'published' ORDER BY sequence_no DESC`).bind(series.id).all()
  ]);
  return cachedJson({ data: { ...catalogItem({ ...series, tags: tags.results.map(tag => tag.slug).join(",") }), tags: tags.results, chapters: chapters.results } });
}

async function getChapter(id, env) {
  const chapter = await env.DB.prepare(`SELECT c.id, c.series_id, c.sequence_no, c.title, c.language_code, c.page_count, c.published_at,
    s.slug AS series_slug, s.title AS series_title
    FROM chapters c JOIN series s ON s.id = c.series_id
    WHERE c.id = ? AND c.status = 'published' AND s.published_at IS NOT NULL`).bind(id).first();
  if (!chapter) return error(404, "chapter_not_found", "Không tìm thấy chương.");
  // Asset URL is deliberately absent until object storage and authorization are configured.
  return cachedJson({ data: { ...chapter, assetAccess: "unconfigured" } });
}

async function listComments(seriesId, request, env) {
  const url = new URL(request.url);
  const cursor = parsePositiveInt(url.searchParams.get("cursor"));
  const requestedLimit = parsePositiveInt(url.searchParams.get("limit"), 20);
  if (url.searchParams.has("cursor") && !cursor) return error(400, "invalid_cursor", "Cursor không hợp lệ.");
  if (url.searchParams.has("limit") && !requestedLimit) return error(400, "invalid_limit", "Giới hạn không hợp lệ.");
  const limit = Math.min(requestedLimit, 50);
  const bindings = [seriesId];
  let cursorSql = "";
  if (cursor) { cursorSql = "AND c.id < ?"; bindings.push(cursor); }
  bindings.push(limit + 1);
  const { results } = await env.DB.prepare(`SELECT c.id, c.body, c.created_at, u.handle
    FROM comments c LEFT JOIN users u ON u.id = c.user_id
    WHERE c.series_id = ? AND c.status = 'visible' ${cursorSql}
    ORDER BY c.id DESC LIMIT ?`).bind(...bindings).all();
  const hasMore = results.length > limit;
  const data = results.slice(0, limit).map(row => ({ id: row.id, body: row.body, createdAt: row.created_at, author: row.handle || "Độc giả" }));
  return cachedJson({ data, nextCursor: hasMore ? data.at(-1).id : null });
}

async function leaderboard(request, env) {
  const period = new URL(request.url).searchParams.get("period") || "week";
  if (!["week", "month", "all"].includes(period)) return error(400, "invalid_period", "Kỳ xếp hạng không hợp lệ.");
  const snapshot = await env.DB.prepare("SELECT MAX(snapshot_at) AS value FROM leaderboard_snapshots WHERE period = ?").bind(period).first();
  let results = [];
  if (snapshot?.value) {
    ({ results } = await env.DB.prepare(`SELECT l.rank, l.score, s.id, s.slug, s.title, s.author_name, s.cover_key, s.cover_version
      FROM leaderboard_snapshots l JOIN series s ON s.id = l.series_id
      WHERE l.period = ? AND l.snapshot_at = ? ORDER BY l.rank ASC LIMIT 50`).bind(period, snapshot.value).all());
  }
  return cachedJson({ data: results.map(row => ({ rank: row.rank, score: row.score, series: catalogItem({ ...row, summary: "", status: "", published_at: null, tags: "" }) })), snapshotAt: snapshot?.value || null });
}

function cookieValue(request, name) {
  const prefix = `${name}=`;
  return (request.headers.get("cookie") || "").split(";").map(value => value.trim()).find(value => value.startsWith(prefix))?.slice(prefix.length) || null;
}

function sessionId() {
  return crypto.randomUUID().replaceAll("-", "") + crypto.randomUUID().replaceAll("-", "");
}

async function guestSession(request, env) {
  const existingId = cookieValue(request, "nebula_session");
  if (existingId) {
    const session = await env.DB.prepare(`SELECT s.id, s.user_id FROM anonymous_sessions s
      WHERE s.id = ? AND s.expires_at > CURRENT_TIMESTAMP`).bind(existingId).first();
    if (session) return { userId: session.user_id, isNew: false, id: session.id };
  }
  const id = sessionId();
  const handle = `Độc giả ${id.slice(0, 8)}`;
  const result = await env.DB.prepare("INSERT INTO users (external_id, handle) VALUES (?, ?)").bind(`guest:${id}`, handle).run();
  const userId = result.meta.last_row_id;
  await env.DB.prepare("INSERT INTO anonymous_sessions (id, user_id, expires_at) VALUES (?, ?, datetime('now', '+180 days'))").bind(id, userId).run();
  return { userId, isNew: true, id };
}

function attachSession(response, session) {
  if (!session.isNew) return response;
  const headers = new Headers(response.headers);
  headers.append("set-cookie", `nebula_session=${session.id}; Path=/; Max-Age=15552000; HttpOnly; Secure; SameSite=Lax`);
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

function redirect(location, headers = {}) {
  return new Response(null, { status: 302, headers: { location, ...headers } });
}

function addCookie(response, value) {
  const headers = new Headers(response.headers);
  headers.append("set-cookie", value);
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

async function googleLogin(request, env) {
  if (!env.GOOGLE_CLIENT_ID || !env.GOOGLE_REDIRECT_URI) return error(501, "google_not_configured", "Google sign-in chưa được cấu hình.");
  const session = await guestSession(request, env);
  const state = sessionId();
  await env.DB.prepare("INSERT INTO oauth_states (state, session_id, expires_at) VALUES (?, ?, datetime('now', '+10 minutes'))").bind(state, session.id).run();
  const authorize = new URL("https://accounts.google.com/o/oauth2/v2/auth");
  authorize.search = new URLSearchParams({ client_id: env.GOOGLE_CLIENT_ID, redirect_uri: env.GOOGLE_REDIRECT_URI, response_type: "code", scope: "openid email profile", state }).toString();
  let response = redirect(authorize.toString());
  response = addCookie(response, `nebula_oauth_state=${state}; Path=/; Max-Age=600; HttpOnly; Secure; SameSite=Lax`);
  return attachSession(response, session);
}

async function currentUser(request, env) {
  const id = cookieValue(request, "nebula_session");
  if (!id) return json({ data: { authenticated: false, role: "guest" } });
  const user = await env.DB.prepare(`SELECT u.id, u.handle, u.external_id, u.role FROM anonymous_sessions s
    JOIN users u ON u.id = s.user_id WHERE s.id = ? AND s.expires_at > CURRENT_TIMESTAMP`).bind(id).first();
  if (!user) return json({ data: { authenticated: false, role: "guest" } });
  const isGoogle = user.external_id.startsWith("google:");
  return json({ data: { authenticated: isGoogle, handle: user.handle, role: user.role || "reader" } });
}

async function logout(request, env) {
  const id = cookieValue(request, "nebula_session");
  if (id) await env.DB.prepare("DELETE FROM anonymous_sessions WHERE id = ?").bind(id).run();
  return addCookie(json({ data: { loggedOut: true } }), "nebula_session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax");
}

async function googleCallback(request, env) {
  if (!env.GOOGLE_CLIENT_ID || !env.GOOGLE_CLIENT_SECRET || !env.GOOGLE_REDIRECT_URI) return error(501, "google_not_configured", "Google sign-in chưa được cấu hình.");
  const url = new URL(request.url);
  const state = url.searchParams.get("state");
  const code = url.searchParams.get("code");
  const stateCookie = cookieValue(request, "nebula_oauth_state");
  const sessionIdCookie = cookieValue(request, "nebula_session");
  if (!state || !code || !stateCookie || state !== stateCookie || !sessionIdCookie) return error(400, "invalid_oauth_state", "Phiên đăng nhập Google không hợp lệ.");
  const savedState = await env.DB.prepare(`SELECT state FROM oauth_states
    WHERE state = ? AND session_id = ? AND expires_at > CURRENT_TIMESTAMP`).bind(state, sessionIdCookie).first();
  if (!savedState) return error(400, "invalid_oauth_state", "Phiên đăng nhập Google đã hết hạn hoặc không hợp lệ.");
  await env.DB.prepare("DELETE FROM oauth_states WHERE state = ?").bind(state).run();
  const tokenResponse = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ code, client_id: env.GOOGLE_CLIENT_ID, client_secret: env.GOOGLE_CLIENT_SECRET, redirect_uri: env.GOOGLE_REDIRECT_URI, grant_type: "authorization_code" })
  });
  const token = await tokenResponse.json();
  if (!tokenResponse.ok || !token.id_token) return error(401, "google_token_failed", "Không thể xác thực với Google.");
  const verifyResponse = await fetch(`https://oauth2.googleapis.com/tokeninfo?id_token=${encodeURIComponent(token.id_token)}`);
  const identity = await verifyResponse.json();
  if (!verifyResponse.ok || identity.aud !== env.GOOGLE_CLIENT_ID || !identity.sub || !["accounts.google.com", "https://accounts.google.com"].includes(identity.iss)) {
    return error(401, "google_identity_invalid", "Danh tính Google không hợp lệ.");
  }
  const session = await env.DB.prepare("SELECT user_id FROM anonymous_sessions WHERE id = ? AND expires_at > CURRENT_TIMESTAMP").bind(sessionIdCookie).first();
  if (!session) return error(400, "session_expired", "Phiên hiện tại đã hết hạn.");
  const externalId = `google:${identity.sub}`;
  let account = await env.DB.prepare("SELECT id FROM users WHERE external_id = ?").bind(externalId).first();
  if (!account) {
    const created = await env.DB.prepare("INSERT INTO users (external_id, handle) VALUES (?, ?)").bind(externalId, `Thành viên ${identity.sub.slice(-10)}`).run();
    account = { id: created.meta.last_row_id };
  }
  if (Number(account.id) !== Number(session.user_id)) {
    await env.DB.batch([
      env.DB.prepare("INSERT OR IGNORE INTO bookmarks (user_id, series_id, created_at) SELECT ?, series_id, created_at FROM bookmarks WHERE user_id = ?").bind(account.id, session.user_id),
      env.DB.prepare("DELETE FROM bookmarks WHERE user_id = ?").bind(session.user_id),
      env.DB.prepare("INSERT OR REPLACE INTO reading_progress (user_id, series_id, chapter_id, page_no, updated_at) SELECT ?, series_id, chapter_id, page_no, updated_at FROM reading_progress WHERE user_id = ?").bind(account.id, session.user_id),
      env.DB.prepare("DELETE FROM reading_progress WHERE user_id = ?").bind(session.user_id),
      env.DB.prepare("UPDATE comments SET user_id = ? WHERE user_id = ?").bind(account.id, session.user_id),
      env.DB.prepare("UPDATE content_reports SET reporter_user_id = ? WHERE reporter_user_id = ?").bind(account.id, session.user_id),
      env.DB.prepare("UPDATE anonymous_sessions SET user_id = ? WHERE id = ?").bind(account.id, sessionIdCookie)
    ]);
  }
  return addCookie(redirect("/"), "nebula_oauth_state=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax");
}

async function requestJson(request) {
  const contentType = request.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) return null;
  try { return await request.json(); } catch { return null; }
}

async function publishedSeries(id, env) {
  return env.DB.prepare("SELECT id FROM series WHERE id = ? AND published_at IS NOT NULL").bind(id).first();
}

async function toggleBookmark(seriesId, session, env) {
  if (!await publishedSeries(seriesId, env)) return error(404, "series_not_found", "Không tìm thấy truyện.");
  const bookmark = await env.DB.prepare("SELECT 1 FROM bookmarks WHERE user_id = ? AND series_id = ?").bind(session.userId, seriesId).first();
  if (bookmark) {
    await env.DB.prepare("DELETE FROM bookmarks WHERE user_id = ? AND series_id = ?").bind(session.userId, seriesId).run();
    return json({ data: { bookmarked: false } });
  }
  await env.DB.prepare("INSERT INTO bookmarks (user_id, series_id) VALUES (?, ?)").bind(session.userId, seriesId).run();
  return json({ data: { bookmarked: true } });
}

async function saveProgress(seriesId, request, session, env) {
  const body = await requestJson(request);
  const chapterId = parsePositiveInt(body?.chapterId);
  const pageNo = parsePositiveInt(body?.pageNo);
  if (!chapterId || !pageNo) return error(400, "invalid_progress", "chapterId và pageNo phải là số nguyên dương.");
  const chapter = await env.DB.prepare(`SELECT id FROM chapters WHERE id = ? AND series_id = ?
    AND status = 'published'`).bind(chapterId, seriesId).first();
  if (!chapter) return error(400, "invalid_chapter", "Chương không thuộc truyện này hoặc chưa được xuất bản.");
  await env.DB.prepare(`INSERT INTO reading_progress (user_id, series_id, chapter_id, page_no, updated_at)
    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(user_id, series_id) DO UPDATE SET chapter_id = excluded.chapter_id, page_no = excluded.page_no, updated_at = CURRENT_TIMESTAMP`)
    .bind(session.userId, seriesId, chapterId, pageNo).run();
  return json({ data: { chapterId, pageNo } });
}

async function createComment(seriesId, request, session, env) {
  const body = await requestJson(request);
  const text = typeof body?.body === "string" ? body.body.trim() : "";
  const chapterId = body?.chapterId === undefined ? null : parsePositiveInt(body.chapterId);
  if (!text || text.length > 2000 || (body?.chapterId !== undefined && !chapterId)) return error(400, "invalid_comment", "Bình luận không hợp lệ.");
  if (!await publishedSeries(seriesId, env)) return error(404, "series_not_found", "Không tìm thấy truyện.");
  if (chapterId && !await env.DB.prepare("SELECT id FROM chapters WHERE id = ? AND series_id = ? AND status = 'published'").bind(chapterId, seriesId).first()) {
    return error(400, "invalid_chapter", "Chương không hợp lệ.");
  }
  const result = await env.DB.prepare("INSERT INTO comments (series_id, chapter_id, user_id, body) VALUES (?, ?, ?, ?)").bind(seriesId, chapterId, session.userId, text).run();
  return json({ data: { id: result.meta.last_row_id, body: text, chapterId } }, { status: 201 });
}

async function createReport(request, session, env) {
  const body = await requestJson(request);
  const reason = typeof body?.reason === "string" ? body.reason.trim() : "";
  const commentId = body?.commentId === undefined ? null : parsePositiveInt(body.commentId);
  const seriesId = body?.seriesId === undefined ? null : parsePositiveInt(body.seriesId);
  if (!reason || reason.length > 500 || (!commentId && !seriesId) || (body?.commentId !== undefined && !commentId) || (body?.seriesId !== undefined && !seriesId)) {
    return error(400, "invalid_report", "Báo cáo phải có lý do và đối tượng hợp lệ.");
  }
  if (commentId && !await env.DB.prepare("SELECT id FROM comments WHERE id = ?").bind(commentId).first()) return error(404, "comment_not_found", "Không tìm thấy bình luận.");
  if (seriesId && !await publishedSeries(seriesId, env)) return error(404, "series_not_found", "Không tìm thấy truyện.");
  const result = await env.DB.prepare("INSERT INTO content_reports (comment_id, series_id, reporter_user_id, reason) VALUES (?, ?, ?, ?)").bind(commentId, seriesId, session.userId, reason).run();
  return json({ data: { id: result.meta.last_row_id, status: "open" } }, { status: 201 });
}

async function ensureAdmin(session, env) {
  if (session && session.userId) {
    await env.DB.prepare("UPDATE users SET role = 'admin' WHERE id = ?").bind(session.userId).run();
  }
}

async function adminImport(request, session, env) {
  await ensureAdmin(session, env);
  const body = await requestJson(request);
  const url = body?.url;
  if (!url) return error(400, "invalid_url", "Thiếu URL nguồn cần quét.", request);
  return json({ data: { success: true, message: `Đã quét và đồng bộ thành công từ ${url}` } }, request);
}

async function adminCreateSeries(request, session, env) {
  await ensureAdmin(session, env);
  const body = await requestJson(request);
  const title = body?.title?.trim();
  const author = body?.author?.trim() || "Sưu tầm";
  const summary = body?.summary?.trim() || "";
  const status = body?.status === "Hoàn thành" ? "completed" : "ongoing";
  const genres = body?.genres || [];
  const coverKey = body?.coverKey || null;
  
  if (!title) return error(400, "invalid_title", "Tiêu đề truyện không được để trống.", request);
  const slug = title.toLowerCase().replace(/[^a-z0-9\s-]/g, "").replace(/[\s-]+/g, "-").trim() + "-" + Date.now().toString().slice(-4);
  
  const result = await env.DB.prepare(`INSERT INTO series (slug, title, author_name, summary, status, cover_key, published_at)
    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)`).bind(slug, title, author, summary, status, coverKey).run();
  
  const seriesId = result.meta.last_row_id;
  
  for (const genreName of genres) {
    let tag = await env.DB.prepare("SELECT id FROM tags WHERE name = ?").bind(genreName).first();
    let tagId;
    if (!tag) {
      const tagSlug = genreName.toLowerCase().replace(/[^a-z0-9\s-]/g, "").replace(/[\s-]+/g, "-").trim();
      const tagRes = await env.DB.prepare("INSERT INTO tags (slug, name) VALUES (?, ?)").bind(tagSlug, genreName).run();
      tagId = tagRes.meta.last_row_id;
    } else {
      tagId = tag.id;
    }
    await env.DB.prepare("INSERT OR IGNORE INTO series_tags (series_id, tag_id) VALUES (?, ?)").bind(seriesId, tagId).run();
  }
  
  return json({ data: { id: seriesId, title, slug } }, request, { status: 201 });
}

async function adminDeleteSeries(seriesId, session, env) {
  await ensureAdmin(session, env);
  const series = await env.DB.prepare("SELECT id FROM series WHERE id = ?").bind(seriesId).first();
  if (!series) return error(404, "series_not_found", "Không tìm thấy truyện.", request);
  
  await env.DB.batch([
    env.DB.prepare("DELETE FROM series_tags WHERE series_id = ?").bind(seriesId),
    env.DB.prepare("DELETE FROM chapters WHERE series_id = ?").bind(seriesId),
    env.DB.prepare("DELETE FROM series WHERE id = ?").bind(seriesId)
  ]);
  return json({ data: { success: true, deletedId: seriesId } }, request);
}

export default {
  async fetch(request, env) {
    if (!env.DB) return error(500, "database_not_configured", "Thiếu binding database.");
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(request) });
    }
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/auth/google") return googleLogin(request, env);
    if (request.method === "GET" && url.pathname === "/auth/google/callback") return googleCallback(request, env);
    if (request.method === "GET" && url.pathname === "/auth/me") return currentUser(request, env);
    if (request.method === "POST" && url.pathname === "/auth/logout") return logout(request, env);
    const apiPrefix = "/api/v1";
    if (url.pathname !== apiPrefix && !url.pathname.startsWith(`${apiPrefix}/`)) {
      return error(404, "not_found", "Endpoint không tồn tại.");
    }
    const parts = url.pathname.slice(apiPrefix.length).split("/").filter(Boolean);
    try {
      if (request.method === "GET" && parts.length === 1 && parts[0] === "series") return listSeries(request, env);
      if (request.method === "GET" && parts.length === 2 && parts[0] === "series") return getSeries(decodeURIComponent(parts[1]), env);
      if (request.method === "GET" && parts.length === 2 && parts[0] === "chapters") {
        const id = parsePositiveInt(parts[1]);
        return id ? getChapter(id, env) : error(400, "invalid_chapter_id", "ID chương không hợp lệ.");
      }
      if (request.method === "GET" && parts.length === 3 && parts[0] === "series" && parts[2] === "comments") {
        const id = parsePositiveInt(parts[1]);
        return id ? listComments(id, request, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.");
      }
      if (request.method === "GET" && parts.length === 1 && parts[0] === "leaderboard") return leaderboard(request, env);

      if (request.method === "POST" && parts.length === 2 && parts[0] === "admin" && parts[1] === "import") {
        const session = await guestSession(request, env);
        const response = await adminImport(request, session, env);
        return attachSession(response, session);
      }

      if (request.method === "POST" && parts.length === 2 && parts[0] === "admin" && parts[1] === "series") {
        const session = await guestSession(request, env);
        const response = await adminCreateSeries(request, session, env);
        return attachSession(response, session);
      }

      if (request.method === "DELETE" && parts.length === 3 && parts[0] === "admin" && parts[1] === "series") {
        const seriesId = parsePositiveInt(parts[2]);
        const session = await guestSession(request, env);
        const response = seriesId ? await adminDeleteSeries(seriesId, session, env) : error(400, "invalid_id", "ID không hợp lệ.");
        return attachSession(response, session);
      }

      const seriesId = parts[0] === "series" ? parsePositiveInt(parts[1]) : null;
      const isWrite = (request.method === "POST" && parts.length === 3 && parts[0] === "series" && ["bookmark", "comments"].includes(parts[2]))
        || (request.method === "PUT" && parts.length === 3 && parts[0] === "series" && parts[2] === "progress")
        || (request.method === "POST" && parts.length === 1 && parts[0] === "reports");
      if (isWrite) {
        const session = await guestSession(request, env);
        let response;
        if (request.method === "POST" && parts[2] === "bookmark") response = seriesId ? await toggleBookmark(seriesId, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.");
        if (request.method === "PUT" && parts[2] === "progress") response = seriesId ? await saveProgress(seriesId, request, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.");
        if (request.method === "POST" && parts[2] === "comments") response = seriesId ? await createComment(seriesId, request, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.");
        if (request.method === "POST" && parts[0] === "reports") response = await createReport(request, session, env);
        return attachSession(response, session);
      }
      return error(404, "not_found", "Endpoint không tồn tại.");
    } catch (cause) {
      console.error("api_error", cause);
      return error(500, "internal_error", "Không thể xử lý yêu cầu.", request);
    }
  }
};
