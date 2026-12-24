import type { Env } from '../types';
import { signImageUrl } from '../utils/crypto';

export interface BackupGenre {
  id: number;
  slug: string;
  name: string;
  description: string;
  comic_count: number;
}

export interface BackupChapterMeta {
  id: number;
  chapter_number: number;
  title: string;
  views?: number;
  created_at: string;
}

export interface BackupCatalogComic {
  id: number;
  slug: string;
  title: string;
  alt_titles: string;
  description: string;
  cover_file_id: string;
  cover_gh_path: string;
  status: string;
  is_featured: number;
  is_hidden?: number | boolean;
  views_day: number;
  views_week: number;
  views_month: number;
  views_total: number;
  likes_count: number;
  rating_avg: number;
  rating_count: number;
  updated_at: string;
  translator: string;
  doujinshi: string;
  characters: string;
  author: { id: number; slug: string; name: string } | null;
  translator_obj: { id: number; slug: string; name: string } | null;
  genre_slugs: string[];
  latest_chapter: number | null;
  latest_chapter_id: number | null;
  latest_chapters: BackupChapterMeta[];
}

export interface BackupComicDetail extends BackupCatalogComic {
  genres: Array<{ id: number; slug: string; name: string }>;
  chapters: BackupChapterMeta[];
}

export interface BackupChapterPages {
  id: number;
  comic_id: number;
  comic_slug: string;
  comic_title: string;
  chapter_number: number;
  title: string;
  pages_json: Array<[string, string, number, number, string]>;
}

export interface BackupSettingsPayload {
  settings: Record<string, string>;
  spotlights: Array<Record<string, unknown>>;
}

const _MEM_CACHE = new Map<string, { data: unknown; expiresAt: number }>();
const MEM_TTL_MS = 120_000;
const MEM_MAX_ENTRIES = 150;
// Bump this only when a destructive catalog reset must immediately invalidate all Edge snapshots.
const EDGE_CATALOG_CACHE_VERSION = '2026-12-20-chapters-v3';

export function isEdgeCatalogEnabled(env: Env): boolean {
  return Boolean(env.GH_BACKUP_REPO && env.GH_TOKEN && env.CATALOG_SOURCE !== 'd1');
}

export async function fetchBackupJson<T>(env: Env, repoPath: string): Promise<T | null> {
  if (!env.GH_BACKUP_REPO || !env.GH_TOKEN) return null;

  const cleanPath = repoPath.replace(/^\/+/, '');
  const memKey = `${EDGE_CATALOG_CACHE_VERSION}/${env.GH_BACKUP_REPO}/${cleanPath}`;
  const now = Date.now();
  const memHit = _MEM_CACHE.get(memKey);
  if (memHit && memHit.expiresAt > now) {
    return memHit.data as T;
  }

  const cache = (caches as unknown as { default?: Cache }).default;
  const cacheKey = new Request(`https://backup-cache.internal/${EDGE_CATALOG_CACHE_VERSION}/${env.GH_BACKUP_REPO}/${cleanPath}`, {
    method: 'GET',
  });

  if (cache) {
    try {
      const hit = await cache.match(cacheKey);
      if (hit) {
        const parsed = (await hit.json()) as T;
        if (_MEM_CACHE.size >= MEM_MAX_ENTRIES) {
          const oldestKey = _MEM_CACHE.keys().next().value;
          if (oldestKey) _MEM_CACHE.delete(oldestKey);
        }
        _MEM_CACHE.set(memKey, { data: parsed, expiresAt: now + MEM_TTL_MS });
        return parsed;
      }
    } catch {
      // Ignore cache read error
    }
  }

  const url = `https://api.github.com/repos/${env.GH_BACKUP_REPO}/contents/${cleanPath}`;
  const resp = await fetch(url, {
    headers: {
      Authorization: `Bearer ${env.GH_TOKEN}`,
      Accept: 'application/vnd.github.raw+json',
      'User-Agent': 'comic-platform-worker',
      'X-GitHub-Api-Version': '2022-11-28',
    },
  });

  if (!resp.ok) {
    return null;
  }

  const text = await resp.text();
  const parsed = JSON.parse(text) as T;

  if (_MEM_CACHE.size >= MEM_MAX_ENTRIES) {
    const oldestKey = _MEM_CACHE.keys().next().value;
    if (oldestKey) _MEM_CACHE.delete(oldestKey);
  }
  _MEM_CACHE.set(memKey, { data: parsed, expiresAt: now + MEM_TTL_MS });

  if (cache) {
    try {
      const cacheResp = new Response(text, {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
          'Cache-Control': 'public, max-age=300',
        },
      });
      await cache.put(cacheKey, cacheResp);
    } catch {
      // Ignore cache write error
    }
  }

  return parsed;
}

