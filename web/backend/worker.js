const PAGE_SIZE = 24;
const MAX_BODY_BYTES = 128 * 1024; // 128 KB payload limit for JSON endpoints
const RATE_LIMIT_WINDOW_MS = 60_000;
const RATE_LIMIT_MAX_WRITES = 60;
const RATE_LIMIT_MAX_AUTH = 20;

const rateLimitStore = new Map();

function securityHeaders() {
  return {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "strict-origin-when-cross-origin"
  };
}

function resolveCorsOrigin(request, env) {
  const reqOrigin = request?.headers?.get("origin");
  const configured = (env?.ALLOWED_ORIGIN || "").trim();

  if (!configured || configured === "*") {
    if (reqOrigin) {
      return { allowOrigin: reqOrigin, allowCredentials: false, vary: "Origin" };
    }
    return { allowOrigin: "*", allowCredentials: false, vary: null };
  }

  const allowedList = configured.split(",").map(s => s.trim()).filter(Boolean);
  if (reqOrigin && allowedList.includes(reqOrigin)) {
    return { allowOrigin: reqOrigin, allowCredentials: true, vary: "Origin" };
  }

  return { allowOrigin: allowedList[0] || "https://nebula-comics.pages.dev", allowCredentials: false, vary: "Origin" };
}

function corsHeaders(request, env = null) {
  const { allowOrigin, allowCredentials, vary } = resolveCorsOrigin(request, env);
  const headers = {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "access-control-allow-origin": allowOrigin,
    "access-control-allow-methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
    "access-control-allow-headers": "content-type, authorization",
    ...securityHeaders()
  };
  if (allowCredentials) headers["access-control-allow-credentials"] = "true";
  if (vary) headers["vary"] = vary;
  return headers;
}

function json(data, request = null, init = {}, env = null) {
  return new Response(JSON.stringify(data), {
    ...init,
    headers: { ...corsHeaders(request, env), ...(init.headers || {}) }
  });
}

function cachedJson(data, request = null, env = null, maxAge = 60, sMaxAge = 300) {
  const { allowOrigin, allowCredentials, vary } = resolveCorsOrigin(request, env);
  const headers = {
    "content-type": "application/json; charset=utf-8",
    "cache-control": `public, max-age=${maxAge}, s-maxage=${sMaxAge}`,
    "access-control-allow-origin": allowOrigin,
    ...securityHeaders()
  };
  if (allowCredentials) headers["access-control-allow-credentials"] = "true";
  if (vary) headers["vary"] = vary;
  return new Response(JSON.stringify(data), { headers });
}

function error(status, code, message, request = null, env = null, extraHeaders = {}) {
  return json({ error: { code, message } }, request, { status, headers: extraHeaders }, env);
}

function parsePositiveInt(value, fallback = null) {
  if (value === null || value === undefined || value === "") return fallback;
  const number = Number(value);
  return Number.isSafeInteger(number) && number > 0 ? number : null;
}

function parseNonNegativeNumber(value, fallback = null) {
  if (value === null || value === undefined || value === "") return fallback;
  const number = Number(value);
  return Number.isFinite(number) && number >= 0 ? number : null;
}

function escapeLike(value) {
  return value.replace(/[\\%_]/g, "\\$&");
}

function slugify(value, fallback = "item") {
  if (typeof value !== "string") return fallback;
  const normalized = value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, "")
    .trim()
    .replace(/[\s-]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return normalized || fallback;
}

function normalizeSeriesStatus(value) {
  if (!value) return "ongoing";
  const raw = String(value).trim().toLowerCase();
  if (["completed", "hoàn thành", "hoan thanh"].includes(raw)) return "completed";
  if (["hiatus", "tạm ngưng", "tam ngung"].includes(raw)) return "hiatus";
  if (["ongoing", "đang ra", "dang ra"].includes(raw)) return "ongoing";
  return null;
}

function isHttpsRequest(request) {
  try {
    const url = new URL(request.url);
    return url.protocol === "https:" || request.headers.get("x-forwarded-proto") === "https";
  } catch {
    return true;
  }
}

function buildCookie(name, value, maxAgeSeconds, request) {
  const parts = [`${name}=${value}`, "Path=/", `Max-Age=${maxAgeSeconds}`, "HttpOnly", "SameSite=Lax"];
  if (isHttpsRequest(request)) parts.push("Secure");
  return parts.join("; ");
}

function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string") return false;
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

function checkRateLimit(request, env, group = "write") {
  if (env?.RATE_LIMIT_DISABLED === "true") return null;
  const ip = request.headers.get("cf-connecting-ip") || request.headers.get("x-forwarded-for") || "local";
  const key = `${group}:${ip}`;
  const now = Date.now();
  const max = group === "auth" ? RATE_LIMIT_MAX_AUTH : RATE_LIMIT_MAX_WRITES;

  // Periodic cleanup to avoid unbounded memory growth
  if (rateLimitStore.size > 2000) {
    for (const [k, v] of rateLimitStore.entries()) {
      if (now - v.windowStart > RATE_LIMIT_WINDOW_MS) rateLimitStore.delete(k);
    }
  }

  let entry = rateLimitStore.get(key);
  if (!entry || now - entry.windowStart >= RATE_LIMIT_WINDOW_MS) {
    entry = { windowStart: now, count: 1 };
    rateLimitStore.set(key, entry);
    return null;
  }

  entry.count += 1;
  if (entry.count > max) {
    const retryAfter = Math.max(1, Math.ceil((RATE_LIMIT_WINDOW_MS - (now - entry.windowStart)) / 1000));
    return error(
      429,
      "rate_limited",
      "Bạn thao tác quá nhanh. Vui lòng thử lại sau.",
      request,
      env,
      { "retry-after": String(retryAfter) }
    );
  }
  return null;
}

function isSafePublicHttpUrl(rawUrl) {
  try {
    const parsed = new URL(rawUrl);
    if (!["http:", "https:"].includes(parsed.protocol)) return false;
    const host = parsed.hostname.toLowerCase();
    if (
      host === "localhost" ||
      host === "127.0.0.1" ||
      host === "::1" ||
      host === "0.0.0.0" ||
      host.endsWith(".local") ||
      host.endsWith(".internal") ||
      host === "169.254.169.254" ||
      /^10\./.test(host) ||
      /^192\.168\./.test(host) ||
      /^172\.(1[6-9]|2\d|3[01])\./.test(host)
    ) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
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
    tags: row.tags ? row.tags.split(",").filter(Boolean) : []
  };
}

// ============================================================================
// Health & Public Read Endpoints
// ============================================================================

async function healthCheck(request, env) {
  let dbOk = false;
  let seriesCount = 0;
  try {
    const row = await env.DB.prepare("SELECT COUNT(*) AS cnt FROM series WHERE published_at IS NOT NULL").first();
    dbOk = true;
    seriesCount = Number(row?.cnt || 0);
  } catch {
    dbOk = false;
  }
  const status = dbOk ? 200 : 503;
  return json(
    {
      data: {
        status: dbOk ? "ok" : "degraded",
        service: "nebula-comics-api",
        timestamp: new Date().toISOString(),
        bindings: {
          db: dbOk ? "connected" : "error",
          assets: env.ASSETS ? "configured" : "unconfigured"
        },
        publishedSeries: seriesCount
      }
    },
    request,
    { status },
    env
  );
}

async function listTags(request, env) {
  const { results } = await env.DB.prepare(`
    SELECT t.id, t.slug, t.name, t.description,
      COUNT(CASE WHEN s.published_at IS NOT NULL THEN 1 END) AS series_count
    FROM tags t
    LEFT JOIN series_tags st ON st.tag_id = t.id
    LEFT JOIN series s ON s.id = st.series_id
    GROUP BY t.id
    ORDER BY series_count DESC, t.name ASC
  `).all();
  return cachedJson(
    {
      data: results.map(row => ({
        id: row.id,
        slug: row.slug,
        name: row.name,
        description: row.description,
        seriesCount: Number(row.series_count || 0)
      }))
    },
    request,
    env
  );
}

