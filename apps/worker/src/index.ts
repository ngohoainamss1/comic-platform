import { Hono } from 'hono';
import { cors } from 'hono/cors';
import type { Env } from './types';
import { rateLimitMiddleware } from './middleware/rateLimit';
import { apiRoutes } from './routes/api';
import { adminRoutes } from './routes/admin';
import { imageProxyRoutes } from './routes/imageProxy';
import { authRoutes } from './routes/auth';
import { commentsRoutes } from './routes/comments';
import { getDb } from './db/client';
import { fallbackGetGenres, fetchBackupJson, isEdgeCatalogEnabled, type BackupCatalogComic } from './db/backupFallback';

const app = new Hono<{ Bindings: Env }>();
// Bump after a destructive catalog reset to use fresh Cloudflare Edge Cache keys immediately.
const CATALOG_RESPONSE_CACHE_VERSION = '2026-12-14-recovery-v2';

app.use(
  '*',
  cors({
    origin: '*',
    allowMethods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
    allowHeaders: ['Content-Type', 'Authorization'],
    maxAge: 86400,
  })
);

app.get('/health', (c) => c.json({ status: 'ok', service: 'comic-edge-worker', timestamp: new Date().toISOString() }));

// SEO robots.txt
app.get('/robots.txt', (c) => {
  const robots = `User-agent: *
Allow: /
Disallow: /admin
Disallow: /api/admin

Sitemap: https://comic-platform-3k0.pages.dev/sitemap.xml
`;
  return c.text(robots, 200, { 'Content-Type': 'text/plain; charset=utf-8' });
});

