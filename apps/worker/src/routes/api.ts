import { Hono } from 'hono';
type InValue = string | number | boolean | null | Uint8Array;
import type { Env } from '../types';
import { getDb } from '../db/client';
import { ensureSchemaMigrated } from '../db/migrate';
import {
  fallbackGetChapterPages,
  fallbackGetComicBySlug,
  fallbackGetComics,
  fallbackGetGenres,
  fallbackGetLeaderboard,
  fallbackGetSettings,
  isEdgeCatalogEnabled,
} from '../db/backupFallback';
import { signImageUrl } from '../utils/crypto';

function escapeLike(value: string): string {
  return value.replace(/[\\%_]/g, '\\$&');
}

async function resolveCoverUrl(db: any, env: Env, comicId: number, cf: string, cg: string, ttl: number): Promise<string> {
  if (cf) {
    return await signImageUrl(cf, env.HMAC_SECRET_KEY, ttl, cg);
  }
  try {
    const chRes = await db.execute({
      sql: `SELECT pages_json FROM chapters WHERE comic_id = ? AND COALESCE(pages_json, '[]') != '[]' ORDER BY chapter_number ASC LIMIT 1`,
      args: [comicId],
    });
    if (chRes.rows.length > 0 && chRes.rows[0].pages_json) {
      const parsed = JSON.parse(String(chRes.rows[0].pages_json));
      if (Array.isArray(parsed) && parsed.length > 0 && Array.isArray(parsed[0]) && parsed[0][0]) {
        return await signImageUrl(String(parsed[0][0]), env.HMAC_SECRET_KEY, ttl, String(parsed[0][1] || ''));
      }
    }
    const pageRes = await db.execute({
      sql: `SELECT p.tg_file_id, p.gh_fallback_path FROM chapter_pages p 
            JOIN chapters ch ON p.chapter_id = ch.id 
            WHERE ch.comic_id = ? 
            ORDER BY ch.chapter_number ASC, p.page_index ASC 
            LIMIT 1`,
      args: [comicId]
    });
    if (pageRes.rows.length > 0) {
      const pf = String(pageRes.rows[0].tg_file_id || '');
      const pg = String(pageRes.rows[0].gh_fallback_path || '');
      if (pf) {
        return await signImageUrl(pf, env.HMAC_SECRET_KEY, ttl, pg);
      }
    }
  } catch {}
  return '';
}

export const apiRoutes = new Hono<{ Bindings: Env }>();

apiRoutes.get('/settings/public', async (c) => {
  if (isEdgeCatalogEnabled(c.env)) {
    const edge = await fallbackGetSettings(c.env).catch(() => null);
    if (edge?.settings) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({ success: true, data: edge.settings });
    }
  }
  try {
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);
    const res = await db.execute(
      "SELECT key, value FROM site_settings WHERE key IN ('site_name', 'announcement_enabled', 'announcement_text', 'maintenance_mode', 'aff_smart_redirect_enabled', 'aff_cooldown_hours', 'aff_daily_cap', 'aff_trigger_chance')"
    );
    const settings: Record<string, string> = {
      site_name: 'VinaReader',
      announcement_enabled: '0',
      announcement_text: '',
      maintenance_mode: '0',
      aff_smart_redirect_enabled: '1',
      aff_cooldown_hours: '6',
      aff_daily_cap: '2',
      aff_trigger_chance: '40',
      aff_default_target_url: 'https://s.shopee.vn/9V3HvEQHP3',
    };
    for (const row of res.rows) {
      settings[String(row.key)] = String(row.value ?? '');
    }
    c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
    return c.json({ success: true, data: settings });
  } catch {
    const fb = await fallbackGetSettings(c.env).catch(() => null);
    if (fb?.settings) {
      c.header('X-Data-Source', 'backup-fallback');
      c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
      return c.json({ success: true, data: fb.settings });
    }
    return c.json({
      success: true,
      data: { site_name: 'VinaReader', announcement_enabled: '0', announcement_text: '', maintenance_mode: '0' },
    });
  }
});

apiRoutes.get('/genres', async (c) => {
  if (isEdgeCatalogEnabled(c.env)) {
    const edge = await fallbackGetGenres(c.env).catch(() => null);
    if (edge) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=300, stale-while-revalidate=86400');
      return c.json({ success: true, data: edge });
    }
  }
  try {
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);
    const result = await db.execute(`
      SELECT g.id, g.slug, g.name, g.description,
             COALESCE(cnt.c, 0) AS comic_count
      FROM genres g
      LEFT JOIN (SELECT genre_id, COUNT(*) AS c FROM comic_genres GROUP BY genre_id) cnt ON cnt.genre_id = g.id
      ORDER BY g.name ASC
    `);
    c.header('Cache-Control', 'public, max-age=300, stale-while-revalidate=86400');
    return c.json({ success: true, data: result.rows });
  } catch {
    const fb = await fallbackGetGenres(c.env).catch(() => null);
    if (fb) {
      c.header('X-Data-Source', 'backup-fallback');
      c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
      return c.json({ success: true, data: fb });
    }
    return c.json({ success: false, message: 'Không thể tải danh sách thể loại.' }, 500);
  }
});