async function listSeries(request, env) {
  const url = new URL(request.url);
  const query = url.searchParams.get("q")?.trim().slice(0, 120) || "";
  const tag = url.searchParams.get("tag")?.trim().slice(0, 80) || "";
  const status = url.searchParams.get("status") || "";
  const sort = url.searchParams.get("sort") || "latest";
  const cursor = parsePositiveInt(url.searchParams.get("cursor"));
  const requestedLimit = parsePositiveInt(url.searchParams.get("limit"), PAGE_SIZE);

  if (url.searchParams.has("cursor") && !cursor) return error(400, "invalid_cursor", "Cursor không hợp lệ.", request, env);
  if (url.searchParams.has("limit") && !requestedLimit) return error(400, "invalid_limit", "Giới hạn không hợp lệ.", request, env);
  if (status && !["ongoing", "completed", "hiatus"].includes(status)) return error(400, "invalid_status", "Trạng thái không hợp lệ.", request, env);
  if (!["latest", "updated", "title", "popular"].includes(sort)) return error(400, "invalid_sort", "Kiểu sắp xếp không hợp lệ.", request, env);

  const limit = Math.min(requestedLimit, PAGE_SIZE);
  const filters = ["s.published_at IS NOT NULL"];
  const bindings = [];

  if (query) {
    filters.push("(lower(s.title) LIKE ? ESCAPE '\\' OR lower(s.author_name) LIKE ? ESCAPE '\\')");
    const pattern = `%${escapeLike(query.toLowerCase())}%`;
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
  if (cursor && sort === "latest") {
    filters.push("s.id < ?");
    bindings.push(cursor);
  }

  let orderBy = "s.id DESC";
  if (sort === "updated") orderBy = "s.updated_at DESC, s.id DESC";
  if (sort === "title") orderBy = "s.title COLLATE NOCASE ASC, s.id DESC";
  if (sort === "popular") orderBy = "total_views DESC, s.id DESC";

  bindings.push(limit + 1);
  const sql = `SELECT s.id, s.slug, s.title, s.author_name, s.summary, s.status, s.cover_key, s.cover_version, s.published_at, s.updated_at,
    COALESCE((SELECT group_concat(t.slug) FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = s.id), '') AS tags,
    COALESCE((SELECT SUM(d.view_count) FROM series_daily_stats d WHERE d.series_id = s.id), 0) AS total_views
    FROM series s WHERE ${filters.join(" AND ")} ORDER BY ${orderBy} LIMIT ?`;

  const { results } = await env.DB.prepare(sql).bind(...bindings).all();
  const hasMore = results.length > limit;
  const page = results.slice(0, limit).map(row => ({
    ...catalogItem(row),
    totalViews: Number(row.total_views || 0),
    updatedAt: row.updated_at
  }));
  return cachedJson({ data: page, nextCursor: hasMore && sort === "latest" ? page.at(-1).id : null }, request, env);
}

async function getSeries(slug, request, env) {
  const series = await env.DB.prepare(`SELECT id, slug, title, author_name, summary, status, cover_key, cover_version, published_at, updated_at
    FROM series WHERE slug = ? AND published_at IS NOT NULL`).bind(slug).first();
  if (!series) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);

  const [tags, chapters, statsRow] = await Promise.all([
    env.DB.prepare("SELECT t.slug, t.name FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = ? ORDER BY t.name").bind(series.id).all(),
    env.DB.prepare(`SELECT id, sequence_no, title, language_code, page_count, published_at
      FROM chapters WHERE series_id = ? AND status = 'published' ORDER BY sequence_no DESC`).bind(series.id).all(),
    env.DB.prepare(`SELECT
      COALESCE((SELECT SUM(view_count) FROM series_daily_stats WHERE series_id = ?), 0) AS total_views,
      (SELECT COUNT(*) FROM bookmarks WHERE series_id = ?) AS bookmark_count,
      (SELECT COUNT(*) FROM comments WHERE series_id = ? AND status = 'visible') AS comment_count`).bind(series.id, series.id, series.id).first()
  ]);

  let userState = null;
  const existingSessionId = cookieValue(request, "nebula_session");
  if (existingSessionId) {
    const session = await env.DB.prepare("SELECT user_id FROM anonymous_sessions WHERE id = ? AND expires_at > CURRENT_TIMESTAMP").bind(existingSessionId).first();
    if (session) {
      const [bm, prog] = await Promise.all([
        env.DB.prepare("SELECT 1 FROM bookmarks WHERE user_id = ? AND series_id = ?").bind(session.user_id, series.id).first(),
        env.DB.prepare("SELECT chapter_id, page_no, updated_at FROM reading_progress WHERE user_id = ? AND series_id = ?").bind(session.user_id, series.id).first()
      ]);
      userState = {
        bookmarked: Boolean(bm),
        progress: prog ? { chapterId: prog.chapter_id, pageNo: prog.page_no, updatedAt: prog.updated_at } : null
      };
    }
  }

  const payload = {
    data: {
      ...catalogItem({ ...series, tags: tags.results.map(tag => tag.slug).join(",") }),
      updatedAt: series.updated_at,
      tags: tags.results,
      chapters: chapters.results,
      stats: {
        totalViews: Number(statsRow?.total_views || 0),
        bookmarks: Number(statsRow?.bookmark_count || 0),
        comments: Number(statsRow?.comment_count || 0)
      },
      ...(userState ? { userState } : {})
    }
  };

  return userState ? json(payload, request, {}, env) : cachedJson(payload, request, env);
}

async function getChapter(id, request, env) {
  const chapter = await env.DB.prepare(`SELECT c.id, c.series_id, c.sequence_no, c.title, c.language_code, c.page_count, c.published_at, c.manifest_key,
    s.slug AS series_slug, s.title AS series_title
    FROM chapters c JOIN series s ON s.id = c.series_id
    WHERE c.id = ? AND c.status = 'published' AND s.published_at IS NOT NULL`).bind(id).first();
  if (!chapter) return error(404, "chapter_not_found", "Không tìm thấy chương.", request, env);

  const [prevChap, nextChap] = await Promise.all([
    env.DB.prepare(`SELECT id FROM chapters WHERE series_id = ? AND status = 'published' AND sequence_no < ? ORDER BY sequence_no DESC LIMIT 1`)
      .bind(chapter.series_id, chapter.sequence_no).first(),
    env.DB.prepare(`SELECT id FROM chapters WHERE series_id = ? AND status = 'published' AND sequence_no > ? ORDER BY sequence_no ASC LIMIT 1`)
      .bind(chapter.series_id, chapter.sequence_no).first()
  ]);

  const hasR2 = Boolean(env.ASSETS && chapter.manifest_key);
  const pages = hasR2
    ? Array.from({ length: chapter.page_count }, (_, idx) => `/api/v1/chapters/${chapter.id}/pages/${idx + 1}`)
    : [];

  return cachedJson(
    {
      data: {
        id: chapter.id,
        series_id: chapter.series_id,
        sequence_no: chapter.sequence_no,
        title: chapter.title,
        language_code: chapter.language_code,
        page_count: chapter.page_count,
        published_at: chapter.published_at,
        series_slug: chapter.series_slug,
        series_title: chapter.series_title,
        prevChapterId: prevChap?.id || null,
        nextChapterId: nextChap?.id || null,
        assetAccess: hasR2 ? "proxy" : "unconfigured",
        pages
      }
    },
    request,
    env
  );
}