// SEO sitemap.xml dynamically generated from GitHub Edge Store (0 D1 reads) with D1 fallback
app.get('/sitemap.xml', async (c) => {
  if (isEdgeCatalogEnabled(c.env)) {
    try {
      const [comicsFb, genresFb] = await Promise.all([
        fetchBackupJson<BackupCatalogComic[]>(c.env, 'db-backup/comics.json'),
        fallbackGetGenres(c.env),
      ]);
      if (comicsFb || genresFb) {
        const baseUrl = 'https://comic-platform-3k0.pages.dev';
        let xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`;
        xml += `  <url>\n    <loc>${baseUrl}/</loc>\n    <changefreq>hourly</changefreq>\n    <priority>1.0</priority>\n  </url>\n`;
        xml += `  <url>\n    <loc>${baseUrl}/browse</loc>\n    <changefreq>hourly</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
        for (const g of genresFb || []) {
          xml += `  <url>\n    <loc>${baseUrl}/browse?inc=${encodeURIComponent(g.slug)}</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.7</priority>\n  </url>\n`;
        }
        for (const row of comicsFb || []) {
          const lastMod = String(row.updated_at || '').split(' ')[0] || new Date().toISOString().split('T')[0];
          xml += `  <url>\n    <loc>${baseUrl}/comic/${encodeURIComponent(row.slug)}</loc>\n    <lastmod>${lastMod}</lastmod>\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
        }
        xml += `</urlset>`;
        c.header('X-Data-Source', 'github-edge');
        c.header('Cache-Control', 'public, max-age=1800, stale-while-revalidate=86400');
        return c.text(xml, 200, { 'Content-Type': 'application/xml; charset=utf-8' });
      }
    } catch {}
  }
  try {
    const db = getDb(c.env);
    const [comicsRes, genresRes, chaptersRes] = await Promise.all([
      db.execute('SELECT slug, updated_at FROM comics WHERE COALESCE(is_hidden, 0) = 0 ORDER BY updated_at DESC LIMIT 5000'),
      db.execute('SELECT slug FROM genres ORDER BY name ASC'),
      db.execute(`
        SELECT ch.id, ch.chapter_number, ch.created_at, c.slug AS comic_slug
        FROM chapters ch
        JOIN comics c ON ch.comic_id = c.id
        WHERE COALESCE(c.is_hidden, 0) = 0
        ORDER BY ch.id DESC
        LIMIT 5000
      `),
    ]);

    let xml = `<?xml version="1.0" encoding="UTF-8"?>\n`;
    xml += `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`;
    
    // Static pages (khớp 100% với router frontend)
    const baseUrl = 'https://comic-platform-3k0.pages.dev';
    xml += `  <url>\n    <loc>${baseUrl}/</loc>\n    <changefreq>hourly</changefreq>\n    <priority>1.0</priority>\n  </url>\n`;
    xml += `  <url>\n    <loc>${baseUrl}/browse</loc>\n    <changefreq>hourly</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
    xml += `  <url>\n    <loc>${baseUrl}/genres</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.8</priority>\n  </url>\n`;
    xml += `  <url>\n    <loc>${baseUrl}/leaderboard/manga</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.8</priority>\n  </url>\n`;

    // Genre pages
    for (const row of genresRes.rows) {
      xml += `  <url>\n    <loc>${baseUrl}/browse?inc=${encodeURIComponent(String(row.slug))}</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.7</priority>\n  </url>\n`;
    }

    // Comic detail pages
    for (const row of comicsRes.rows) {
      const lastMod = String(row.updated_at || '').split(' ')[0] || new Date().toISOString().split('T')[0];
      xml += `  <url>\n    <loc>${baseUrl}/comic/${encodeURIComponent(String(row.slug))}</loc>\n    <lastmod>${lastMod}</lastmod>\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
    }

    // Chapter reader SEO pages
    for (const row of chaptersRes.rows) {
      const lastMod = String(row.created_at || '').split(' ')[0] || new Date().toISOString().split('T')[0];
      const cSlug = encodeURIComponent(String(row.comic_slug));
      const cNum = Number(row.chapter_number);
      const cId = Number(row.id);
      xml += `  <url>\n    <loc>${baseUrl}/read/${cSlug}/chap-${cNum}-${cId}</loc>\n    <lastmod>${lastMod}</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>0.7</priority>\n  </url>\n`;
    }

    xml += `</urlset>`;
    c.header('Cache-Control', 'public, max-age=1800, stale-while-revalidate=86400');
    return c.text(xml, 200, { 'Content-Type': 'application/xml; charset=utf-8' });
  } catch (err) {
    try {
      const [comicsFb, genresFb] = await Promise.all([
        fetchBackupJson<BackupCatalogComic[]>(c.env, 'db-backup/comics.json'),
        fallbackGetGenres(c.env),
      ]);
      if (comicsFb || genresFb) {
        const baseUrl = 'https://comic-platform-3k0.pages.dev';
        let xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`;
        xml += `  <url>\n    <loc>${baseUrl}/</loc>\n    <changefreq>hourly</changefreq>\n    <priority>1.0</priority>\n  </url>\n`;
        xml += `  <url>\n    <loc>${baseUrl}/browse</loc>\n    <changefreq>hourly</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
        for (const g of genresFb || []) {
          xml += `  <url>\n    <loc>${baseUrl}/browse?inc=${encodeURIComponent(g.slug)}</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.7</priority>\n  </url>\n`;
        }
        for (const row of comicsFb || []) {
          const lastMod = String(row.updated_at || '').split(' ')[0] || new Date().toISOString().split('T')[0];
          xml += `  <url>\n    <loc>${baseUrl}/comic/${encodeURIComponent(row.slug)}</loc>\n    <lastmod>${lastMod}</lastmod>\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
        }
        xml += `</urlset>`;
        c.header('X-Data-Source', 'backup-fallback');
        return c.text(xml, 200, { 'Content-Type': 'application/xml; charset=utf-8' });
      }
    } catch {}
    return c.text('<!-- Sitemap generation error -->', 500);
  }
});

app.use('/api/*', rateLimitMiddleware);

// Cloudflare Edge Cache for public GET endpoints -> eliminates ~95%+ D1 reads
app.use('/api/*', async (c, next) => {
  if (c.req.method !== 'GET') return next();
  const path = c.req.path;
  if (
    path.startsWith('/api/admin') ||
    path.startsWith('/api/auth') ||
    c.req.header('Authorization')
  ) {
    return next();
  }
  const cache = (caches as unknown as { default?: Cache }).default;
  if (!cache) return next();
  const cacheKeyUrl = new URL(c.req.url);
  cacheKeyUrl.searchParams.set('__catalog_cache', CATALOG_RESPONSE_CACHE_VERSION);
  const cacheKey = new Request(cacheKeyUrl.toString(), { method: 'GET' });
  const cached = await cache.match(cacheKey);
  if (cached) {
    return cached;
  }
  await next();
  if (c.res && c.res.status === 200) {
    const cc = c.res.headers.get('Cache-Control') || '';
    if (cc.includes('public')) {
      c.executionCtx.waitUntil(cache.put(cacheKey, c.res.clone()));
    }
  }
});

app.route('/api/admin', adminRoutes);
app.route('/api/auth', authRoutes);
app.route('/api/comments', commentsRoutes);
app.route('/api', apiRoutes);
app.route('/img', imageProxyRoutes);

app.notFound((c) => c.json({ success: false, message: 'Đường dẫn không tồn tại.' }, 404));

export default app;
