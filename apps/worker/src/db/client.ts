import { createClient, type Client } from '@libsql/client/web';
import type { Env } from '../types';

export function getDb(env: Env): Client {
  const url = (env.TURSO_DATABASE_URL || 'file:comic.db').trim();
  const authToken = (env.TURSO_AUTH_TOKEN || '').trim();

  return createClient({
    url,
    authToken: authToken || undefined,
  });
}