async function getChapterPageAsset(chapterId, pageNo, request, env) {
  if (!env.ASSETS) return error(501, "assets_not_configured", "Kho lưu trữ ảnh R2 chưa được cấu hình.", request, env);
  const chapter = await env.DB.prepare(`SELECT c.id, c.manifest_key, c.page_count
    FROM chapters c JOIN series s ON s.id = c.series_id
    WHERE c.id = ? AND c.status = 'published' AND s.published_at IS NOT NULL`).bind(chapterId).first();
  if (!chapter || !chapter.manifest_key) return error(404, "chapter_not_found", "Không tìm thấy trang chương.", request, env);
  if (pageNo < 1 || (chapter.page_count > 0 && pageNo > chapter.page_count)) {
    return error(404, "page_not_found", "Trang không tồn tại.", request, env);
  }

  const baseKey = chapter.manifest_key.replace(/\/+$/, "");
  const padded = String(pageNo).padStart(3, "0");
  const candidates = [`${baseKey}/${padded}.webp`, `${baseKey}/${padded}.jpg`, `${baseKey}/${pageNo}.webp`, `${baseKey}/${pageNo}.jpg`];

  for (const key of candidates) {
    const obj = await env.ASSETS.get(key);
    if (obj) {
      const headers = new Headers(securityHeaders());
      headers.set("content-type", obj.httpMetadata?.contentType || (key.endsWith(".webp") ? "image/webp" : "image/jpeg"));
      headers.set("cache-control", "public, max-age=86400, immutable");
      return new Response(obj.body, { headers });
    }
  }
  return error(404, "asset_not_found", "Không tìm thấy tệp ảnh trên R2.", request, env);
}

async function listComments(seriesId, request, env) {
  const url = new URL(request.url);
  const cursor = parsePositiveInt(url.searchParams.get("cursor"));
  const requestedLimit = parsePositiveInt(url.searchParams.get("limit"), 20);
  if (url.searchParams.has("cursor") && !cursor) return error(400, "invalid_cursor", "Cursor không hợp lệ.", request, env);
  if (url.searchParams.has("limit") && !requestedLimit) return error(400, "invalid_limit", "Giới hạn không hợp lệ.", request, env);

  const limit = Math.min(requestedLimit, 50);
  const bindings = [seriesId];
  let cursorSql = "";
  if (cursor) {
    cursorSql = "AND c.id < ?";
    bindings.push(cursor);
  }
  bindings.push(limit + 1);

  const { results } = await env.DB.prepare(`SELECT c.id, c.chapter_id, c.body, c.created_at, u.handle
    FROM comments c LEFT JOIN users u ON u.id = c.user_id
    WHERE c.series_id = ? AND c.status = 'visible' ${cursorSql}
    ORDER BY c.id DESC LIMIT ?`).bind(...bindings).all();

  const hasMore = results.length > limit;
  const data = results.slice(0, limit).map(row => ({
    id: row.id,
    chapterId: row.chapter_id,
    body: row.body,
    createdAt: row.created_at,
    author: row.handle || "Độc giả"
  }));
  return cachedJson({ data, nextCursor: hasMore ? data.at(-1).id : null }, request, env);
}

async function leaderboard(request, env) {
  const period = new URL(request.url).searchParams.get("period") || "week";
  if (!["week", "month", "all"].includes(period)) return error(400, "invalid_period", "Kỳ xếp hạng không hợp lệ.", request, env);
  const snapshot = await env.DB.prepare("SELECT MAX(snapshot_at) AS value FROM leaderboard_snapshots WHERE period = ?").bind(period).first();
  let results = [];
  if (snapshot?.value) {
    ({ results } = await env.DB.prepare(`SELECT l.rank, l.score, s.id, s.slug, s.title, s.author_name, s.summary, s.status, s.cover_key, s.cover_version, s.published_at,
      COALESCE((SELECT group_concat(t.slug) FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = s.id), '') AS tags
      FROM leaderboard_snapshots l JOIN series s ON s.id = l.series_id
      WHERE l.period = ? AND l.snapshot_at = ? AND s.published_at IS NOT NULL
      ORDER BY l.rank ASC LIMIT 50`).bind(period, snapshot.value).all());
  }
  return cachedJson(
    {
      data: results.map(row => ({ rank: row.rank, score: row.score, series: catalogItem(row) })),
      snapshotAt: snapshot?.value || null
    },
    request,
    env
  );
}

// ============================================================================
// Session & Google OAuth
// ============================================================================

function cookieValue(request, name) {
  const prefix = `${name}=`;
  return (request.headers.get("cookie") || "")
    .split(";")
    .map(value => value.trim())
    .find(value => value.startsWith(prefix))
    ?.slice(prefix.length) || null;
}

function sessionId() {
  return crypto.randomUUID().replaceAll("-", "") + crypto.randomUUID().replaceAll("-", "");
}

async function getExistingSession(request, env) {
  const existingId = cookieValue(request, "nebula_session");
  if (!existingId) return null;
  const row = await env.DB.prepare(`SELECT s.id, s.user_id, u.handle, u.external_id, u.role
    FROM anonymous_sessions s JOIN users u ON u.id = s.user_id
    WHERE s.id = ? AND s.expires_at > CURRENT_TIMESTAMP`).bind(existingId).first();
  if (!row) return null;
  return {
    id: row.id,
    userId: row.user_id,
    handle: row.handle,
    externalId: row.external_id,
    role: row.role || "reader",
    isNew: false
  };
}

async function guestSession(request, env) {
  const existing = await getExistingSession(request, env);
  if (existing) return existing;

  const id = sessionId();
  const handle = `Độc giả ${id.slice(0, 8)}`;
  const result = await env.DB.prepare("INSERT INTO users (external_id, handle) VALUES (?, ?)").bind(`guest:${id}`, handle).run();
  const userId = result.meta.last_row_id;
  await env.DB.prepare("INSERT INTO anonymous_sessions (id, user_id, expires_at) VALUES (?, ?, datetime('now', '+180 days'))").bind(id, userId).run();
  return { userId, handle, externalId: `guest:${id}`, role: "reader", isNew: true, id };
}