export async function fallbackGetSettings(env: Env): Promise<BackupSettingsPayload | null> {
  return await fetchBackupJson<BackupSettingsPayload>(env, 'db-backup/settings.json');
}

export async function fallbackGetGenres(env: Env): Promise<BackupGenre[] | null> {
  return await fetchBackupJson<BackupGenre[]>(env, 'db-backup/genres.json');
}

async function mapGenreSlugsToGenres(env: Env, genreSlugs: string[]): Promise<Array<{ id: number; slug: string; name: string }>> {
  if (!genreSlugs || genreSlugs.length === 0) return [];
  const allGenres = await fallbackGetGenres(env).catch(() => null);
  if (!allGenres) return [];
  const map = new Map<string, BackupGenre>();
  for (const g of allGenres) {
    map.set(g.slug, g);
  }
  const result: Array<{ id: number; slug: string; name: string }> = [];
  for (const slug of genreSlugs) {
    const found = map.get(slug);
    if (found) {
      result.push({ id: found.id, slug: found.slug, name: found.name });
    }
  }
  return result;
}

export async function fallbackGetComics(
  env: Env,
  params: {
    page: number;
    limit: number;
    q: string;
    sort: string;
    status: string;
    authorSlug: string;
    translatorSlug: string;
    character: string;
    doujinshi: string;
    featured: string;
    incSlugs: string[];
    excSlugs: string[];
  }
) {
  const isDefaultLatest =
    (!params.sort || params.sort === 'latest') &&
    !params.q &&
    !params.status &&
    !params.authorSlug &&
    !params.translatorSlug &&
    !params.character &&
    !params.doujinshi &&
    params.featured !== '1' &&
    params.incSlugs.length === 0 &&
    params.excSlugs.length === 0 &&
    (params.limit || 24) === 24 &&
    (params.page || 1) >= 1 &&
    (params.page || 1) <= 5;

  if (isDefaultLatest) {
    const p = params.page || 1;
    const precomputed = await fetchBackupJson<{ items: BackupCatalogComic[]; total: number }>(
      env,
      `db-backup/pages/latest_${p}.json`
    ).catch(() => null);
    if (precomputed && Array.isArray(precomputed.items)) {
      const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);
      const items = await Promise.all(
        precomputed.items.map(async (c) => ({
          id: c.id,
          slug: c.slug,
          title: c.title,
          description: c.description || '',
          cover_url: c.cover_file_id
            ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
            : '',
          status: c.status,
          is_featured: Number(c.is_featured || 0),
          views_day: Number(c.views_day || 0),
          views_week: Number(c.views_week || 0),
          views_month: Number(c.views_month || 0),
          views_total: Number(c.views_total || 0),
          rating_avg: Number(c.rating_avg || 5.0),
          latest_chapter: c.latest_chapter,
          latest_chapter_id: c.latest_chapter_id,
          latest_chapters: c.latest_chapters || [],
          doujinshi: c.doujinshi || '',
          characters: c.characters || '',
          updated_at: c.updated_at,
        }))
      );
      return {
        items,
        pagination: {
          page: p,
          limit: 24,
          total: precomputed.total,
          totalPages: Math.max(1, Math.ceil(precomputed.total / 24)),
        },
      };
    }
  }

  const needsAuthorOrTranslator = Boolean(params.authorSlug || params.translatorSlug);
  const catalog =
    (needsAuthorOrTranslator
      ? null
      : await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics_lite.json').catch(() => null)) ||
    (await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json'));
  if (!catalog) return null;

  const qLower = params.q.toLowerCase();
  const charLower = params.character.toLowerCase();
  const doujLower = params.doujinshi.toLowerCase();

  const filtered = catalog.filter((c) => {
    if (qLower) {
      const matchTitle = c.title.toLowerCase().includes(qLower) || c.alt_titles.toLowerCase().includes(qLower);
      if (!matchTitle) return false;
    }
    if ((params.status === 'ongoing' || params.status === 'completed') && c.status !== params.status) {
      return false;
    }
    if (params.featured === '1' && Number(c.is_featured || 0) !== 1) {
      return false;
    }
    if (params.authorSlug && c.author?.slug !== params.authorSlug) {
      return false;
    }
    if (params.translatorSlug && c.translator_obj?.slug !== params.translatorSlug) {
      return false;
    }
    if (charLower && !c.characters.split(',').some((s) => s.trim().toLowerCase() === charLower)) {
      return false;
    }
    if (doujLower && !c.doujinshi.split(',').some((s) => s.trim().toLowerCase() === doujLower)) {
      return false;
    }
    if (params.incSlugs.length > 0) {
      const set = new Set(c.genre_slugs || []);
      for (const s of params.incSlugs) {
        if (!set.has(s)) return false;
      }
    }
    if (params.excSlugs.length > 0) {
      const set = new Set(c.genre_slugs || []);
      for (const s of params.excSlugs) {
        if (set.has(s)) return false;
      }
    }
    return true;
  });

  filtered.sort((a, b) => {
    switch (params.sort) {
      case 'top-day':
        return (b.views_day - a.views_day) || b.updated_at.localeCompare(a.updated_at);
      case 'top-week':
        return (b.views_week - a.views_week) || b.updated_at.localeCompare(a.updated_at);
      case 'top-month':
        return (b.views_month - a.views_month) || b.updated_at.localeCompare(a.updated_at);
      case 'all-time':
        return (b.views_total - a.views_total) || b.updated_at.localeCompare(a.updated_at);
      case 'rating':
        return (b.rating_avg - a.rating_avg) || (b.views_total - a.views_total);
      default:
        return b.updated_at.localeCompare(a.updated_at);
    }
  });

  const total = filtered.length;
  const limit = Math.max(1, params.limit || 24);
  const totalPages = Math.max(1, Math.ceil(total / limit));
  const page = Math.max(1, Math.min(params.page || 1, totalPages));
  const offset = (page - 1) * limit;
  const slice = filtered.slice(offset, offset + limit);
  const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);

  const items = await Promise.all(
    slice.map(async (c) => ({
      id: c.id,
      slug: c.slug,
      title: c.title,
      description: c.description || '',
      cover_url: c.cover_file_id
        ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
        : '',
      status: c.status,
      is_featured: Number(c.is_featured || 0),
      views_day: Number(c.views_day || 0),
      views_week: Number(c.views_week || 0),
      views_month: Number(c.views_month || 0),
      views_total: Number(c.views_total || 0),
      rating_avg: Number(c.rating_avg || 5.0),
      latest_chapter: c.latest_chapter,
      latest_chapter_id: c.latest_chapter_id,
      latest_chapters: c.latest_chapters || [],
      doujinshi: c.doujinshi || '',
      characters: c.characters || '',
      updated_at: c.updated_at,
    }))
  );

  return {
    items,
    pagination: {
      page,
      limit,
      total,
      totalPages,
    },
  };
}