apiRoutes.get('/comics', async (c) => {
  const page = Math.max(1, parseInt(c.req.query('page') || '1', 10) || 1);
  const limit = Math.min(50, Math.max(1, parseInt(c.req.query('limit') || '20', 10) || 20));
  const offset = (page - 1) * limit;

  const q = (c.req.query('q') || '').trim();
  const sort = c.req.query('sort') || 'latest';
  const status = c.req.query('status') || 'all';
  const authorSlug = (c.req.query('author') || '').trim();
  const translatorSlug = (c.req.query('translator') || '').trim();
  const character = (c.req.query('character') || '').trim();
  const doujinshi = (c.req.query('doujinshi') || '').trim();
  const featured = c.req.query('featured') || '';
  const incRaw = (c.req.query('inc') || '').trim();
  const excRaw = (c.req.query('exc') || '').trim();

  const incSlugs = incRaw ? incRaw.split(',').map((s) => s.trim()).filter(Boolean) : [];
  const excSlugs = excRaw ? excRaw.split(',').map((s) => s.trim()).filter(Boolean) : [];

  if (isEdgeCatalogEnabled(c.env)) {
    const edge = await fallbackGetComics(c.env, {
      page,
      limit,
      q,
      sort,
      status,
      authorSlug,
      translatorSlug,
      character,
      doujinshi,
      featured,
      incSlugs,
      excSlugs,
    }).catch(() => null);
    if (edge) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=300, stale-while-revalidate=86400');
      return c.json({
        success: true,
        data: edge.items,
        pagination: edge.pagination,
      });
    }
  }

  try {
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);

    const conditions: string[] = ['COALESCE(c.is_hidden, 0) = 0'];
    const args: InValue[] = [];

    if (q) {
      conditions.push("(c.title LIKE ? ESCAPE '\\' OR c.alt_titles LIKE ? ESCAPE '\\')");
      const keyword = `%${escapeLike(q)}%`;
      args.push(keyword, keyword);
    }
    if (status === 'ongoing' || status === 'completed') {
      conditions.push('c.status = ?');
      args.push(status);
    }
    if (featured === '1') {
      conditions.push('COALESCE(c.is_featured, 0) = 1');
    }
    if (authorSlug) {
      conditions.push('EXISTS (SELECT 1 FROM authors a WHERE a.id = c.author_id AND a.slug = ?)');
      args.push(authorSlug);
    }
    if (translatorSlug) {
      conditions.push('EXISTS (SELECT 1 FROM translators t WHERE t.id = c.translator_id AND t.slug = ?)');
      args.push(translatorSlug);
    }
    if (character) {
      conditions.push("(',' || REPLACE(LOWER(COALESCE(c.characters, '')), ', ', ',') || ',') LIKE ? ESCAPE '\\'");
      args.push(`%,${escapeLike(character.toLowerCase())},%`);
    }
    if (doujinshi) {
      conditions.push("(',' || REPLACE(LOWER(COALESCE(c.doujinshi, '')), ', ', ',') || ',') LIKE ? ESCAPE '\\'");
      args.push(`%,${escapeLike(doujinshi.toLowerCase())},%`);
    }
    for (const slug of incSlugs) {
      conditions.push(
        'EXISTS (SELECT 1 FROM comic_genres cg JOIN genres g ON cg.genre_id = g.id WHERE cg.comic_id = c.id AND g.slug = ?)'
      );
      args.push(slug);
    }
    for (const slug of excSlugs) {
      conditions.push(
        'NOT EXISTS (SELECT 1 FROM comic_genres cg JOIN genres g ON cg.genre_id = g.id WHERE cg.comic_id = c.id AND g.slug = ?)'
      );
      args.push(slug);
    }

    const whereClause = conditions.join(' AND ');
    let orderBy = 'c.updated_at DESC';
    switch (sort) {
      case 'top-day': orderBy = 'c.views_day DESC, c.updated_at DESC'; break;
      case 'top-week': orderBy = 'c.views_week DESC, c.updated_at DESC'; break;
      case 'top-month': orderBy = 'c.views_month DESC, c.updated_at DESC'; break;
      case 'all-time': orderBy = 'c.views_total DESC, c.updated_at DESC'; break;
      case 'rating': orderBy = 'c.rating_avg DESC, c.views_total DESC'; break;
      default: orderBy = 'c.updated_at DESC';
    }

    const countRes = await db.execute({ sql: `SELECT COUNT(*) AS total FROM comics c WHERE ${whereClause}`, args });
    const total = Number(countRes.rows[0]?.total || 0);

    const listRes = await db.execute({
      sql: `
        SELECT c.id, c.slug, c.title, c.description, c.cover_file_id, c.cover_gh_path,
               c.status, COALESCE(c.is_featured, 0) AS is_featured,
               c.views_day, c.views_week, c.views_month, c.views_total,
               c.rating_avg, c.updated_at, c.doujinshi, c.characters,
               (SELECT MAX(ch.chapter_number) FROM chapters ch WHERE ch.comic_id = c.id) AS latest_chapter,
               (SELECT ch.id FROM chapters ch WHERE ch.comic_id = c.id ORDER BY ch.chapter_number DESC LIMIT 1) AS latest_chapter_id
        FROM comics c
        WHERE ${whereClause}
        ORDER BY ${orderBy}
        LIMIT ? OFFSET ?
      `,
      args: [...args, limit, offset],
    });

    const ttl = Number(c.env.IMAGE_TOKEN_TTL_SECONDS || 900);
    const comicIds = listRes.rows.map((r) => Number(r.id)).filter(Number.isFinite);
    const latestChaptersMap = new Map<number, Array<{ id: number; chapter_number: number; title: string; created_at: string }>>();

    if (comicIds.length > 0) {
      const placeholders = comicIds.map(() => '?').join(',');
      const batchChRes = await db.execute({
        sql: `
          SELECT id, comic_id, chapter_number, title, created_at
          FROM (
            SELECT id, comic_id, chapter_number, title, created_at,
                   ROW_NUMBER() OVER (PARTITION BY comic_id ORDER BY chapter_number DESC) AS rn
            FROM chapters
            WHERE comic_id IN (${placeholders})
          )
          WHERE rn <= 2
          ORDER BY comic_id ASC, chapter_number DESC
        `,
        args: comicIds,
      });
      for (const r of batchChRes.rows) {
        const cid = Number(r.comic_id);
        if (!latestChaptersMap.has(cid)) latestChaptersMap.set(cid, []);
        latestChaptersMap.get(cid)!.push({
          id: Number(r.id),
          chapter_number: Number(r.chapter_number),
          title: String(r.title || ''),
          created_at: String(r.created_at || ''),
        });
      }
    }

    const items = await Promise.all(
      listRes.rows.map(async (row) => {
        const cf = String(row.cover_file_id || '');
        const cg = String(row.cover_gh_path || '');
        const comicId = Number(row.id);
        const latestChapters = latestChaptersMap.get(comicId) || [];

        return {
          id: comicId,
          slug: String(row.slug),
          title: String(row.title),
          description: String(row.description || ''),
          cover_url: await resolveCoverUrl(db, c.env, comicId, cf, cg, ttl),
          status: String(row.status),
          is_featured: Number(row.is_featured || 0),
          views_day: Number(row.views_day || 0),
          views_week: Number(row.views_week || 0),
          views_month: Number(row.views_month || 0),
          views_total: Number(row.views_total || 0),
          rating_avg: Number(row.rating_avg || 5.0),
          latest_chapter: latestChapters.length > 0 ? latestChapters[0].chapter_number : null,
          latest_chapter_id: latestChapters.length > 0 ? latestChapters[0].id : null,
          latest_chapters: latestChapters,
          doujinshi: String(row.doujinshi || ''),
          characters: String(row.characters || ''),
          updated_at: String(row.updated_at),
        };
      })
    );

    c.header('Cache-Control', 'public, max-age=300, stale-while-revalidate=86400');
    return c.json({
      success: true,
      data: items,
      pagination: { page, limit, total, totalPages: Math.ceil(total / limit) },
    });
  } catch {
    const fb = await fallbackGetComics(c.env, {
      page,
      limit,
      q,
      sort,
      status,
      authorSlug,
      translatorSlug,
      character,
      doujinshi,
      featured,
      incSlugs,
      excSlugs,
    }).catch(() => null);
    if (fb) {
      c.header('X-Data-Source', 'backup-fallback');
      c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
      return c.json({
        success: true,
        data: fb.items,
        pagination: fb.pagination,
      });
    }
    return c.json({ success: false, message: 'Không thể tải danh sách truyện.' }, 500);
  }
});

