import { Hono } from 'hono';
import { cors } from 'hono/cors';
import type { Env } from './types';
import { rateLimitMiddleware } from './middleware/rateLimit';
import { getDb } from './db/client';
import { ensureSchemaMigrated } from './db/migrate';
import { apiRoutes } from './routes/api';
import { adminRoutes } from './routes/admin';
import { imageProxyRoutes } from './routes/imageProxy';
import { spotlightRedirectRoutes } from './routes/spotlight';
import { authRoutes } from './routes/auth';
import { commentsRoutes } from './routes/comments';

const app = new Hono<{ Bindings: Env }>();

app.use(
  '*',
  cors({
    origin: '*',
    allowMethods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
    allowHeaders: ['Content-Type', 'Authorization'],
    maxAge: 86400,
  })
);

app.use('*', async (c, next) => {
  await next();
  c.header('X-Content-Type-Options', 'nosniff');
  c.header('X-Frame-Options', 'DENY');
  c.header('Referrer-Policy', 'strict-origin-when-cross-origin');
});

app.get('/health', async (c) => {
  let dbOk = false;
  try {
    const db = getDb(c.env);
    await db.execute('SELECT 1');
    dbOk = true;
  } catch {
    dbOk = false;
  }
  return c.json(
    {
      status: dbOk ? 'ok' : 'degraded',
      service: 'comic-edge-worker',
      db: dbOk ? 'connected' : 'error',
      timestamp: new Date().toISOString(),
    },
    dbOk ? 200 : 503
  );
});

app.get('/sitemap.xml', async (c) => {
  try {
    const db = getDb(c.env);
    await ensureSchemaMigrated(db);
    const comicsRes = await db.execute('SELECT slug, updated_at FROM comics ORDER BY updated_at DESC LIMIT 2000');
    const genresRes = await db.execute('SELECT slug FROM genres');

    const origin = new URL(c.req.url).origin;
    let xml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`;
    xml += `  <url>\n    <loc>${origin}/</loc>\n    <changefreq>daily</changefreq>\n    <priority>1.0</priority>\n  </url>\n`;

    for (const row of genresRes.rows) {
      xml += `  <url>\n    <loc>${origin}/genres/${row.slug}</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>\n`;
    }

    for (const row of comicsRes.rows) {
      const slug = row.slug;
      xml += `  <url>\n    <loc>${origin}/comic/${slug}</loc>\n    <lastmod>${String(row.updated_at || '').split(' ')[0] || new Date().toISOString().split('T')[0]}</lastmod>\n    <changefreq>hourly</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
    }

    xml += `</urlset>`;
    c.header('Content-Type', 'application/xml; charset=utf-8');
    c.header('Cache-Control', 'public, max-age=3600, stale-while-revalidate=86400');
    return c.body(xml);
  } catch {
    return c.text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>', 200, {
      'Content-Type': 'application/xml; charset=utf-8'
    });
  }
});

app.get('/robots.txt', async (c) => {
  const origin = new URL(c.req.url).origin;
  const txt = `User-agent: *\nAllow: /\n\nSitemap: ${origin}/sitemap.xml\n`;
  c.header('Content-Type', 'text/plain; charset=utf-8');
  c.header('Cache-Control', 'public, max-age=86400');
  return c.body(txt);
});

app.use('/api/*', rateLimitMiddleware);
app.route('/api/admin', adminRoutes);
app.route('/api/auth', authRoutes);
app.route('/api/comments', commentsRoutes);
app.route('/api', apiRoutes);
app.route('/img', imageProxyRoutes);
app.route('/go', spotlightRedirectRoutes);

app.notFound((c) => c.json({ success: false, message: 'Đường dẫn không tồn tại.' }, 404));

export default app;