export async function fallbackGetComicBySlug(env: Env, slug: string) {
  let detail = await fetchBackupJson<BackupComicDetail>(env, `db-backup/comics/${slug}.json`).catch(() => null);
  if (!detail) {
    const catalog = await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json').catch(() => null);
    if (catalog) {
      const found = catalog.find((c) => c.slug === slug);
      if (found) {
        detail = {
          ...found,
          alt_titles: found.alt_titles || '',
          description: found.description || '',
          rating_count: 1,
          translator: '',
          doujinshi: found.doujinshi || '',
          characters: found.characters || '',
          likes_count: 0,
          genres: (found as any).genres && (found as any).genres.length > 0 ? (found as any).genres : await mapGenreSlugsToGenres(env, found.genre_slugs),
          chapters: (found as any).chapters && (found as any).chapters.length > 0 ? (found as any).chapters : found.latest_chapters || [],
        };
      }
    }
  }
  if (!detail) return null;

  if ((!detail.genres || detail.genres.length === 0) && detail.genre_slugs && detail.genre_slugs.length > 0) {
    detail.genres = await mapGenreSlugsToGenres(env, detail.genre_slugs);
  }

  const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);
  const coverUrl = detail.cover_file_id
    ? await signImageUrl(detail.cover_file_id, env.HMAC_SECRET_KEY, ttl, detail.cover_gh_path || '')
    : '';

  let sameAuthorComics: Record<string, unknown>[] = [];
  let sameTranslatorComics: Record<string, unknown>[] = [];
  let authorComicCount = detail.author ? 1 : 0;
  let translatorComicCount = detail.translator_obj ? 1 : 0;

  if (detail.author || detail.translator_obj) {
    const catalog = await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json');
    if (catalog) {
      if (detail.author) {
        const allAuthor = catalog.filter((c) => c.author?.id === detail.author?.id);
        authorComicCount = allAuthor.length;
        const rel = allAuthor
          .filter((c) => c.id !== detail.id)
          .slice(0, 8);
        sameAuthorComics = await Promise.all(
          rel.map(async (c) => ({
            id: c.id,
            slug: c.slug,
            title: c.title,
            cover_url: c.cover_file_id
              ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
              : '',
            status: c.status,
            views_day: c.views_day,
            views_week: c.views_week,
            views_month: c.views_month,
            views_total: c.views_total,
            rating_avg: c.rating_avg,
            latest_chapter: c.latest_chapter,
            latest_chapter_id: c.latest_chapter_id,
            updated_at: c.updated_at,
          }))
        );
      }
      if (detail.translator_obj) {
        const allTrans = catalog.filter((c) => c.translator_obj?.id === detail.translator_obj?.id);
        translatorComicCount = allTrans.length;
        const rel = allTrans
          .filter((c) => c.id !== detail.id)
          .slice(0, 8);
        sameTranslatorComics = await Promise.all(
          rel.map(async (c) => ({
            id: c.id,
            slug: c.slug,
            title: c.title,
            cover_url: c.cover_file_id
              ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
              : '',
            status: c.status,
            views_day: c.views_day,
            views_week: c.views_week,
            views_month: c.views_month,
            views_total: c.views_total,
            rating_avg: c.rating_avg,
            latest_chapter: c.latest_chapter,
            latest_chapter_id: c.latest_chapter_id,
            updated_at: c.updated_at,
          }))
        );
      }
    }
  }

  return {
    id: detail.id,
    slug: detail.slug,
    title: detail.title,
    alt_titles: detail.alt_titles || '',
    description: detail.description || '',
    cover_url: coverUrl,
    status: detail.status,
    translator: detail.translator || '',
    doujinshi: detail.doujinshi || '',
    characters: detail.characters || '',
    likes_count: Number(detail.likes_count || 0),
    views_total: Number(detail.views_total || 0),
    rating_avg: Number(detail.rating_avg || 5.0),
    rating_count: Number(detail.rating_count || 1),
    updated_at: detail.updated_at,
    author: detail.author || null,
    author_comic_count: authorComicCount,
    same_author_comics: sameAuthorComics,
    translator_obj: detail.translator_obj || null,
    translator_comic_count: translatorComicCount,
    same_translator_comics: sameTranslatorComics,
    genres: detail.genres || [],
    chapters: detail.chapters || [],
  };
}

