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

// SEO sitemap.xml dynamically generated from Turso DB
app.get('/sitemap.xml', async (c) => {
  try {
    const db = getDb(c.env);
    const comicsRes = await db.execute('SELECT slug, updated_at FROM comics ORDER BY updated_at DESC LIMIT 5000');
    const genresRes = await db.execute('SELECT slug FROM genres');

    let xml = `<?xml version="1.0" encoding="UTF-8"?>\n`;
    xml += `<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n`;
    
    // Static pages
    const baseUrl = 'https://comic-platform-3k0.pages.dev';
    xml += `  <url>\n    <loc>${baseUrl}/</loc>\n    <changefreq>hourly</changefreq>\n    <priority>1.0</priority>\n  </url>\n`;
    xml += `  <url>\n    <loc>${baseUrl}/catalog</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
    xml += `  <url>\n    <loc>${baseUrl}/genres</loc>\n    <changefreq>daily</changefreq>\n    <priority>0.8</priority>\n  </url>\n`;

    // Genre pages
    for (const row of genresRes.rows) {
      xml += `  <url>\n    <loc>${baseUrl}/genre/${row.slug}</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.7</priority>\n  </url>\n`;
    }

    // Comic detail pages
    for (const row of comicsRes.rows) {
      const lastMod = String(row.updated_at || '').split(' ')[0] || new Date().toISOString().split('T')[0];
      xml += `  <url>\n    <loc>${baseUrl}/manga/${row.slug}</loc>\n    <lastmod>${lastMod}</lastmod>\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>\n`;
    }

    xml += `</urlset>`;
    return c.text(xml, 200, { 'Content-Type': 'application/xml; charset=utf-8' });
  } catch (err) {
    return c.text('<!-- Sitemap generation error -->', 500);
  }
});

app.use('/api/*', rateLimitMiddleware);
app.route('/api/admin', adminRoutes);
app.route('/api/auth', authRoutes);
app.route('/api/comments', commentsRoutes);
app.route('/api', apiRoutes);
app.route('/img', imageProxyRoutes);

app.notFound((c) => c.json({ success: false, message: 'Đường dẫn không tồn tại.' }, 404));

export default app;
