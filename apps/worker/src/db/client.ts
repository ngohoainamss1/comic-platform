import { createClient, type Client } from '@libsql/client/web';
import type { Env } from '../types';

export function getDb(env: Env): Client {
  const url = (env.TURSO_DATABASE_URL || '').trim();
  const authToken = (env.TURSO_AUTH_TOKEN || '').trim();

  if (!url) {
    throw new Error('Thiếu cấu hình TURSO_DATABASE_URL.');
  }

  return createClient({
    url: url.replace('libsql://', 'https://'),
    authToken: authToken || undefined,
  });
}