function attachSession(response, session, request) {
  if (!session || !session.isNew) return response;
  const headers = new Headers(response.headers);
  headers.append("set-cookie", buildCookie("nebula_session", session.id, 15552000, request));
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

function redirect(location, headers = {}) {
  return new Response(null, { status: 302, headers: { location, ...securityHeaders(), ...headers } });
}

function addCookie(response, value) {
  const headers = new Headers(response.headers);
  headers.append("set-cookie", value);
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

async function googleLogin(request, env) {
  const limited = checkRateLimit(request, env, "auth");
  if (limited) return limited;

  if (!env.GOOGLE_CLIENT_ID || !env.GOOGLE_REDIRECT_URI) {
    return error(501, "google_not_configured", "Google sign-in chưa được cấu hình.", request, env);
  }
  const session = await guestSession(request, env);
  const state = sessionId();
  await env.DB.prepare("INSERT INTO oauth_states (state, session_id, expires_at) VALUES (?, ?, datetime('now', '+10 minutes'))").bind(state, session.id).run();
  const authorize = new URL("https://accounts.google.com/o/oauth2/v2/auth");
  authorize.search = new URLSearchParams({
    client_id: env.GOOGLE_CLIENT_ID,
    redirect_uri: env.GOOGLE_REDIRECT_URI,
    response_type: "code",
    scope: "openid email profile",
    state
  }).toString();
  let response = redirect(authorize.toString());
  response = addCookie(response, buildCookie("nebula_oauth_state", state, 600, request));
  return attachSession(response, session, request);
}

async function currentUser(request, env) {
  const session = await getExistingSession(request, env);
  if (!session) return json({ data: { authenticated: false, role: "guest" } }, request, {}, env);
  const isGoogle = Boolean(session.externalId?.startsWith("google:"));
  return json({ data: { authenticated: isGoogle, handle: session.handle, role: session.role } }, request, {}, env);
}

async function logout(request, env) {
  const id = cookieValue(request, "nebula_session");
  if (id) await env.DB.prepare("DELETE FROM anonymous_sessions WHERE id = ?").bind(id).run();
  return addCookie(json({ data: { loggedOut: true } }, request, {}, env), buildCookie("nebula_session", "", 0, request));
}

async function googleCallback(request, env) {
  const limited = checkRateLimit(request, env, "auth");
  if (limited) return limited;

  if (!env.GOOGLE_CLIENT_ID || !env.GOOGLE_CLIENT_SECRET || !env.GOOGLE_REDIRECT_URI) {
    return error(501, "google_not_configured", "Google sign-in chưa được cấu hình.", request, env);
  }
  const url = new URL(request.url);
  const state = url.searchParams.get("state");
  const code = url.searchParams.get("code");
  const stateCookie = cookieValue(request, "nebula_oauth_state");
  const sessionIdCookie = cookieValue(request, "nebula_session");

  if (!state || !code || !stateCookie || state !== stateCookie || !sessionIdCookie) {
    return error(400, "invalid_oauth_state", "Phiên đăng nhập Google không hợp lệ.", request, env);
  }
  const savedState = await env.DB.prepare(`SELECT state FROM oauth_states
    WHERE state = ? AND session_id = ? AND expires_at > CURRENT_TIMESTAMP`).bind(state, sessionIdCookie).first();
  if (!savedState) return error(400, "invalid_oauth_state", "Phiên đăng nhập Google đã hết hạn hoặc không hợp lệ.", request, env);
  await env.DB.prepare("DELETE FROM oauth_states WHERE state = ?").bind(state).run();

  const tokenResponse = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      code,
      client_id: env.GOOGLE_CLIENT_ID,
      client_secret: env.GOOGLE_CLIENT_SECRET,
      redirect_uri: env.GOOGLE_REDIRECT_URI,
      grant_type: "authorization_code"
    })
  });
  const token = await tokenResponse.json();
  if (!tokenResponse.ok || !token.id_token) return error(401, "google_token_failed", "Không thể xác thực với Google.", request, env);

  const verifyResponse = await fetch(`https://oauth2.googleapis.com/tokeninfo?id_token=${encodeURIComponent(token.id_token)}`);
  const identity = await verifyResponse.json();
  if (!verifyResponse.ok || identity.aud !== env.GOOGLE_CLIENT_ID || !identity.sub || !["accounts.google.com", "https://accounts.google.com"].includes(identity.iss)) {
    return error(401, "google_identity_invalid", "Danh tính Google không hợp lệ.", request, env);
  }

  const session = await env.DB.prepare("SELECT user_id FROM anonymous_sessions WHERE id = ? AND expires_at > CURRENT_TIMESTAMP").bind(sessionIdCookie).first();
  if (!session) return error(400, "session_expired", "Phiên hiện tại đã hết hạn.", request, env);

  const externalId = `google:${identity.sub}`;
  let account = await env.DB.prepare("SELECT id FROM users WHERE external_id = ?").bind(externalId).first();
  if (!account) {
    const suffix = identity.sub.slice(-10);
    const created = await env.DB.prepare("INSERT INTO users (external_id, handle) VALUES (?, ?)").bind(externalId, `Thành viên ${suffix}`).run();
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
  return addCookie(redirect("/"), buildCookie("nebula_oauth_state", "", 0, request));
}

// ============================================================================
// Reader Write & Personal Library Endpoints
// ============================================================================

async function requestJson(request) {
  const contentType = request.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) return null;
  const contentLength = Number(request.headers.get("content-length") || 0);
  if (contentLength > MAX_BODY_BYTES) return null;
  try {
    const text = await request.text();
    if (text.length > MAX_BODY_BYTES) return null;
    return JSON.parse(text);
  } catch {
    return null;
  }
}

async function publishedSeries(id, env) {
  return env.DB.prepare("SELECT id FROM series WHERE id = ? AND published_at IS NOT NULL").bind(id).first();
}

async function toggleBookmark(seriesId, request, session, env) {
  if (!await publishedSeries(seriesId, env)) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);
  const bookmark = await env.DB.prepare("SELECT 1 FROM bookmarks WHERE user_id = ? AND series_id = ?").bind(session.userId, seriesId).first();
  if (bookmark) {
    await env.DB.prepare("DELETE FROM bookmarks WHERE user_id = ? AND series_id = ?").bind(session.userId, seriesId).run();
    return json({ data: { bookmarked: false } }, request, {}, env);
  }
  await env.DB.prepare("INSERT INTO bookmarks (user_id, series_id) VALUES (?, ?)").bind(session.userId, seriesId).run();
  return json({ data: { bookmarked: true } }, request, {}, env);
}

async function saveProgress(seriesId, request, session, env) {
  const body = await requestJson(request);
  const chapterId = parsePositiveInt(body?.chapterId);
  const pageNo = parsePositiveInt(body?.pageNo);
  if (!chapterId || !pageNo) return error(400, "invalid_progress", "chapterId và pageNo phải là số nguyên dương.", request, env);
  const chapter = await env.DB.prepare(`SELECT c.id FROM chapters c JOIN series s ON s.id = c.series_id
    WHERE c.id = ? AND c.series_id = ? AND c.status = 'published' AND s.published_at IS NOT NULL`).bind(chapterId, seriesId).first();
  if (!chapter) return error(400, "invalid_chapter", "Chương không thuộc truyện này hoặc chưa được xuất bản.", request, env);
  await env.DB.prepare(`INSERT INTO reading_progress (user_id, series_id, chapter_id, page_no, updated_at)
    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(user_id, series_id) DO UPDATE SET chapter_id = excluded.chapter_id, page_no = excluded.page_no, updated_at = CURRENT_TIMESTAMP`)
    .bind(session.userId, seriesId, chapterId, pageNo).run();
  return json({ data: { chapterId, pageNo } }, request, {}, env);
}

async function deleteProgress(seriesId, request, session, env) {
  await env.DB.prepare("DELETE FROM reading_progress WHERE user_id = ? AND series_id = ?").bind(session.userId, seriesId).run();
  return json({ data: { removed: true, seriesId } }, request, {}, env);
}

async function createComment(seriesId, request, session, env) {
  const body = await requestJson(request);
  const text = typeof body?.body === "string" ? body.body.trim() : "";
  const chapterId = body?.chapterId === undefined || body?.chapterId === null ? null : parsePositiveInt(body.chapterId);
  if (!text || text.length > 2000 || (body?.chapterId !== undefined && body?.chapterId !== null && !chapterId)) {
    return error(400, "invalid_comment", "Bình luận không hợp lệ.", request, env);
  }
  if (!await publishedSeries(seriesId, env)) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);
  if (chapterId && !await env.DB.prepare("SELECT id FROM chapters WHERE id = ? AND series_id = ? AND status = 'published'").bind(chapterId, seriesId).first()) {
    return error(400, "invalid_chapter", "Chương không hợp lệ.", request, env);
  }
  const result = await env.DB.prepare("INSERT INTO comments (series_id, chapter_id, user_id, body) VALUES (?, ?, ?, ?)").bind(seriesId, chapterId, session.userId, text).run();
  return json({ data: { id: result.meta.last_row_id, body: text, chapterId } }, request, { status: 201 }, env);
}