export async function fallbackGetChapterPages(env: Env, chapterId: number) {
  let ch: BackupChapterPages | null = await fetchBackupJson<BackupChapterPages>(env, `db-backup/chapters/${chapterId}.json`).catch(() => null);
  if (!ch) {
    const chaptersMap = await fetchBackupJson<Record<string, BackupChapterPages>>(env, 'db-backup/chapters.json').catch(() => null);
    if (chaptersMap && chaptersMap[String(chapterId)]) {
      ch = chaptersMap[String(chapterId)];
    }
  }
  if (!ch) {
    const catalog = await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json').catch(() => null);
    if (catalog) {
      for (const c of catalog) {
        if (c.chapters) {
          const foundCh = c.chapters.find((x: any) => Number(x.id) === chapterId);
          if (foundCh) {
            ch = {
              id: foundCh.id,
              comic_id: c.id,
              comic_slug: c.slug,
              comic_title: c.title,
              chapter_number: foundCh.chapter_number,
              title: foundCh.title || '',
              pages_json: [],
            };
            break;
          }
        }
      }
    }
  }
  if (!ch) return null;

  const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);
  const pages = await Promise.all(
    (ch.pages_json || []).map(async (item, idx) => {
      const fmt = String(item[4] || 'avif');
      return {
        index: idx,
        url: await signImageUrl(String(item[0] || ''), env.HMAC_SECRET_KEY, ttl, String(item[1] || ''), fmt),
        width: Number(item[2] || 1080),
        height: Number(item[3] || 1400),
        format: fmt,
      };
    })
  );

  const comicDetail = await fallbackGetComicBySlug(env, ch.comic_slug);
  const catalog = await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json');

  const allChapters = [...(comicDetail?.chapters || [])]
    .sort((a, b) => a.chapter_number - b.chapter_number)
    .map((x) => ({ id: x.id, chapter_number: x.chapter_number, title: x.title }));

  const currentIdx = allChapters.findIndex((x) => Number(x.id) === chapterId);
  const prevChapter = currentIdx > 0 ? allChapters[currentIdx - 1] : null;
  const nextChapter = currentIdx >= 0 && currentIdx < allChapters.length - 1 ? allChapters[currentIdx + 1] : null;

  const recommendedComics = catalog
    ? await Promise.all(
        catalog
          .filter((c) => c.id !== ch.comic_id)
          .sort((a, b) => (b.views_week - a.views_week) || (b.id - a.id))
          .slice(0, 6)
          .map(async (c) => ({
            id: c.id,
            slug: c.slug,
            title: c.title,
            cover_url: c.cover_file_id
              ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
              : '',
            status: c.status,
            views_total: c.views_total,
            rating_avg: c.rating_avg,
            updated_at: c.updated_at,
          }))
      )
    : [];

  return {
    chapter: {
      id: ch.id,
      comic_id: ch.comic_id,
      chapter_number: ch.chapter_number,
      title: ch.title || '',
      comic_slug: ch.comic_slug,
      comic_title: ch.comic_title,
    },
    prev_chapter: prevChapter,
    next_chapter: nextChapter,
    pages,
    all_chapters: allChapters,
    recommended_comics: recommendedComics,
  };
}

