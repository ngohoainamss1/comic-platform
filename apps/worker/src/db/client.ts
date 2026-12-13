import { createClient, type Client } from '@libsql/client/web';
import type { Env } from '../types';

export function getDb(env: Env): Client {
  const url = (env.TURSO_DATABASE_URL || '').trim();
  const authToken = (env.TURSO_AUTH_TOKEN || '').trim();

  if (!url) {
    // Tránh lỗi 500 bằng cách trả về client dummy hoặc throw message rõ ràng
    throw new Error('Chưa cấu hình TURSO_DATABASE_URL trong Cloudflare Workers Environment Variables.');
  }

  return createClient({
    url: url.replace('libsql://', 'https://'),
    authToken: authToken || undefined,
  });
}