async function createReport(request, session, env) {
  const body = await requestJson(request);
  const reason = typeof body?.reason === "string" ? body.reason.trim() : "";
  const commentId = body?.commentId === undefined || body?.commentId === null ? null : parsePositiveInt(body.commentId);
  const seriesId = body?.seriesId === undefined || body?.seriesId === null ? null : parsePositiveInt(body.seriesId);
  if (!reason || reason.length > 500 || (!commentId && !seriesId)
    || (body?.commentId !== undefined && body?.commentId !== null && !commentId)
    || (body?.seriesId !== undefined && body?.seriesId !== null && !seriesId)) {
    return error(400, "invalid_report", "Báo cáo phải có lý do và đối tượng hợp lệ.", request, env);
  }
  if (commentId && !await env.DB.prepare("SELECT id FROM comments WHERE id = ?").bind(commentId).first()) {
    return error(404, "comment_not_found", "Không tìm thấy bình luận.", request, env);
  }
  if (seriesId && !await publishedSeries(seriesId, env)) {
    return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);
  }
  const result = await env.DB.prepare("INSERT INTO content_reports (comment_id, series_id, reporter_user_id, reason) VALUES (?, ?, ?, ?)").bind(commentId, seriesId, session.userId, reason).run();
  return json({ data: { id: result.meta.last_row_id, status: "open" } }, request, { status: 201 }, env);
}

async function trackSeriesView(seriesId, request, env) {
  if (!await publishedSeries(seriesId, env)) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);
  const today = new Date().toISOString().slice(0, 10);
  await env.DB.prepare(`INSERT INTO series_daily_stats (day, series_id, view_count, unique_readers)
    VALUES (?, ?, 1, 1)
    ON CONFLICT(day, series_id) DO UPDATE SET view_count = view_count + 1`).bind(today, seriesId).run();
  return json({ data: { tracked: true, day: today, seriesId } }, request, {}, env);
}

async function listMyBookmarks(request, env) {
  const session = await getExistingSession(request, env);
  if (!session) return json({ data: [] }, request, {}, env);

  const { results } = await env.DB.prepare(`
    SELECT s.id, s.slug, s.title, s.author_name, s.summary, s.status, s.cover_key, s.cover_version, s.published_at,
      b.created_at AS bookmarked_at,
      COALESCE((SELECT group_concat(t.slug) FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = s.id), '') AS tags
    FROM bookmarks b
    JOIN series s ON s.id = b.series_id
    WHERE b.user_id = ? AND s.published_at IS NOT NULL
    ORDER BY b.created_at DESC
  `).bind(session.userId).all();

  return json({
    data: results.map(row => ({ ...catalogItem(row), bookmarkedAt: row.bookmarked_at }))
  }, request, {}, env);
}

async function listMyHistory(request, env) {
  const session = await getExistingSession(request, env);
  if (!session) return json({ data: [] }, request, {}, env);

  const { results } = await env.DB.prepare(`
    SELECT s.id, s.slug, s.title, s.author_name, s.summary, s.status, s.cover_key, s.cover_version, s.published_at,
      rp.chapter_id, rp.page_no, rp.updated_at,
      c.sequence_no AS chapter_sequence_no, c.title AS chapter_title,
      COALESCE((SELECT group_concat(t.slug) FROM series_tags st JOIN tags t ON t.id = st.tag_id WHERE st.series_id = s.id), '') AS tags
    FROM reading_progress rp
    JOIN series s ON s.id = rp.series_id
    LEFT JOIN chapters c ON c.id = rp.chapter_id
    WHERE rp.user_id = ? AND s.published_at IS NOT NULL
    ORDER BY rp.updated_at DESC
    LIMIT 50
  `).bind(session.userId).all();

  return json({
    data: results.map(row => ({
      series: catalogItem(row),
      chapterId: row.chapter_id,
      chapterSequenceNo: row.chapter_sequence_no,
      chapterTitle: row.chapter_title,
      pageNo: row.page_no,
      updatedAt: row.updated_at
    }))
  }, request, {}, env);
}

async function updateMyProfile(request, session, env) {
  const body = await requestJson(request);
  const handle = typeof body?.handle === "string" ? body.handle.trim() : "";
  if (handle.length < 3 || handle.length > 40) {
    return error(400, "invalid_handle", "Tên hiển thị phải từ 3 đến 40 ký tự.", request, env);
  }
  const conflict = await env.DB.prepare("SELECT id FROM users WHERE handle = ? COLLATE NOCASE AND id != ?").bind(handle, session.userId).first();
  if (conflict) return error(409, "handle_taken", "Tên hiển thị đã được sử dụng.", request, env);

  await env.DB.prepare("UPDATE users SET handle = ? WHERE id = ?").bind(handle, session.userId).run();
  return json({ data: { handle } }, request, {}, env);
}

// ============================================================================
// Admin & Moderation Authorization + Endpoints
// ============================================================================

async function authorizeRole(request, env, allowedRoles = ["admin"]) {
  const authHeader = request.headers.get("authorization") || "";
  if (authHeader.startsWith("Bearer ") && env.ADMIN_API_KEY) {
    const token = authHeader.slice(7).trim();
    if (timingSafeEqual(token, env.ADMIN_API_KEY)) {
      return { ok: true, actor: { userId: null, role: "admin", via: "api_key" } };
    }
    return { ok: false, response: error(401, "invalid_token", "Token quản trị không hợp lệ.", request, env) };
  }

  const session = await getExistingSession(request, env);
  if (!session) {
    return { ok: false, response: error(401, "unauthorized", "Yêu cầu đăng nhập để thực hiện thao tác quản trị.", request, env) };
  }
  if (!allowedRoles.includes(session.role)) {
    return { ok: false, response: error(403, "forbidden", "Bạn không có quyền thực hiện thao tác này.", request, env) };
  }
  return { ok: true, actor: session };
}

async function upsertTagsForSeries(seriesId, genres, env) {
  for (const rawName of genres) {
    const genreName = typeof rawName === "string" ? rawName.trim().slice(0, 80) : "";
    if (!genreName) continue;
    let tag = await env.DB.prepare("SELECT id FROM tags WHERE name = ? COLLATE NOCASE OR slug = ? COLLATE NOCASE")
      .bind(genreName, slugify(genreName, "tag")).first();
    let tagId;
    if (!tag) {
      const baseSlug = slugify(genreName, "tag").slice(0, 72);
      let tagSlug = baseSlug;
      const slugExists = await env.DB.prepare("SELECT id FROM tags WHERE slug = ?").bind(tagSlug).first();
      if (slugExists) tagSlug = `${baseSlug}-${Date.now().toString().slice(-4)}`;
      const tagRes = await env.DB.prepare("INSERT INTO tags (slug, name) VALUES (?, ?)").bind(tagSlug, genreName).run();
      tagId = tagRes.meta.last_row_id;
    } else {
      tagId = tag.id;
    }
    await env.DB.prepare("INSERT OR IGNORE INTO series_tags (series_id, tag_id) VALUES (?, ?)").bind(seriesId, tagId).run();
  }
}

async function adminStats(request, env) {
  const today = new Date().toISOString().slice(0, 10);
  const [counts, todayViews] = await Promise.all([
    env.DB.prepare(`SELECT
      (SELECT COUNT(*) FROM series) AS total_series,
      (SELECT COUNT(*) FROM series WHERE published_at IS NOT NULL) AS published_series,
      (SELECT COUNT(*) FROM chapters) AS total_chapters,
      (SELECT COUNT(*) FROM tags) AS total_tags,
      (SELECT COUNT(*) FROM users) AS total_users,
      (SELECT COUNT(*) FROM comments WHERE status = 'visible') AS visible_comments,
      (SELECT COUNT(*) FROM content_reports WHERE status IN ('open', 'reviewing')) AS open_reports`).first(),
    env.DB.prepare("SELECT COALESCE(SUM(view_count), 0) AS views FROM series_daily_stats WHERE day = ?").bind(today).first()
  ]);

  return json({
    data: {
      totalSeries: Number(counts?.total_series || 0),
      publishedSeries: Number(counts?.published_series || 0),
      totalChapters: Number(counts?.total_chapters || 0),
      totalTags: Number(counts?.total_tags || 0),
      totalUsers: Number(counts?.total_users || 0),
      visibleComments: Number(counts?.visible_comments || 0),
      openReports: Number(counts?.open_reports || 0),
      todayViews: Number(todayViews?.views || 0)
    }
  }, request, {}, env);
}