apiRoutes.get('/comics/:slug', async (c) => {
  const slug = c.req.param('slug');
  if (isEdgeCatalogEnabled(c.env)) {
    const edge = await fallbackGetComicBySlug(c.env, slug).catch(() => null);
    if (edge) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=300, stale-while-revalidate=86400');
      return c.json({ success: true, data: edge });
    }
  }
  try {
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);

    const comicRes = await db.execute({
      sql: 'SELECT * FROM comics WHERE slug = ? AND COALESCE(is_hidden, 0) = 0 LIMIT 1',
      args: [slug],
    });
    if (comicRes.rows.length === 0) {
      const fb = await fallbackGetComicBySlug(c.env, slug).catch(() => null);
      if (fb) {
        c.header('X-Data-Source', 'backup-fallback');
        c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
        return c.json({ success: true, data: fb });
      }
      return c.json({ success: false, message: 'Không tìm thấy bộ truyện này.' }, 404);
    }

    const comic = comicRes.rows[0];
    const comicId = Number(comic.id);

    const [genresRes, chaptersRes] = await Promise.all([
      db.execute({
        sql: `SELECT g.id, g.slug, g.name FROM genres g JOIN comic_genres cg ON g.id = cg.genre_id WHERE cg.comic_id = ? ORDER BY g.name ASC`,
        args: [comicId],
      }),
      db.execute({
        sql: `SELECT id, chapter_number, title, views, created_at FROM chapters WHERE comic_id = ? ORDER BY chapter_number ASC`,
        args: [comicId],
      }),
    ]);

    const ttl = Number(c.env.IMAGE_TOKEN_TTL_SECONDS || 900);
    const cf = String(comic.cover_file_id || '');
    const cg = String(comic.cover_gh_path || '');
    const coverUrl = await resolveCoverUrl(db, c.env, comicId, cf, cg, ttl);

    let authorObj: { id: number; slug: string; name: string } | null = null;
    let sameAuthorComics: Record<string, unknown>[] = [];
    let authorComicCount = 0;
    const authorId = comic.author_id !== null && comic.author_id !== undefined ? Number(comic.author_id) : null;
    if (authorId && Number.isFinite(authorId)) {
      try {
        const [aRes, relRes, cntRes] = await Promise.all([
          db.execute({ sql: 'SELECT id, slug, name FROM authors WHERE id = ? LIMIT 1', args: [authorId] }),
          db.execute({
            sql: `SELECT c.id, c.slug, c.title, c.cover_file_id, c.cover_gh_path, c.status,
                         c.views_day, c.views_week, c.views_month, c.views_total, c.rating_avg, c.updated_at,
                         (SELECT MAX(ch.chapter_number) FROM chapters ch WHERE ch.comic_id = c.id) AS latest_chapter,
               (SELECT ch.id FROM chapters ch WHERE ch.comic_id = c.id ORDER BY ch.chapter_number DESC LIMIT 1) AS latest_chapter_id
                  FROM comics c WHERE c.author_id = ? AND c.id != ? AND COALESCE(c.is_hidden, 0) = 0
                  ORDER BY c.updated_at DESC LIMIT 8`,
            args: [authorId, comicId],
          }),
          db.execute({
            sql: 'SELECT COUNT(*) AS cnt FROM comics WHERE author_id = ? AND COALESCE(is_hidden, 0) = 0',
            args: [authorId],
          }),
        ]);
        authorComicCount = Number(cntRes.rows[0]?.cnt || 0);
        if (aRes.rows.length > 0) {
          authorObj = { id: Number(aRes.rows[0].id), slug: String(aRes.rows[0].slug), name: String(aRes.rows[0].name) };
        }
        sameAuthorComics = await Promise.all(
          relRes.rows.map(async (row) => {
            const rf = String(row.cover_file_id || '');
            const rg = String(row.cover_gh_path || '');
            return {
              id: Number(row.id),
              slug: String(row.slug),
              title: String(row.title),
              cover_url: await resolveCoverUrl(db, c.env, Number(row.id), rf, rg, ttl),
              status: String(row.status),
              views_day: Number(row.views_day || 0),
              views_week: Number(row.views_week || 0),
              views_month: Number(row.views_month || 0),
              views_total: Number(row.views_total || 0),
              rating_avg: Number(row.rating_avg || 5.0),
              latest_chapter: row.latest_chapter !== null ? Number(row.latest_chapter) : null,
      latest_chapter_id: row.latest_chapter_id !== null && row.latest_chapter_id !== undefined ? Number(row.latest_chapter_id) : null,
              updated_at: String(row.updated_at),
            };
          })
        );
      } catch {
        authorObj = null;
        sameAuthorComics = [];
      }
    }

    let translatorObj: { id: number; slug: string; name: string } | null = null;
    let sameTranslatorComics: Record<string, unknown>[] = [];
    let translatorComicCount = 0;
    const translatorId = comic.translator_id !== null && comic.translator_id !== undefined ? Number(comic.translator_id) : null;
    if (translatorId && Number.isFinite(translatorId)) {
      try {
        const [tRes, trelRes, tcntRes] = await Promise.all([
          db.execute({ sql: 'SELECT id, slug, name FROM translators WHERE id = ? LIMIT 1', args: [translatorId] }),
          db.execute({
            sql: `SELECT c.id, c.slug, c.title, c.cover_file_id, c.cover_gh_path, c.status,
                         c.views_day, c.views_week, c.views_month, c.views_total, c.rating_avg, c.updated_at,
                         (SELECT MAX(ch.chapter_number) FROM chapters ch WHERE ch.comic_id = c.id) AS latest_chapter,
               (SELECT ch.id FROM chapters ch WHERE ch.comic_id = c.id ORDER BY ch.chapter_number DESC LIMIT 1) AS latest_chapter_id
                  FROM comics c WHERE c.translator_id = ? AND c.id != ? AND COALESCE(c.is_hidden, 0) = 0
                  ORDER BY c.updated_at DESC LIMIT 8`,
            args: [translatorId, comicId],
          }),
          db.execute({
            sql: 'SELECT COUNT(*) AS cnt FROM comics WHERE translator_id = ? AND COALESCE(is_hidden, 0) = 0',
            args: [translatorId],
          }),
        ]);
        translatorComicCount = Number(tcntRes.rows[0]?.cnt || 0);
        if (tRes.rows.length > 0) {
          translatorObj = { id: Number(tRes.rows[0].id), slug: String(tRes.rows[0].slug), name: String(tRes.rows[0].name) };
        }
        sameTranslatorComics = await Promise.all(
          trelRes.rows.map(async (row) => {
            const rf = String(row.cover_file_id || '');
            const rg = String(row.cover_gh_path || '');
            return {
              id: Number(row.id),
              slug: String(row.slug),
              title: String(row.title),
              cover_url: await resolveCoverUrl(db, c.env, Number(row.id), rf, rg, ttl),
              status: String(row.status),
              views_day: Number(row.views_day || 0),
              views_week: Number(row.views_week || 0),
              views_month: Number(row.views_month || 0),
              views_total: Number(row.views_total || 0),
              rating_avg: Number(row.rating_avg || 5.0),
              latest_chapter: row.latest_chapter !== null ? Number(row.latest_chapter) : null,
              latest_chapter_id: row.latest_chapter_id !== null && row.latest_chapter_id !== undefined ? Number(row.latest_chapter_id) : null,
              updated_at: String(row.updated_at),
            };
          })
        );
      } catch {
        translatorObj = null;
        sameTranslatorComics = [];
      }
    }

    c.header('Cache-Control', 'public, max-age=300, stale-while-revalidate=86400');
    return c.json({
      success: true,
      data: {
        id: comicId,
        slug: String(comic.slug),
        title: String(comic.title),
        alt_titles: String(comic.alt_titles || ''),
        description: String(comic.description || ''),
        cover_url: coverUrl,
        status: String(comic.status),
        translator: String(comic.translator || ''),
        doujinshi: String(comic.doujinshi || ''),
        characters: String(comic.characters || ''),
        likes_count: Number(comic.likes_count || 0),
        views_total: Number(comic.views_total || 0),
        rating_avg: Number(comic.rating_avg || 5.0),
        rating_count: Number(comic.rating_count || 1),
        updated_at: String(comic.updated_at),
        author: authorObj,
        author_comic_count: authorComicCount,
        same_author_comics: sameAuthorComics,
        translator_obj: translatorObj,
        translator_comic_count: translatorComicCount,
        same_translator_comics: sameTranslatorComics,
        genres: genresRes.rows,
        chapters: chaptersRes.rows,
      },
    });
  } catch {
    const slug = c.req.param('slug');
    const fb = await fallbackGetComicBySlug(c.env, slug).catch(() => null);
    if (fb) {
      c.header('X-Data-Source', 'backup-fallback');
      c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
      return c.json({ success: true, data: fb });
    }
    return c.json({ success: false, message: 'Không thể tải thông tin chi tiết truyện.' }, 500);
  }
});

