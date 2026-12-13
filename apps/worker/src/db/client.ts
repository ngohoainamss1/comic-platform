import { createClient, type Client } from '@libsql/client/web';
import type { Env } from '../types';

export function getDb(env: Env): Client {
  const url = (env.TURSO_DATABASE_URL || 'file:comic.db').trim();
  return createClient({
    url,
  });
}