export async function fallbackGetLeaderboard(
  env: Env,
  category: string,
  period: string,
  page: number
) {
  const isDefaultLatest =
    (!params.sort || params.sort === 'latest') &&
    !params.q &&
    !params.status &&
    !params.authorSlug &&
    !params.translatorSlug &&
    !params.character &&
    !params.doujinshi &&
    params.featured !== '1' &&
    params.incSlugs.length === 0 &&
    params.excSlugs.length === 0 &&
    (params.limit || 24) === 24 &&
    (params.page || 1) >= 1 &&
    (params.page || 1) <= 5;

  if (isDefaultLatest) {
    const p = params.page || 1;
    const precomputed = await fetchBackupJson<{ items: BackupCatalogComic[]; total: number }>(
      env,
      `db-backup/pages/latest_${p}.json`
    ).catch(() => null);
    if (precomputed && Array.isArray(precomputed.items)) {
      const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);
      const items = await Promise.all(
        precomputed.items.map(async (c) => ({
          id: c.id,
          slug: c.slug,
          title: c.title,
          description: c.description || '',
          cover_url: c.cover_file_id
            ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
            : '',
          status: c.status,
          is_featured: Number(c.is_featured || 0),
          views_day: Number(c.views_day || 0),
          views_week: Number(c.views_week || 0),
          views_month: Number(c.views_month || 0),
          views_total: Number(c.views_total || 0),
          rating_avg: Number(c.rating_avg || 5.0),
          latest_chapter: c.latest_chapter,
          latest_chapter_id: c.latest_chapter_id,
          latest_chapters: c.latest_chapters || [],
          doujinshi: c.doujinshi || '',
          characters: c.characters || '',
          updated_at: c.updated_at,
        }))
      );
      return {
        items,
        pagination: {
          page: p,
          limit: 24,
          total: precomputed.total,
          totalPages: Math.max(1, Math.ceil(precomputed.total / 24)),
        },
      };
    }
  }

  const needsAuthorOrTranslator = Boolean(params.authorSlug || params.translatorSlug);
  const catalog =
    (needsAuthorOrTranslator
      ? null
      : await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics_lite.json').catch(() => null)) ||
    (await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json'));
  if (!catalog) return null;

  const limit = 30;
  const offset = (page - 1) * limit;
  const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);

  const pickViews = (c: BackupCatalogComic) => {
    if (period === 'weekly') return Number(c.views_week || 0);
    if (period === 'monthly') return Number(c.views_month || 0);
    if (period === 'all-time') return Number(c.views_total || 0);
    return Number(c.views_day || 0);
  };

  if (category === 'manga' || category === 'waifu') {
    const sorted = [...catalog].sort(
      (a, b) => (pickViews(b) - pickViews(a)) || (b.likes_count - a.likes_count) || b.updated_at.localeCompare(a.updated_at)
    );
    const total = sorted.length;
    const slice = sorted.slice(offset, offset + limit);
    const items = await Promise.all(
      slice.map(async (c) => ({
        id: c.id,
        slug: c.slug,
        title: c.title,
        cover_url: c.cover_file_id
          ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
          : '',
        views: pickViews(c),
        likes_count: Number(c.likes_count || 0),
        status: c.status,
        latest_chapter: c.latest_chapter,
        latest_chapter_id: c.latest_chapter_id,
      }))
    );
    return {
      category,
      period,
      items,
      pagination: { page, limit, total, totalPages: Math.ceil(total / limit), startRank: offset + 1 },
    };
  }

  if (category === 'artists' || category === 'translator') {
    const isAuthor = category === 'artists';
    const map = new Map<
      number,
      {
        id: number;
        slug: string;
        name: string;
        views: number;
        likes_count: number;
        comic_count: number;
        top_views: number;
        cover_file_id: string;
        cover_gh_path: string;
      }
    >();

    for (const c of catalog) {
      const entity = isAuthor ? c.author : c.translator_obj;
      if (!entity) continue;
      const v = pickViews(c);
      const cur = map.get(entity.id) || {
        id: entity.id,
        slug: entity.slug,
        name: entity.name,
        views: 0,
        likes_count: 0,
        comic_count: 0,
        top_views: -1,
        cover_file_id: '',
        cover_gh_path: '',
      };
      cur.views += v;
      cur.likes_count += Number(c.likes_count || 0);
      cur.comic_count += 1;
      if (v > cur.top_views && c.cover_file_id) {
        cur.top_views = v;
        cur.cover_file_id = c.cover_file_id;
        cur.cover_gh_path = c.cover_gh_path || '';
      }
      map.set(entity.id, cur);
    }

    const sorted = Array.from(map.values())
      .sort((a, b) => (b.views - a.views) || (b.likes_count - a.likes_count))
      .slice(offset, offset + limit);

    const items = await Promise.all(
      sorted.map(async (e) => ({
        id: e.id,
        slug: e.slug,
        name: e.name,
        views: e.views,
        likes_count: e.likes_count,
        comic_count: e.comic_count,
        cover_url: e.cover_file_id
          ? await signImageUrl(e.cover_file_id, env.HMAC_SECRET_KEY, ttl, e.cover_gh_path)
          : '',
      }))
    );

    return {
      category,
      period,
      items,
      pagination: { page, limit, total: items.length, totalPages: 1, startRank: offset + 1 },
    };
  }

  return {
    category,
    period,
    items: [],
    pagination: { page: 1, limit: 30, total: 0, totalPages: 1, startRank: 1 },
  };
}