async function adminCreateSeries(request, env) {
  const body = await requestJson(request);
  const title = typeof body?.title === "string" ? body.title.trim().slice(0, 240) : "";
  const author = typeof body?.author === "string" && body.author.trim() ? body.author.trim().slice(0, 120) : "Sưu tầm";
  const summary = typeof body?.summary === "string" ? body.summary.trim().slice(0, 4000) : "";
  const status = normalizeSeriesStatus(body?.status);
  const genres = Array.isArray(body?.genres) ? body.genres : [];
  const coverKey = typeof body?.coverKey === "string" && body.coverKey.trim() ? body.coverKey.trim() : null;

  if (!title) return error(400, "invalid_title", "Tiêu đề truyện không được để trống.", request, env);
  if (!status) return error(400, "invalid_status", "Trạng thái truyện không hợp lệ.", request, env);

  const baseSlug = slugify(title, "series").slice(0, 140);
  const slug = `${baseSlug}-${Date.now().toString().slice(-4)}`;

  const result = await env.DB.prepare(`INSERT INTO series (slug, title, author_name, summary, status, cover_key, published_at)
    VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)`).bind(slug, title, author, summary, status, coverKey).run();
  const seriesId = result.meta.last_row_id;

  await upsertTagsForSeries(seriesId, genres, env);
  return json({ data: { id: seriesId, title, slug, status } }, request, { status: 201 }, env);
}

async function adminUpdateSeries(seriesId, request, env) {
  const existing = await env.DB.prepare("SELECT id, title, author_name, summary, status, cover_key FROM series WHERE id = ?").bind(seriesId).first();
  if (!existing) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);

  const body = await requestJson(request);
  if (!body || typeof body !== "object") return error(400, "invalid_body", "Dữ liệu JSON không hợp lệ.", request, env);

  const title = typeof body.title === "string" && body.title.trim() ? body.title.trim().slice(0, 240) : existing.title;
  const author = typeof body.author === "string" ? body.author.trim().slice(0, 120) : existing.author_name;
  const summary = typeof body.summary === "string" ? body.summary.trim().slice(0, 4000) : existing.summary;
  const status = body.status !== undefined ? normalizeSeriesStatus(body.status) : existing.status;
  if (!status) return error(400, "invalid_status", "Trạng thái truyện không hợp lệ.", request, env);
  const coverKey = body.coverKey !== undefined ? (body.coverKey || null) : existing.cover_key;

  await env.DB.prepare(`UPDATE series SET title = ?, author_name = ?, summary = ?, status = ?, cover_key = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?`)
    .bind(title, author, summary, status, coverKey, seriesId).run();

  if (Array.isArray(body.genres)) {
    await env.DB.prepare("DELETE FROM series_tags WHERE series_id = ?").bind(seriesId).run();
    await upsertTagsForSeries(seriesId, body.genres, env);
  }

  return json({ data: { id: seriesId, title, author, summary, status, coverKey } }, request, {}, env);
}

async function adminDeleteSeries(seriesId, request, env) {
  const series = await env.DB.prepare("SELECT id FROM series WHERE id = ?").bind(seriesId).first();
  if (!series) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);

  await env.DB.batch([
    env.DB.prepare("DELETE FROM series_tags WHERE series_id = ?").bind(seriesId),
    env.DB.prepare("DELETE FROM chapters WHERE series_id = ?").bind(seriesId),
    env.DB.prepare("DELETE FROM series WHERE id = ?").bind(seriesId)
  ]);
  return json({ data: { success: true, deletedId: seriesId } }, request, {}, env);
}

async function adminCreateChapter(seriesId, request, env) {
  const series = await env.DB.prepare("SELECT id FROM series WHERE id = ?").bind(seriesId).first();
  if (!series) return error(404, "series_not_found", "Không tìm thấy truyện.", request, env);

  const body = await requestJson(request);
  const sequenceNo = parseNonNegativeNumber(body?.sequenceNo);
  const title = typeof body?.title === "string" ? body.title.trim().slice(0, 240) : "";
  const languageCode = typeof body?.languageCode === "string" && body.languageCode.trim().length >= 2
    ? body.languageCode.trim().slice(0, 12)
    : "vi";
  const pageCount = parseNonNegativeNumber(body?.pageCount, 0);
  const manifestKey = typeof body?.manifestKey === "string" && body.manifestKey.trim() ? body.manifestKey.trim() : null;
  const status = ["draft", "review", "published", "hidden"].includes(body?.status) ? body.status : "published";

  if (sequenceNo === null) return error(400, "invalid_sequence", "Số thứ tự chương phải >= 0.", request, env);
  if (pageCount === null) return error(400, "invalid_page_count", "Số trang không hợp lệ.", request, env);

  const existing = await env.DB.prepare("SELECT id FROM chapters WHERE series_id = ? AND sequence_no = ? AND language_code = ?")
    .bind(seriesId, sequenceNo, languageCode).first();
  if (existing) return error(409, "chapter_exists", "Chương với số thứ tự và ngôn ngữ này đã tồn tại.", request, env);

  const publishedAt = status === "published" ? new Date().toISOString() : null;
  const res = await env.DB.prepare(`INSERT INTO chapters (series_id, sequence_no, title, language_code, manifest_key, page_count, status, published_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)`).bind(seriesId, sequenceNo, title, languageCode, manifestKey, pageCount, status, publishedAt).run();
  await env.DB.prepare("UPDATE series SET updated_at = CURRENT_TIMESTAMP WHERE id = ?").bind(seriesId).run();

  return json({ data: { id: res.meta.last_row_id, seriesId, sequenceNo, title, pageCount, status } }, request, { status: 201 }, env);
}

async function adminDeleteChapter(chapterId, request, env) {
  const existing = await env.DB.prepare("SELECT id FROM chapters WHERE id = ?").bind(chapterId).first();
  if (!existing) return error(404, "chapter_not_found", "Không tìm thấy chương.", request, env);
  await env.DB.prepare("DELETE FROM chapters WHERE id = ?").bind(chapterId).run();
  return json({ data: { success: true, deletedId: chapterId } }, request, {}, env);
}

async function adminCreateTag(request, env) {
  const body = await requestJson(request);
  const name = typeof body?.name === "string" ? body.name.trim().slice(0, 80) : "";
  const description = typeof body?.description === "string" ? body.description.trim().slice(0, 400) : "";
  if (!name) return error(400, "invalid_tag", "Tên thể loại không được để trống.", request, env);

  const slug = body?.slug ? slugify(body.slug, "tag").slice(0, 80) : slugify(name, "tag").slice(0, 80);
  const existing = await env.DB.prepare("SELECT id FROM tags WHERE slug = ? COLLATE NOCASE OR name = ? COLLATE NOCASE").bind(slug, name).first();
  if (existing) return error(409, "tag_exists", "Thể loại đã tồn tại.", request, env);

  const res = await env.DB.prepare("INSERT INTO tags (slug, name, description) VALUES (?, ?, ?)").bind(slug, name, description).run();
  return json({ data: { id: res.meta.last_row_id, slug, name, description } }, request, { status: 201 }, env);
}

async function adminDeleteTag(tagId, request, env) {
  const existing = await env.DB.prepare("SELECT id FROM tags WHERE id = ?").bind(tagId).first();
  if (!existing) return error(404, "tag_not_found", "Không tìm thấy thể loại.", request, env);
  await env.DB.prepare("DELETE FROM tags WHERE id = ?").bind(tagId).run();
  return json({ data: { success: true, deletedId: tagId } }, request, {}, env);
}