apiRoutes.get('/chapters/:id/pages', async (c) => {
  const chapterId = Number(c.req.param('id'));
  if (!Number.isFinite(chapterId) || chapterId <= 0) {
    return c.json({ success: false, message: 'Mã chương không hợp lệ.' }, 400);
  }
  if (isEdgeCatalogEnabled(c.env)) {
    const edge = await fallbackGetChapterPages(c.env, chapterId).catch(() => null);
    if (edge) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({ success: true, data: edge });
    }
  }
  try {
    const db = getDb(c.env);
    const chapterRes = await db.execute({
      sql: `SELECT ch.id, ch.comic_id, ch.chapter_number, ch.title, ch.pages_json, c.slug AS comic_slug, c.title AS comic_title
            FROM chapters ch JOIN comics c ON ch.comic_id = c.id WHERE ch.id = ? AND COALESCE(c.is_hidden, 0) = 0 LIMIT 1`,
      args: [chapterId],
    });
    if (chapterRes.rows.length === 0) {
      const fb = await fallbackGetChapterPages(c.env, chapterId).catch(() => null);
      if (fb) {
        c.header('X-Data-Source', 'backup-fallback');
        c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
        return c.json({ success: true, data: fb });
      }
      return c.json({ success: false, message: 'Không tìm thấy chương truyện này.' }, 404);
    }

    const comicId = Number(chapterRes.rows[0].comic_id);
    const rawPagesJson = String(chapterRes.rows[0].pages_json || '');
    let packedPages: Array<[string, string, number, number, string]> = [];
    if (rawPagesJson && rawPagesJson !== '[]') {
      try {
        const parsed = JSON.parse(rawPagesJson);
        if (Array.isArray(parsed) && parsed.length > 0) {
          packedPages = parsed;
        }
      } catch {}
    }

    const [pagesRes, navRes, comicRes] = await Promise.all([
      packedPages.length > 0
        ? Promise.resolve({ rows: [] as Record<string, unknown>[] })
        : db.execute({
            sql: `SELECT id, page_index, tg_file_id, gh_fallback_path, width, height, format FROM chapter_pages WHERE chapter_id = ? ORDER BY page_index ASC`,
            args: [chapterId],
          }),
      db.execute({
        sql: `SELECT id, chapter_number, title FROM chapters WHERE comic_id = ? ORDER BY chapter_number ASC`,
        args: [comicId],
      }),
      db.execute({
        sql: `SELECT id, slug, title, cover_file_id, cover_gh_path, status, views_total, rating_avg, updated_at FROM comics WHERE id != ? AND COALESCE(is_hidden, 0) = 0 ORDER BY views_week DESC, id DESC LIMIT 6`,
        args: [comicId],
      }),
    ]);

    const ttl = Number(c.env.IMAGE_TOKEN_TTL_SECONDS || 900);
    const pages = packedPages.length > 0
      ? await Promise.all(
          packedPages.map(async (item, idx) => {
            const fmt = String(item[4] || 'avif');
            return {
              index: idx,
              url: await signImageUrl(String(item[0] || ''), c.env.HMAC_SECRET_KEY, ttl, String(item[1] || ''), fmt),
              width: Number(item[2] || 1080),
              height: Number(item[3] || 1400),
              format: fmt,
            };
          })
        )
      : await Promise.all(
          pagesRes.rows.map(async (row) => {
            const fmt = String(row.format || 'avif');
            return {
              index: Number(row.page_index),
              url: await signImageUrl(String(row.tg_file_id), c.env.HMAC_SECRET_KEY, ttl, String(row.gh_fallback_path || ''), fmt),
              width: Number(row.width || 1080),
              height: Number(row.height || 1400),
              format: fmt,
            };
          })
        );

    const recommendedComics = await Promise.all(
      comicRes.rows.map(async (row) => {
        const rf = String(row.cover_file_id || '');
        const rg = String(row.cover_gh_path || '');
        return {
          id: Number(row.id),
          slug: String(row.slug),
          title: String(row.title),
          cover_url: rf ? await signImageUrl(rf, c.env.HMAC_SECRET_KEY, ttl, rg) : '',
          status: String(row.status),
          views_total: Number(row.views_total || 0),
          rating_avg: Number(row.rating_avg || 5.0),
          updated_at: String(row.updated_at),
        };
      })
    );

    const allChapters = navRes.rows;
    const currentIdx = allChapters.findIndex((ch) => Number(ch.id) === chapterId);
    const prevChapter = currentIdx > 0 ? allChapters[currentIdx - 1] : null;
    const nextChapter = currentIdx >= 0 && currentIdx < allChapters.length - 1 ? allChapters[currentIdx + 1] : null;

    const chapterMeta = {
      id: Number(chapterRes.rows[0].id),
      comic_id: comicId,
      chapter_number: Number(chapterRes.rows[0].chapter_number),
      title: String(chapterRes.rows[0].title || ''),
      comic_slug: String(chapterRes.rows[0].comic_slug || ''),
      comic_title: String(chapterRes.rows[0].comic_title || ''),
    };

    c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
    return c.json({
      success: true,
      data: {
        chapter: chapterMeta,
        prev_chapter: prevChapter,
        next_chapter: nextChapter,
        pages,
        all_chapters: allChapters,
        recommended_comics: recommendedComics,
      },
    });
  } catch {
    const chapterId = Number(c.req.param('id'));
    if (Number.isFinite(chapterId) && chapterId > 0) {
      const fb = await fallbackGetChapterPages(c.env, chapterId).catch(() => null);
      if (fb) {
        c.header('X-Data-Source', 'backup-fallback');
        c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
        return c.json({ success: true, data: fb });
      }
    }
    return c.json({ success: false, message: 'Không thể tải danh sách trang ảnh.' }, 500);
  }
});