export async function fallbackGetAdminStats(env: Env) {
  const isDefaultLatest =
    (!params.sort || params.sort === 'latest') &&
    !params.q &&
    !params.status &&
    !params.authorSlug &&
    !params.translatorSlug &&
    !params.character &&
    !params.doujinshi &&
    params.featured !== '1' &&
    params.incSlugs.length === 0 &&
    params.excSlugs.length === 0 &&
    (params.limit || 24) === 24 &&
    (params.page || 1) >= 1 &&
    (params.page || 1) <= 5;

  if (isDefaultLatest) {
    const p = params.page || 1;
    const precomputed = await fetchBackupJson<{ items: BackupCatalogComic[]; total: number }>(
      env,
      `db-backup/pages/latest_${p}.json`
    ).catch(() => null);
    if (precomputed && Array.isArray(precomputed.items)) {
      const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);
      const items = await Promise.all(
        precomputed.items.map(async (c) => ({
          id: c.id,
          slug: c.slug,
          title: c.title,
          description: c.description || '',
          cover_url: c.cover_file_id
            ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
            : '',
          status: c.status,
          is_featured: Number(c.is_featured || 0),
          views_day: Number(c.views_day || 0),
          views_week: Number(c.views_week || 0),
          views_month: Number(c.views_month || 0),
          views_total: Number(c.views_total || 0),
          rating_avg: Number(c.rating_avg || 5.0),
          latest_chapter: c.latest_chapter,
          latest_chapter_id: c.latest_chapter_id,
          latest_chapters: c.latest_chapters || [],
          doujinshi: c.doujinshi || '',
          characters: c.characters || '',
          updated_at: c.updated_at,
        }))
      );
      return {
        items,
        pagination: {
          page: p,
          limit: 24,
          total: precomputed.total,
          totalPages: Math.max(1, Math.ceil(precomputed.total / 24)),
        },
      };
    }
  }

  const needsAuthorOrTranslator = Boolean(params.authorSlug || params.translatorSlug);
  const catalog =
    (needsAuthorOrTranslator
      ? null
      : await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics_lite.json').catch(() => null)) ||
    (await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json'));
  if (!catalog) return null;

  let viewsDay = 0;
  let viewsWeek = 0;
  let viewsMonth = 0;
  let viewsTotal = 0;
  let hiddenCount = 0;
  let featuredCount = 0;
  let chaptersTotal = 0;

  for (const c of catalog) {
    viewsDay += Number(c.views_day || 0);
    viewsWeek += Number(c.views_week || 0);
    viewsMonth += Number(c.views_month || 0);
    viewsTotal += Number(c.views_total || 0);
    if (c.is_hidden) hiddenCount++;
    if (c.is_featured) featuredCount++;
    if (c.latest_chapter && Number.isFinite(Number(c.latest_chapter))) {
      chaptersTotal += Math.max(0, Math.round(Number(c.latest_chapter)));
    }
  }

  const recentComics = [...catalog]
    .sort((a, b) => String(b.updated_at || '').localeCompare(String(a.updated_at || '')))
    .slice(0, 8)
    .map((c) => ({
      id: c.id,
      slug: c.slug,
      title: c.title,
      views_day: Number(c.views_day || 0),
      views_total: Number(c.views_total || 0),
      updated_at: c.updated_at,
    }));

  return {
    comics_total: catalog.length,
    comics_hidden: hiddenCount,
    comics_featured: featuredCount,
    chapters_total: chaptersTotal,
    pages_total: 0,
    views_day: viewsDay,
    views_week: viewsWeek,
    views_month: viewsMonth,
    views_total: viewsTotal,
    jobs_pending: 0,
    jobs_failed: 0,
    jobs_published: catalog.length,
    open_reports: 0,
    active_watchlists: catalog.length,
    sources_total: 1,
    sources_active: 1,
    recent_comics: recentComics,
  };
}

export async function fallbackGetAdminComics(
  env: Env,
  params: { page: number; limit: number; q: string; filter: string }
) {
  const isDefaultLatest =
    (!params.sort || params.sort === 'latest') &&
    !params.q &&
    !params.status &&
    !params.authorSlug &&
    !params.translatorSlug &&
    !params.character &&
    !params.doujinshi &&
    params.featured !== '1' &&
    params.incSlugs.length === 0 &&
    params.excSlugs.length === 0 &&
    (params.limit || 24) === 24 &&
    (params.page || 1) >= 1 &&
    (params.page || 1) <= 5;

  if (isDefaultLatest) {
    const p = params.page || 1;
    const precomputed = await fetchBackupJson<{ items: BackupCatalogComic[]; total: number }>(
      env,
      `db-backup/pages/latest_${p}.json`
    ).catch(() => null);
    if (precomputed && Array.isArray(precomputed.items)) {
      const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);
      const items = await Promise.all(
        precomputed.items.map(async (c) => ({
          id: c.id,
          slug: c.slug,
          title: c.title,
          description: c.description || '',
          cover_url: c.cover_file_id
            ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
            : '',
          status: c.status,
          is_featured: Number(c.is_featured || 0),
          views_day: Number(c.views_day || 0),
          views_week: Number(c.views_week || 0),
          views_month: Number(c.views_month || 0),
          views_total: Number(c.views_total || 0),
          rating_avg: Number(c.rating_avg || 5.0),
          latest_chapter: c.latest_chapter,
          latest_chapter_id: c.latest_chapter_id,
          latest_chapters: c.latest_chapters || [],
          doujinshi: c.doujinshi || '',
          characters: c.characters || '',
          updated_at: c.updated_at,
        }))
      );
      return {
        items,
        pagination: {
          page: p,
          limit: 24,
          total: precomputed.total,
          totalPages: Math.max(1, Math.ceil(precomputed.total / 24)),
        },
      };
    }
  }

  const needsAuthorOrTranslator = Boolean(params.authorSlug || params.translatorSlug);
  const catalog =
    (needsAuthorOrTranslator
      ? null
      : await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics_lite.json').catch(() => null)) ||
    (await fetchBackupJson<BackupCatalogComic[]>(env, 'db-backup/comics.json'));
  if (!catalog) return null;

  const qLower = params.q.trim().toLowerCase();
  const filtered = catalog.filter((c) => {
    if (params.filter === 'hidden' && !c.is_hidden) return false;
    if (params.filter === 'featured' && !c.is_featured) return false;
    if (params.filter === 'ongoing' && c.status !== 'ongoing') return false;
    if (params.filter === 'completed' && c.status !== 'completed') return false;
    if (qLower) {
      const hit =
        c.title.toLowerCase().includes(qLower) ||
        c.slug.toLowerCase().includes(qLower) ||
        (c.author?.name || '').toLowerCase().includes(qLower);
      if (!hit) return false;
    }
    return true;
  });

  filtered.sort((a, b) => String(b.updated_at || '').localeCompare(String(a.updated_at || '')));

  const total = filtered.length;
  const totalPages = Math.max(1, Math.ceil(total / params.limit));
  const offset = (params.page - 1) * params.limit;
  const pageItems = filtered.slice(offset, offset + params.limit);
  const ttl = Number(env.IMAGE_TOKEN_TTL_SECONDS || 900);

  const items = await Promise.all(
    pageItems.map(async (c) => ({
      id: c.id,
      slug: c.slug,
      title: c.title,
      cover_url: c.cover_file_id
        ? await signImageUrl(c.cover_file_id, env.HMAC_SECRET_KEY, ttl, c.cover_gh_path || '')
        : '',
      status: c.status,
      is_hidden: c.is_hidden ? 1 : 0,
      is_featured: c.is_featured ? 1 : 0,
      views_day: Number(c.views_day || 0),
      views_total: Number(c.views_total || 0),
      rating_avg: Number(c.rating_avg || 5.0),
      chapter_count: c.latest_chapter ? Math.max(1, Math.round(Number(c.latest_chapter))) : 0,
      updated_at: c.updated_at,
    }))
  );

  return {
    items,
    pagination: { page: params.page, limit: params.limit, total, totalPages },
  };
}
