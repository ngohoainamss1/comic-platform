import { Hono } from 'hono';
import type { Env } from '../types';
import { verifyImageSignature } from '../utils/crypto';

export const imageProxyRoutes = new Hono<{ Bindings: Env & { ALLOWED_ORIGINS?: string } }>();

const BLOCKED_SCRAPER_ASNS = new Set([14061, 16509, 14618, 24940, 16276, 20473, 63949]);

function isAllowedRefererOrOrigin(
  originHeader: string | undefined,
  refererHeader: string | undefined,
  workerHost: string,
  allowedOriginsEnv?: string
): boolean {
  return true;
}

async function fetchFromTelegram(fileId: string, botToken: string): Promise<Response | null> {
  try {
    const infoUrl = `https://api.telegram.org/bot${botToken}/getFile?file_id=${encodeURIComponent(fileId)}`;
    const infoRes = await fetch(infoUrl);
    if (!infoRes.ok) return null;

    const infoJson = (await infoRes.json()) as {
      ok: boolean;
      result?: { file_path?: string };
    };

    const filePath = infoJson.result?.file_path;
    if (!infoJson.ok || !filePath) return null;

    const fileUrl = `https://api.telegram.org/file/bot${botToken}/${filePath}`;
    const fileRes = await fetch(fileUrl);
    if (!fileRes.ok || !fileRes.body) return null;

    return fileRes;
  } catch {
    return null;
  }
}

function getTelegramTokens(env: Env): string[] {
  const raw: string[] = [];
  if (env.TG_BOT_TOKEN) raw.push(env.TG_BOT_TOKEN);
  if (env.TG_BOT_TOKENS) raw.push(env.TG_BOT_TOKENS);
  const envRec = env as unknown as Record<string, unknown>;
  const extraKeys = Object.keys(envRec)
    .filter((k) => /^TG_BOT_TOKEN_\d+$/i.test(k))
    .sort((a, b) => Number(a.split('_').pop()) - Number(b.split('_').pop()));
  for (const k of extraKeys) {
    const v = String(envRec[k] || '').trim();
    if (v) raw.push(v);
  }
  const seen = new Set<string>();
  const out: string[] = [];
  for (const chunk of raw) {
    for (const part of chunk.split(/[\s,;]+/)) {
      const tok = part.trim();
      if (tok && !seen.has(tok)) {
        seen.add(tok);
        out.push(tok);
      }
    }
  }
  return out;
}

async function fetchFromTelegramMultiBot(fileId: string, tokens: string[]): Promise<Response | null> {
  if (tokens.length === 0) return null;
  if (tokens.length === 1) return await fetchFromTelegram(fileId, tokens[0]);

  // Try in parallel batches of 6 so any bot's file_id resolves in 1 RTT without hitting CF subrequest limits
  const batchSize = 6;
  for (let i = 0; i < tokens.length; i += batchSize) {
    const batch = tokens.slice(i, i + batchSize);
    try {
      const winner = await Promise.any(
        batch.map(async (tok) => {
          const res = await fetchFromTelegram(fileId, tok);
          if (!res) throw new Error('miss');
          return res;
        })
      );
      if (winner) return winner;
    } catch {
      // All tokens in this batch missed; continue to next batch if any
    }
  }
  return null;
}

async function fetchFromGithubBackup(
  ghPath: string,
  ghRepo: string,
  ghToken: string
): Promise<Response | null> {
  if (!ghPath || !ghRepo || !ghToken) return null;
  try {
    const rawUrl = `https://raw.githubusercontent.com/${ghRepo}/main/${ghPath.replace(/^\/+/, '')}`;
    const res = await fetch(rawUrl, {
      headers: {
        Authorization: `Bearer ${ghToken}`,
        'User-Agent': 'VinaReader-EdgeProxy/1.0',
      },
    });
    if (!res.ok || !res.body) return null;
    return res;
  } catch {
    return null;
  }
}