apiRoutes.post('/comics/:id/view', async (c) => {
  try {
    const comicId = Number(c.req.param('id'));
    if (!Number.isFinite(comicId) || comicId <= 0) return c.json({ success: false }, 400);
    const db = getDb(c.env);
    await db.execute({
      sql: `UPDATE comics SET views_day = views_day + 1, views_week = views_week + 1, views_month = views_month + 1, views_total = views_total + 1 WHERE id = ?`,
      args: [comicId],
    });
    return c.json({ success: true });
  } catch {
    return c.json({ success: false }, 500);
  }
});

apiRoutes.post('/comics/:id/rate', async (c) => {
  try {
    const comicId = Number(c.req.param('id'));
    if (!Number.isFinite(comicId) || comicId <= 0) return c.json({ success: false, message: 'Mã truyện không hợp lệ.' }, 400);
    const body = (await c.req.json().catch(() => ({}))) as { rating?: number };
    const score = Number(body.rating);
    if (!Number.isFinite(score) || score < 1 || score > 5) return c.json({ success: false, message: 'Điểm từ 1 đến 5 sao.' }, 400);
    const db = getDb(c.env);
    const res = await db.execute({ sql: 'SELECT rating_avg, rating_count FROM comics WHERE id = ? LIMIT 1', args: [comicId] });
    if (res.rows.length === 0) return c.json({ success: false, message: 'Không tìm thấy truyện.' }, 404);
    const curAvg = Number(res.rows[0].rating_avg || 5.0);
    const curCount = Number(res.rows[0].rating_count || 1);
    const nextCount = curCount + 1;
    const nextAvg = Math.round(((curAvg * curCount + score) / nextCount) * 100) / 100;
    await db.execute({ sql: 'UPDATE comics SET rating_avg = ?, rating_count = ? WHERE id = ?', args: [nextAvg, nextCount, comicId] });
    return c.json({ success: true, data: { rating_avg: nextAvg, rating_count: nextCount } });
  } catch {
    return c.json({ success: false, message: 'Không thể gửi đánh giá.' }, 500);
  }
});

