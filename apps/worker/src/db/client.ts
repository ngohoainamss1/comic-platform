import type { Env } from '../types';

export interface D1ExecuteResult {
  rows: Record<string, unknown>[];
  lastInsertRowid?: number;
  rowsAffected?: number;
}

export interface D1ClientWrapper {
  execute(
    stmtOrSql: string | { sql: string; args?: unknown[] },
    maybeArgs?: unknown[]
  ): Promise<D1ExecuteResult>;
  batch(
    statements: Array<string | { sql: string; args?: unknown[] }>,
    _mode?: string
  ): Promise<D1ExecuteResult[]>;
}

export function getDb(env: Env): D1ClientWrapper {
  if (!env.DB) {
    throw new Error('Cloudflare D1 binding (env.DB) is not configured in wrangler.toml or environment.');
  }
  const d1 = env.DB;

  const prepareStatement = (
    stmtOrSql: string | { sql: string; args?: unknown[] },
    maybeArgs?: unknown[]
  ) => {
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
    return args.length > 0 ? stmt.bind(...args) : stmt;
  };

  return {
    async execute(stmtOrSql, maybeArgs) {
      const bound = prepareStatement(stmtOrSql, maybeArgs);
      const res = await bound.all();
      return {
        rows: (res.results || []) as Record<string, unknown>[],
        lastInsertRowid: res.meta?.last_row_id,
        rowsAffected: res.meta?.changes ?? 0,
      };
    },

    async batch(statements) {
      if (!statements.length) return [];
      const prepared = statements.map((s) => prepareStatement(s));
      const results = await d1.batch(prepared);
      return results.map((res) => ({
        rows: (res.results || []) as Record<string, unknown>[],
        lastInsertRowid: res.meta?.last_row_id,
        rowsAffected: res.meta?.changes ?? 0,
      }));
    },
  };
}
