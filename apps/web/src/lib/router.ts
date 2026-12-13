export type LeaderboardCategory = 'manga' | 'artists' | 'translator' | 'member' | 'waifu';
export type LeaderboardPeriod = 'daily' | 'weekly' | 'monthly' | 'all-time';
export type ViewMode = 'home' | 'browse' | 'ranking' | 'library' | 'detail' | 'reader' | 'admin' | 'summon' | 'profile' | 'genres-directory' | 'leaderboard' | 'advanced-search';
export type ModalType = 'filter' | 'backup' | null;

export interface RouteState {
  view: ViewMode;
  slug?: string;
  chapterId?: number;
  chapterNumber?: number;
  libraryTab?: 'bookmarks' | 'history';
  q?: string;
  sort?: string;
  status?: string;
  author?: string;
  translator?: string;
  character?: string;
  doujinshi?: string;
  inc?: string[];
  exc?: string[];
  page?: number;
  leaderboardCategory?: LeaderboardCategory;
  leaderboardPeriod?: LeaderboardPeriod;
}

export function parseRouteFromLocation(loc: Location = window.location): RouteState {
  const path = loc.pathname;
  const searchParams = new URLSearchParams(loc.search);

  if (path === '/genres' || path === '/the-loai') {
    return { view: 'genres-directory' };
  }

  if (path === '/admin' || loc.hash === '#/admin') {
    return { view: 'admin' };
  }

  if (path === '/waifu/summon' || path === '/summon') {
    return { view: 'summon' };
  }

  if (path === '/leaderboard' || path.startsWith('/leaderboard/')) {
    const parts = path.replace('/leaderboard', '').replace(/^\//, '').split('/');
    const cat = parts[0] as LeaderboardCategory;
    const category: LeaderboardCategory = ['manga', 'artists', 'translator', 'member', 'waifu'].includes(cat) ? cat : 'manga';
    const periodParam = searchParams.get('period') as LeaderboardPeriod;
    const period: LeaderboardPeriod = ['daily', 'weekly', 'monthly', 'all-time'].includes(periodParam) ? periodParam : 'daily';
    const pageStr = searchParams.get('page');
    const pageNum = pageStr ? Number(pageStr) : 1;
    const page = Number.isFinite(pageNum) && pageNum > 1 ? pageNum : undefined;

    return {
      view: 'leaderboard',
      leaderboardCategory: category,
      leaderboardPeriod: period,
      page,
    };
  }

  if (path.startsWith('/profile')) {
    return { view: 'profile' };
  }

  if (path.startsWith('/translators/')) {
    const translator = decodeURIComponent(path.replace('/translators/', '').replace(/\/$/, ''));
    const pageStr = searchParams.get('page');
    const page = pageStr ? Number(pageStr) : undefined;
    return {
      view: 'browse',
      translator,
      page: Number.isFinite(page) && page! > 1 ? page : undefined,
    };
  }

  if (path.startsWith('/characters/')) {
    const character = decodeURIComponent(path.replace('/characters/', '').replace(/\/$/, ''));
    const pageStr = searchParams.get('page');
    const page = pageStr ? Number(pageStr) : undefined;
    return {
      view: 'browse',
      character,
      page: Number.isFinite(page) && page! > 1 ? page : undefined,
    };
  }

  if (path.startsWith('/comic/') || path.startsWith('/manga/')) {
    const slug = decodeURIComponent(path.replace(/^\/(comic|manga)\//, '').replace(/\/$/, ''));
    return { view: 'detail', slug: slug || undefined };
  }

  if (path.startsWith('/genre/')) {
    const genreSlug = decodeURIComponent(path.replace('/genre/', '').replace(/\/$/, ''));
    return { view: 'browse', inc: genreSlug ? [genreSlug] : undefined };
  }

  if (path.startsWith('/doujinshi/')) {
    const doujinshi = decodeURIComponent(path.replace('/doujinshi/', '').replace(/\/$/, ''));
    const pageStr = searchParams.get('page');
    const page = pageStr ? Number(pageStr) : undefined;
    return {
      view: 'browse',
      doujinshi,
      page: Number.isFinite(page) && page! > 1 ? page : undefined,
    };
  }

  if (path.startsWith('/read/')) {
    const rest = path.replace('/read/', '').replace(/\/$/, '');
    const parts = rest.split('/').filter(Boolean);
    if (parts.length >= 2) {
      const slug = decodeURIComponent(parts[0]);
      const lastPart = parts[parts.length - 1];
      const idMatch = lastPart.match(/(\d+)$/);
      const chapterId = idMatch ? Number(idMatch[1]) : NaN;
      return {
        view: 'reader',
        slug,
        chapterId: Number.isFinite(chapterId) && chapterId > 0 ? chapterId : undefined,
      };
    }
    const chapterId = Number(rest);
    return { view: 'reader', chapterId: Number.isFinite(chapterId) && chapterId > 0 ? chapterId : undefined };
  }

  if (path === '/search/advanced') {
    return { view: 'advanced-search' };
  }

  if (path === '/browse' || path === '/search' || path === '/catalog') {
    const q = searchParams.get('q') || undefined;
    const sort = searchParams.get('sort') || undefined;
    const status = searchParams.get('status') || undefined;
    const author = searchParams.get('author') || undefined;
    const incRaw = searchParams.get('inc');
    const excRaw = searchParams.get('exc');
    const pageStr = searchParams.get('page');
    const page = pageStr ? Number(pageStr) : undefined;

    return {
      view: 'browse',
      q,
      sort,
      status,
      author,
      inc: incRaw ? incRaw.split(',').filter(Boolean) : undefined,
      exc: excRaw ? excRaw.split(',').filter(Boolean) : undefined,
      page: Number.isFinite(page) && page! > 1 ? page : undefined,
    };
  }

  if (path === '/ranking') {
    const sort = searchParams.get('sort') || undefined;
    const pageStr = searchParams.get('page');
    const page = pageStr ? Number(pageStr) : undefined;
    return {
      view: 'ranking',
      sort,
      page: Number.isFinite(page) && page! > 1 ? page : undefined,
    };
  }

  if (path === '/library') {
    const tab = searchParams.get('tab');
    return {
      view: 'library',
      libraryTab: tab === 'history' ? 'history' : 'bookmarks',
    };
  }

  return { view: 'home' };
}

export function buildUrlFromRoute(route: RouteState): string {
  const params = new URLSearchParams();

  switch (route.view) {
    case 'genres-directory':
      return '/genres';
    case 'advanced-search':
      return '/search/advanced';
    case 'admin':
      return '/admin';
    case 'summon':
      return '/waifu/summon';
    case 'profile':
      return '/profile';
    case 'detail':
      return route.slug ? `/comic/${encodeURIComponent(route.slug)}` : '/';
    case 'reader':
      if (!route.chapterId) return '/';
      if (route.slug && route.chapterNumber !== undefined) {
        return `/read/${encodeURIComponent(route.slug)}/chap-${route.chapterNumber}-${route.chapterId}`;
      }
      return `/read/${route.chapterId}`;
    case 'browse': {
      if (route.character) return `/characters/${encodeURIComponent(route.character)}`;
      if (route.doujinshi) return `/doujinshi/${encodeURIComponent(route.doujinshi)}`;
      if (route.translator) return `/translators/${encodeURIComponent(route.translator)}`;
      if (route.q) params.set('q', route.q);
      if (route.sort && route.sort !== 'latest') params.set('sort', route.sort);
      if (route.status && route.status !== 'all') params.set('status', route.status);
      if (route.author) params.set('author', route.author);
      if (route.inc && route.inc.length > 0) params.set('inc', route.inc.join(','));
      if (route.exc && route.exc.length > 0) params.set('exc', route.exc.join(','));
      if (route.page && route.page > 1) params.set('page', String(route.page));
      const qs = params.toString();
      return qs ? `/browse?${qs}` : '/browse';
    }
    case 'leaderboard': {
      const cat = route.leaderboardCategory || 'manga';
      const period = route.leaderboardPeriod || 'daily';
      if (period !== 'daily') params.set('period', period);
      if (route.page && route.page > 1) params.set('page', String(route.page));
      const qs = params.toString();
      return qs ? `/leaderboard/${cat}?${qs}` : `/leaderboard/${cat}`;
    }
    case 'library': {
      if (route.libraryTab && route.libraryTab !== 'bookmarks') params.set('tab', route.libraryTab);
      const qs = params.toString();
      return qs ? `/library?${qs}` : '/library';
    }
    case 'home':
    default:
      return '/';
  }
}

export function pushRoute(route: RouteState, extraState?: Record<string, unknown>) {
  const url = buildUrlFromRoute(route);
  const currentUrl = window.location.pathname + window.location.search;
  if (url !== currentUrl) {
    window.history.pushState({ route, ...(extraState || {}), fromApp: true }, '', url);
  } else {
    window.history.replaceState({ route, ...(extraState || {}), fromApp: true }, '', url);
  }
}

export function replaceRoute(route: RouteState, extraState?: Record<string, unknown>) {
  const url = buildUrlFromRoute(route);
  window.history.replaceState({ route, ...(extraState || {}), fromApp: true }, '', url);
}

export function pushModalState(modal: 'filter' | 'backup') {
  const currentState = (window.history.state as Record<string, unknown>) || {};
  window.history.pushState({ ...currentState, modal, fromApp: true }, '', window.location.href);
}
