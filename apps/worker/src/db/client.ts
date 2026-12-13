import { createClient, type Client } from '@libsql/client/web';
import type { Env } from '../types';

import { createClient, type Client } from '@libsql/client/web';
import type { Env } from '../types';

export function getDb(env: Env): Client {
  const url = (env.TURSO_DATABASE_URL || '').trim();
  const authToken = (env.TURSO_AUTH_TOKEN || '').trim();

  return createClient({
    url: url ? url.replace('libsql://', 'https://') : 'https://comic-db-ngohoainamss1.aws-ap-southeast-1.turso.io',
    authToken: authToken || 'eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJhIjoicnciLCJpYXQiOjE3OTUwMjUyTS...',
  });
}