apiRoutes.post('/reports', async (c) => {
  try {
    const body = (await c.req.json().catch(() => ({}))) as {
      comic_id?: number; chapter_id?: number | null; reason?: string; detail?: string;
    };
    const comicId = Number(body.comic_id);
    const chapterId = body.chapter_id ? Number(body.chapter_id) : null;
    const reason = String(body.reason || '').trim().slice(0, 120);
    const detail = String(body.detail || '').trim().slice(0, 500);
    if (!Number.isFinite(comicId) || comicId <= 0 || !reason) {
      return c.json({ success: false, message: 'Vui lòng chọn lý do báo lỗi.' }, 400);
    }
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);
    await db.execute({
      sql: 'INSERT INTO chapter_reports (comic_id, chapter_id, reason, detail) VALUES (?, ?, ?, ?)',
      args: [comicId, chapterId, reason, detail],
    });
    return c.json({ success: true, message: 'Đã ghi nhận báo lỗi. Cảm ơn bạn!' });
  } catch {
    return c.json({ success: false, message: 'Không thể gửi báo lỗi lúc này.' }, 500);
  }
});

apiRoutes.get('/leaderboard/:category', async (c) => {
  const category = c.req.param('category');
  const period = c.req.query('period') || 'daily';
  const page = Math.max(1, parseInt(c.req.query('page') || '1', 10) || 1);
  if (isEdgeCatalogEnabled(c.env) && category !== 'member') {
    const edge = await fallbackGetLeaderboard(c.env, category, period, page).catch(() => null);
    if (edge) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({ success: true, data: edge });
    }
  }
  try {
    const limit = 30;
    const offset = (page - 1) * limit;

    const db = getDb(c.env);
    await ensureSchemaMigrated(db);

    let viewCol = 'views_day';
    if (period === 'weekly') viewCol = 'views_week';
    else if (period === 'monthly') viewCol = 'views_month';
    else if (period === 'all-time') viewCol = 'views_total';

    const ttl = Number(c.env.IMAGE_TOKEN_TTL_SECONDS || 900);

    if (category === 'manga' || category === 'waifu') {
      const countRes = await db.execute('SELECT COUNT(*) AS total FROM comics WHERE COALESCE(is_hidden, 0) = 0');
      const total = Number(countRes.rows[0]?.total || 0);

      const listRes = await db.execute({
        sql: `
          SELECT id, slug, title, cover_file_id, cover_gh_path, status, ${viewCol} AS views, likes_count,
                 (SELECT MAX(ch.chapter_number) FROM chapters ch WHERE ch.comic_id = comics.id) AS latest_chapter,
               (SELECT ch.id FROM chapters ch WHERE ch.comic_id = comics.id ORDER BY ch.chapter_number DESC LIMIT 1) AS latest_chapter_id
          FROM comics
          WHERE COALESCE(is_hidden, 0) = 0
          ORDER BY ${viewCol} DESC, likes_count DESC, updated_at DESC
          LIMIT ? OFFSET ?
        `,
        args: [limit, offset],
      });

      const items = await Promise.all(
        listRes.rows.map(async (row) => {
          const cf = String(row.cover_file_id || '');
          const cg = String(row.cover_gh_path || '');
          return {
            id: Number(row.id),
            slug: String(row.slug),
            title: String(row.title),
            cover_url: await resolveCoverUrl(db, c.env, Number(row.id), cf, cg, ttl),
            views: Number(row.views || 0),
            likes_count: Number(row.likes_count || 0),
            status: String(row.status),
            latest_chapter: row.latest_chapter !== null ? Number(row.latest_chapter) : null,
      latest_chapter_id: row.latest_chapter_id !== null && row.latest_chapter_id !== undefined ? Number(row.latest_chapter_id) : null,
          };
        })
      );

      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({
        success: true,
        data: {
          category,
          period,
          items,
          pagination: { page, limit, total, totalPages: Math.ceil(total / limit), startRank: offset + 1 },
        },
      });
    } else if (category === 'artists') {
      const authorsRes = await db.execute({
        sql: `
          SELECT a.id, a.slug, a.name,
                 COALESCE(SUM(c.${viewCol}), 0) AS total_views,
                 COALESCE(SUM(c.likes_count), 0) AS total_likes,
                 COUNT(c.id) AS comic_count,
                 (SELECT c2.cover_file_id FROM comics c2 WHERE c2.author_id = a.id ORDER BY c2.${viewCol} DESC LIMIT 1) AS cover_file_id,
                 (SELECT c2.cover_gh_path FROM comics c2 WHERE c2.author_id = a.id ORDER BY c2.${viewCol} DESC LIMIT 1) AS cover_gh_path
          FROM authors a
          JOIN comics c ON c.author_id = a.id AND COALESCE(c.is_hidden, 0) = 0
          GROUP BY a.id
          ORDER BY total_views DESC, total_likes DESC
          LIMIT ? OFFSET ?
        `,
        args: [limit, offset],
      });

      const items = await Promise.all(
        authorsRes.rows.map(async (row) => {
          const cf = String(row.cover_file_id || '');
          const cg = String(row.cover_gh_path || '');
          return {
            id: Number(row.id),
            slug: String(row.slug),
            name: String(row.name),
            views: Number(row.total_views || 0),
            likes_count: Number(row.total_likes || 0),
            comic_count: Number(row.comic_count || 0),
            cover_url: await resolveCoverUrl(db, c.env, Number(row.id), cf, cg, ttl),
          };
        })
      );

      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({
        success: true,
        data: {
          category,
          period,
          items,
          pagination: { page, limit, total: items.length, totalPages: 1, startRank: offset + 1 },
        },
      });
    } else if (category === 'translator') {
      const transRes = await db.execute({
        sql: `
          SELECT t.id, t.slug, t.name,
                 COALESCE(SUM(c.${viewCol}), 0) AS total_views,
                 COALESCE(SUM(c.likes_count), 0) AS total_likes,
                 COUNT(c.id) AS comic_count,
                 (SELECT c2.cover_file_id FROM comics c2 WHERE c2.translator_id = t.id ORDER BY c2.${viewCol} DESC LIMIT 1) AS cover_file_id,
                 (SELECT c2.cover_gh_path FROM comics c2 WHERE c2.translator_id = t.id ORDER BY c2.${viewCol} DESC LIMIT 1) AS cover_gh_path
          FROM translators t
          JOIN comics c ON c.translator_id = t.id AND COALESCE(c.is_hidden, 0) = 0
          GROUP BY t.id
          ORDER BY total_views DESC, total_likes DESC
          LIMIT ? OFFSET ?
        `,
        args: [limit, offset],
      });

      const items = await Promise.all(
        transRes.rows.map(async (row) => {
          const cf = String(row.cover_file_id || '');
          const cg = String(row.cover_gh_path || '');
          return {
            id: Number(row.id),
            slug: String(row.slug),
            name: String(row.name),
            views: Number(row.total_views || 0),
            likes_count: Number(row.total_likes || 0),
            comic_count: Number(row.comic_count || 0),
            cover_url: await resolveCoverUrl(db, c.env, Number(row.id), cf, cg, ttl),
          };
        })
      );

      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({
        success: true,
        data: {
          category,
          period,
          items,
          pagination: { page, limit, total: items.length, totalPages: 1, startRank: offset + 1 },
        },
      });
    } else if (category === 'member') {
      const usersRes = await db.execute({
        sql: `
          SELECT u.id, u.username, u.display_name, u.avatar_seed, u.role, u.created_at,
                 (SELECT COUNT(*) FROM comments cm WHERE cm.user_id = u.id) AS comment_count
          FROM users u
          ORDER BY comment_count DESC
          LIMIT ? OFFSET ?
        `,
        args: [limit, offset],
      });

      const items = usersRes.rows.map((row) => {
        const comments = Number(row.comment_count || 0);
        const score = comments * 25 + 100;
        return {
          id: Number(row.id),
          slug: String(row.username),
          name: String(row.display_name || row.username),
          avatar_seed: String(row.avatar_seed || row.username),
          role: String(row.role || 'user'),
          score,
          views: score,
          comic_count: comments,
        };
      });

      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({
        success: true,
        data: {
          category,
          period,
          items,
          pagination: { page, limit, total: items.length, totalPages: 1, startRank: offset + 1 },
        },
      });
    }

    return c.json({ success: true, data: { category, period, items: [], pagination: { page: 1, limit: 30, total: 0, totalPages: 1, startRank: 1 } } });
  } catch {
    const category = c.req.param('category');
    const period = c.req.query('period') || 'daily';
    const page = Math.max(1, parseInt(c.req.query('page') || '1', 10) || 1);
    const fb = await fallbackGetLeaderboard(c.env, category, period, page).catch(() => null);
    if (fb) {
      c.header('X-Data-Source', 'backup-fallback');
      c.header('Cache-Control', 'public, max-age=60, stale-while-revalidate=300');
      return c.json({ success: true, data: fb });
    }
    return c.json({ success: false, message: 'Không thể tải bảng xếp hạng.' }, 500);
  }
});

apiRoutes.get('/spotlights', async (c) => {
  if (isEdgeCatalogEnabled(c.env)) {
    const edge = await fallbackGetSettings(c.env).catch(() => null);
    if (edge?.spotlights) {
      c.header('X-Data-Source', 'github-edge');
      c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
      return c.json({ success: true, data: edge.spotlights });
    }
  }
  try {
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);
    const res = await db.execute(`
      SELECT id, code, platform, placement, title, subtitle, cta_text,
             image_url, badge_text, priority, trigger_page, cooldown_hours
      FROM spotlight_campaigns
      WHERE is_active = 1
      ORDER BY priority DESC, id DESC
    `);
    c.header('Cache-Control', 'public, max-age=120, stale-while-revalidate=600');
    return c.json({ success: true, data: res.rows });
  } catch {
    const fb = await fallbackGetSettings(c.env).catch(() => null);
    if (fb?.spotlights) {
      c.header('X-Data-Source', 'backup-fallback');
      return c.json({ success: true, data: fb.spotlights });
    }
    return c.json({ success: true, data: [] });
  }
});