async function adminListReports(request, env) {
  const status = new URL(request.url).searchParams.get("status") || "open";
  if (!["open", "reviewing", "resolved", "dismissed", "all"].includes(status)) {
    return error(400, "invalid_status", "Trạng thái báo cáo không hợp lệ.", request, env);
  }
  const where = status === "all" ? "" : "WHERE r.status = ?";
  const bindings = status === "all" ? [] : [status];
  const { results } = await env.DB.prepare(`
    SELECT r.id, r.comment_id, r.series_id, r.reason, r.status, r.created_at, r.resolved_at,
      c.body AS comment_body, c.status AS comment_status,
      s.title AS series_title, u.handle AS reporter_handle
    FROM content_reports r
    LEFT JOIN comments c ON c.id = r.comment_id
    LEFT JOIN series s ON s.id = r.series_id
    LEFT JOIN users u ON u.id = r.reporter_user_id
    ${where}
    ORDER BY r.id DESC
    LIMIT 100
  `).bind(...bindings).all();

  return json({ data: results }, request, {}, env);
}

async function adminUpdateReport(reportId, request, env) {
  const report = await env.DB.prepare("SELECT id, comment_id, status FROM content_reports WHERE id = ?").bind(reportId).first();
  if (!report) return error(404, "report_not_found", "Không tìm thấy báo cáo.", request, env);

  const body = await requestJson(request);
  const nextStatus = body?.status;
  if (!["reviewing", "resolved", "dismissed"].includes(nextStatus)) {
    return error(400, "invalid_status", "Trạng thái xử lý không hợp lệ.", request, env);
  }
  const hideComment = Boolean(body?.hideComment);

  const statements = [
    env.DB.prepare(`UPDATE content_reports SET status = ?, resolved_at = CASE WHEN ? IN ('resolved', 'dismissed') THEN CURRENT_TIMESTAMP ELSE NULL END WHERE id = ?`)
      .bind(nextStatus, nextStatus, reportId)
  ];
  if (hideComment && report.comment_id) {
    statements.push(env.DB.prepare("UPDATE comments SET status = 'hidden', updated_at = CURRENT_TIMESTAMP WHERE id = ?").bind(report.comment_id));
  }
  await env.DB.batch(statements);
  return json({ data: { id: reportId, status: nextStatus, commentHidden: Boolean(hideComment && report.comment_id) } }, request, {}, env);
}

async function adminRefreshLeaderboard(request, env) {
  const snapshotAt = new Date().toISOString();
  const periods = [
    { name: "week", days: 7 },
    { name: "month", days: 30 },
    { name: "all", days: null }
  ];

  const summary = {};
  for (const p of periods) {
    const dateFilter = p.days ? `AND d.day >= date('now', '-${p.days} days')` : "";
    const { results } = await env.DB.prepare(`
      SELECT s.id AS series_id,
        (COALESCE((SELECT SUM(d.view_count) FROM series_daily_stats d WHERE d.series_id = s.id ${dateFilter}), 0)
         + (SELECT COUNT(*) FROM bookmarks b WHERE b.series_id = s.id) * 5) AS score
      FROM series s
      WHERE s.published_at IS NOT NULL
      ORDER BY score DESC, s.id ASC
      LIMIT 50
    `).all();

    if (results.length > 0) {
      const inserts = results.map((row, index) =>
        env.DB.prepare("INSERT INTO leaderboard_snapshots (period, snapshot_at, rank, series_id, score) VALUES (?, ?, ?, ?, ?)")
          .bind(p.name, snapshotAt, index + 1, row.series_id, Math.max(0, Number(row.score || 0)))
      );
      await env.DB.batch(inserts);
    }
    summary[p.name] = results.length;
  }

  return json({ data: { snapshotAt, rankedCounts: summary } }, request, {}, env);
}

async function adminImport(request, env) {
  const body = await requestJson(request);
  if (!body) return error(400, "invalid_body", "Thiếu dữ liệu JSON import.", request, env);

  let manifest = body;
  if (body.url && !Array.isArray(body.series)) {
    if (!isSafePublicHttpUrl(body.url)) {
      return error(400, "invalid_url", "URL nguồn không hợp lệ hoặc không được phép truy cập.", request, env);
    }
    const resp = await fetch(body.url, { headers: { accept: "application/json" } });
    if (!resp.ok) return error(502, "upstream_failed", `Không thể tải manifest từ nguồn (${resp.status}).`, request, env);
    const contentType = resp.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) {
      return error(400, "invalid_manifest", "Nguồn phải trả về JSON manifest hợp lệ.", request, env);
    }
    manifest = await resp.json();
  }

  const items = Array.isArray(manifest?.series) ? manifest.series : [];
  if (items.length === 0 || items.length > 100) {
    return error(400, "invalid_manifest", "Manifest phải chứa danh sách series (1-100 mục).", request, env);
  }

  const sourceId = typeof manifest.sourceId === "string" && manifest.sourceId.trim()
    ? manifest.sourceId.trim().slice(0, 80)
    : "admin-import";

  let importedSeries = 0;
  let importedChapters = 0;

  for (const item of items) {
    const title = typeof item?.title === "string" ? item.title.trim().slice(0, 240) : "";
    if (!title) continue;
    const extId = typeof item.externalId === "string" && item.externalId.trim() ? item.externalId.trim() : slugify(title);
    const slug = item.slug ? slugify(item.slug) : `${slugify(title)}-${extId.slice(0, 12)}`;
    const author = typeof item.author === "string" ? item.author.trim().slice(0, 120) : "Sưu tầm";
    const summary = typeof item.summary === "string" ? item.summary.trim().slice(0, 4000) : "";
    const status = normalizeSeriesStatus(item.status) || "ongoing";

    await env.DB.prepare(`INSERT INTO series (source_id, external_id, slug, title, author_name, summary, status, cover_key, published_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
      ON CONFLICT(source_id, external_id) DO UPDATE SET
        title = excluded.title,
        author_name = excluded.author_name,
        summary = excluded.summary,
        status = excluded.status,
        updated_at = CURRENT_TIMESTAMP`).bind(sourceId, extId, slug, title, author, summary, status, item.coverKey || null).run();

    const row = await env.DB.prepare("SELECT id FROM series WHERE source_id = ? AND external_id = ?").bind(sourceId, extId).first();
    if (!row) continue;
    importedSeries += 1;

    if (Array.isArray(item.genres)) {
      await upsertTagsForSeries(row.id, item.genres, env);
    }
    if (Array.isArray(item.chapters)) {
      for (const ch of item.chapters) {
        const seq = parseNonNegativeNumber(ch?.sequenceNo);
        if (seq === null) continue;
        const chTitle = typeof ch.title === "string" ? ch.title.trim().slice(0, 240) : "";
        const chPages = parseNonNegativeNumber(ch.pageCount, 0) || 0;
        const chSourceId = typeof ch.sourceChapterId === "string" ? ch.sourceChapterId : `ch-${seq}`;
        await env.DB.prepare(`INSERT OR IGNORE INTO chapters (series_id, source_chapter_id, sequence_no, title, page_count, status, published_at)
          VALUES (?, ?, ?, ?, ?, 'published', CURRENT_TIMESTAMP)`).bind(row.id, chSourceId, seq, chTitle, chPages).run();
        importedChapters += 1;
      }
    }
  }

  return json({ data: { success: true, sourceId, importedSeries, importedChapters } }, request, {}, env);
}

// ============================================================================
// Main Router
// ============================================================================