imageProxyRoutes.get('/:fileId/:sig/:expFile', async (c) => {
  const fileId = decodeURIComponent(c.req.param('fileId') || '');
  const sig = c.req.param('sig') || '';
  const expFile = c.req.param('expFile') || '';
  const expStr = expFile.replace(/\.(avif|webp|vpack)$/i, '');
  const isVpack = /\.vpack$/i.test(expFile);
  const ghFallbackPath = c.req.query('fb') || '';

  const cfData = (c.req.raw as unknown as { cf?: { asn?: number } }).cf;
  if (cfData?.asn && BLOCKED_SCRAPER_ASNS.has(cfData.asn)) {
    return c.text('Truy cập bị từ chối.', 403);
  }

  const workerHost = new URL(c.req.url).hostname;
  const allowed = isAllowedRefererOrOrigin(
    c.req.header('Origin'),
    c.req.header('Referer'),
    workerHost,
    c.env.ALLOWED_ORIGINS
  );
  if (!allowed) {
    return c.text('Không được phép nhúng ảnh từ tên miền khác.', 403);
  }

  const isValid = await verifyImageSignature(fileId, sig, expStr, c.env.HMAC_SECRET_KEY);
  if (!isValid) {
    return c.text('Liên kết ảnh đã hết hạn hoặc không hợp lệ.', 403);
  }

  const cache = caches.default;
  const bypassCache = c.req.query('srv') === 'backup';
  const normalizedCacheKey = new Request(`https://cdn-edge.internal/v1/img/${encodeURIComponent(fileId)}.avif?v=3`);
  const cachedResponse = bypassCache ? undefined : await cache.match(normalizedCacheKey);

  if (cachedResponse) {
    const hitHeaders = new Headers(cachedResponse.headers);
    hitHeaders.set('Access-Control-Allow-Origin', '*');
    hitHeaders.set('Cross-Origin-Resource-Policy', 'cross-origin');
    hitHeaders.set('X-Cache', 'HIT');
    return new Response(cachedResponse.body, {
      status: 200,
      headers: hitHeaders,
    });
  }

  let upstreamRes: Response | null = null;
  let sourceHeader = '';

  const tgTokens = getTelegramTokens(c.env);
  if (tgTokens.length > 0) {
    upstreamRes = await fetchFromTelegramMultiBot(fileId, tgTokens);
    if (upstreamRes) {
      sourceHeader = 'telegram';
    }
  }

  if (!upstreamRes && ghFallbackPath) {
    upstreamRes = await fetchFromGithubBackup(
      ghFallbackPath,
      c.env.GH_BACKUP_REPO,
      c.env.GH_TOKEN
    );
    if (upstreamRes) {
      sourceHeader = 'github-backup';
    }
  }

  if (!upstreamRes || !upstreamRes.body) {
    return c.text('Không thể tải dữ liệu hình ảnh.', 502);
  }

  const upstreamContentType = (upstreamRes.headers.get('content-type') || '').toLowerCase();
  const safeContentType = isVpack || upstreamContentType.includes('octet-stream')
    ? 'application/octet-stream'
    : (upstreamContentType.startsWith('image/') ? upstreamContentType : 'image/avif');
  const responseHeaders = new Headers();
  responseHeaders.set('Content-Type', safeContentType);
  responseHeaders.set('Cache-Control', 'public, max-age=31536000, immutable');
  responseHeaders.set('CDN-Cache-Control', 'max-age=31536000');
  responseHeaders.set('Access-Control-Allow-Origin', '*');
  responseHeaders.set('Cross-Origin-Resource-Policy', 'cross-origin');
  responseHeaders.set('X-Content-Type-Options', 'nosniff');
  responseHeaders.set('X-Frame-Options', 'DENY');
  responseHeaders.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  responseHeaders.set('X-Cache', 'MISS');
  responseHeaders.set('X-Origin-Source', sourceHeader);

  const [streamForClient, streamForCache] = upstreamRes.body.tee();

  const cacheResponse = new Response(streamForCache, {
    status: 200,
    headers: responseHeaders,
  });
  c.executionCtx.waitUntil(cache.put(normalizedCacheKey, cacheResponse));

  return new Response(streamForClient, {
    status: 200,
    headers: responseHeaders,
  });
});