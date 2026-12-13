import type { Env } from '../types';

export interface D1ClientWrapper {
  execute(stmtOrSql: string | { sql: string; args?: unknown[] }, maybeArgs?: unknown[]): Promise<{ rows: Record<string, unknown>[] }>;
}

export function getDb(env: Env): any {
  if (!env.DB) {
    throw new Error('Cloudflare D1 binding (env.DB) is not configured in wrangler.toml or environment.');
  }
  const d1 = env.DB;
  return {
    async execute(stmtOrSql, maybeArgs) {
      let sql = '';
      let args: unknown[] = [];
      if (typeof stmtOrSql === 'string') {
        sql = stmtOrSql;
        args = maybeArgs || [];
      } else {
        sql = stmtOrSql.sql;
        args = stmtOrSql.args || [];
      }
      const stmt = d1.prepare(sql);
      const bound = args.length > 0 ? stmt.bind(...args) : stmt;
      const res = await bound.all();
      return {
        rows: (res.results || []) as Record<string, unknown>[],
      };
    },
  };
}