export default {
  async fetch(request, env) {
    if (!env?.DB) return error(500, "database_not_configured", "Thiếu binding database.", request, env);
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(request, env) });
    }

    const url = new URL(request.url);

    // Auth routes
    if (request.method === "GET" && url.pathname === "/auth/google") return googleLogin(request, env);
    if (request.method === "GET" && url.pathname === "/auth/google/callback") return googleCallback(request, env);
    if (request.method === "GET" && url.pathname === "/auth/me") return currentUser(request, env);
    if (request.method === "POST" && url.pathname === "/auth/logout") return logout(request, env);

    const apiPrefix = "/api/v1";
    if (url.pathname !== apiPrefix && !url.pathname.startsWith(`${apiPrefix}/`)) {
      return error(404, "not_found", "Endpoint không tồn tại.", request, env);
    }

    const parts = url.pathname.slice(apiPrefix.length).split("/").filter(Boolean);

    try {
      // Public GET routes
      if (request.method === "GET" && parts.length === 1 && parts[0] === "health") return healthCheck(request, env);
      if (request.method === "GET" && parts.length === 1 && parts[0] === "tags") return listTags(request, env);
      if (request.method === "GET" && parts.length === 1 && parts[0] === "series") return listSeries(request, env);
      if (request.method === "GET" && parts.length === 2 && parts[0] === "series") {
        return getSeries(decodeURIComponent(parts[1]), request, env);
      }
      if (request.method === "GET" && parts.length === 2 && parts[0] === "chapters") {
        const id = parsePositiveInt(parts[1]);
        return id ? getChapter(id, request, env) : error(400, "invalid_chapter_id", "ID chương không hợp lệ.", request, env);
      }
      if (request.method === "GET" && parts.length === 4 && parts[0] === "chapters" && parts[2] === "pages") {
        const id = parsePositiveInt(parts[1]);
        const pageNo = parsePositiveInt(parts[3]);
        return id && pageNo
          ? getChapterPageAsset(id, pageNo, request, env)
          : error(400, "invalid_page_request", "ID chương hoặc số trang không hợp lệ.", request, env);
      }
      if (request.method === "GET" && parts.length === 3 && parts[0] === "series" && parts[2] === "comments") {
        const id = parsePositiveInt(parts[1]);
        return id ? listComments(id, request, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.", request, env);
      }
      if (request.method === "GET" && parts.length === 1 && parts[0] === "leaderboard") return leaderboard(request, env);

      // Personal library GET routes
      if (request.method === "GET" && parts.length === 2 && parts[0] === "me" && parts[1] === "bookmarks") {
        return listMyBookmarks(request, env);
      }
      if (request.method === "GET" && parts.length === 2 && parts[0] === "me" && parts[1] === "history") {
        return listMyHistory(request, env);
      }

      // Rate limit all mutating API requests
      if (["POST", "PUT", "PATCH", "DELETE"].includes(request.method)) {
        const limited = checkRateLimit(request, env, "write");
        if (limited) return limited;
      }

      // Admin & Moderation routes (strictly authorized)
      if (parts[0] === "admin") {
        const isModerationRoute = parts[1] === "reports";
        const auth = await authorizeRole(request, env, isModerationRoute ? ["admin", "moderator"] : ["admin"]);
        if (!auth.ok) return auth.response;

        if (request.method === "GET" && parts.length === 2 && parts[1] === "stats") return adminStats(request, env);
        if (request.method === "POST" && parts.length === 2 && parts[1] === "import") return adminImport(request, env);
        if (request.method === "POST" && parts.length === 2 && parts[1] === "series") return adminCreateSeries(request, env);
        if (request.method === "PUT" && parts.length === 3 && parts[1] === "series") {
          const seriesId = parsePositiveInt(parts[2]);
          return seriesId ? adminUpdateSeries(seriesId, request, env) : error(400, "invalid_id", "ID không hợp lệ.", request, env);
        }
        if (request.method === "DELETE" && parts.length === 3 && parts[1] === "series") {
          const seriesId = parsePositiveInt(parts[2]);
          return seriesId ? adminDeleteSeries(seriesId, request, env) : error(400, "invalid_id", "ID không hợp lệ.", request, env);
        }
        if (request.method === "POST" && parts.length === 4 && parts[1] === "series" && parts[3] === "chapters") {
          const seriesId = parsePositiveInt(parts[2]);
          return seriesId ? adminCreateChapter(seriesId, request, env) : error(400, "invalid_id", "ID không hợp lệ.", request, env);
        }
        if (request.method === "DELETE" && parts.length === 3 && parts[1] === "chapters") {
          const chapterId = parsePositiveInt(parts[2]);
          return chapterId ? adminDeleteChapter(chapterId, request, env) : error(400, "invalid_id", "ID không hợp lệ.", request, env);
        }
        if (request.method === "POST" && parts.length === 2 && parts[1] === "tags") return adminCreateTag(request, env);
        if (request.method === "DELETE" && parts.length === 3 && parts[1] === "tags") {
          const tagId = parsePositiveInt(parts[2]);
          return tagId ? adminDeleteTag(tagId, request, env) : error(400, "invalid_id", "ID không hợp lệ.", request, env);
        }
        if (request.method === "GET" && parts.length === 2 && parts[1] === "reports") return adminListReports(request, env);
        if (request.method === "PATCH" && parts.length === 3 && parts[1] === "reports") {
          const reportId = parsePositiveInt(parts[2]);
          return reportId ? adminUpdateReport(reportId, request, env) : error(400, "invalid_id", "ID không hợp lệ.", request, env);
        }
        if (request.method === "POST" && parts.length === 3 && parts[1] === "leaderboard" && parts[2] === "refresh") {
          return adminRefreshLeaderboard(request, env);
        }
        return error(404, "not_found", "Endpoint quản trị không tồn tại.", request, env);
      }

      // Public view tracking (no session cookie required)
      if (request.method === "POST" && parts.length === 3 && parts[0] === "series" && parts[2] === "view") {
        const seriesId = parsePositiveInt(parts[1]);
        return seriesId ? trackSeriesView(seriesId, request, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.", request, env);
      }

      // Reader write routes (automatically create/reuse anonymous session cookie)
      const seriesId = parts[0] === "series" ? parsePositiveInt(parts[1]) : null;
      const isReaderWrite =
        (request.method === "POST" && parts.length === 3 && parts[0] === "series" && ["bookmark", "comments"].includes(parts[2])) ||
        (request.method === "PUT" && parts.length === 3 && parts[0] === "series" && parts[2] === "progress") ||
        (request.method === "DELETE" && parts.length === 3 && parts[0] === "series" && parts[2] === "progress") ||
        (request.method === "POST" && parts.length === 1 && parts[0] === "reports") ||
        (request.method === "PATCH" && parts.length === 2 && parts[0] === "me" && parts[1] === "profile");

      if (isReaderWrite) {
        const session = await guestSession(request, env);
        let response;
        if (request.method === "POST" && parts[2] === "bookmark") {
          response = seriesId ? await toggleBookmark(seriesId, request, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.", request, env);
        } else if (request.method === "PUT" && parts[2] === "progress") {
          response = seriesId ? await saveProgress(seriesId, request, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.", request, env);
        } else if (request.method === "DELETE" && parts[2] === "progress") {
          response = seriesId ? await deleteProgress(seriesId, request, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.", request, env);
        } else if (request.method === "POST" && parts[2] === "comments") {
          response = seriesId ? await createComment(seriesId, request, session, env) : error(400, "invalid_series_id", "ID truyện không hợp lệ.", request, env);
        } else if (request.method === "POST" && parts[0] === "reports") {
          response = await createReport(request, session, env);
        } else if (request.method === "PATCH" && parts[0] === "me" && parts[1] === "profile") {
          response = await updateMyProfile(request, session, env);
        }
        return attachSession(response, session, request);
      }

      return error(404, "not_found", "Endpoint không tồn tại.", request, env);
    } catch (cause) {
      console.error("api_error", cause);
      return error(500, "internal_error", "Không thể xử lý yêu cầu.", request, env);
    }
  }
};
