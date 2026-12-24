import { pickWeightedCampaign } from '../lib/spotlight';
import { getSpotlightGoUrl } from '../lib/api';
import type { SpotlightCampaign } from '../lib/api';
import React, { useEffect, useRef, useState } from 'react';
import {
  ArrowLeft,
  ArrowUp,
  ArrowDown,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  Columns,
  Flag,
  Flame,
  Pause,
  Play,
  ScrollText,
  Settings,
  Check,
  X,
} from 'lucide-react';
import {
  type ChapterPagesPayload,
  type PageItem,
  type UserProfile,
  resolveAssetUrl,
  submitReport,
} from '../lib/api';
import { streamDecodeVpack } from '../lib/vpack';
import { CommentSection } from './CommentSection';

interface ReaderViewProps {
  data: ChapterPagesPayload;
  onBack: () => void;
  onOpenChapter: (chapterId: number) => void;
  onOpenComic?: (slug: string) => void;
  onProgress?: (pageIndex: number, totalPages: number) => void;
  currentUser: UserProfile | null;
  onRequireAuth: () => void;
  spotlights?: SpotlightCampaign[];
  onTriggerAffiliate?: () => void;
}

const ReaderImage: React.FC<{
  src: string;
  alt: string;
  loading?: 'eager' | 'lazy';
  className?: string;
  dataPageIdx?: number;
}> = ({ src, alt, loading = 'lazy', className = '', dataPageIdx }) => {
  const [retryCount, setRetryCount] = useState(0);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setRetryCount(0);
    setFailed(false);
  }, [src]);

  const effectiveSrc = retryCount > 0 ? `${src}${src.includes('?') ? '&' : '?'}r=${retryCount}` : src;

  if (failed) {
    return (
      <div
        data-page-idx={dataPageIdx}
        className="w-full min-h-[260px] bg-zinc-900/80 border border-white/10 rounded-lg flex flex-col items-center justify-center gap-3 p-6 text-center my-1"
      >
        <p className="text-xs text-zinc-400">Không tải được {alt}. Có thể do mạng chậm.</p>
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            setFailed(false);
            setRetryCount((c) => c + 1);
          }}
          className="px-4 py-2 rounded-xl bg-lav-500 hover:bg-lav-400 text-white text-xs font-bold transition cursor-pointer"
        >
          Tải lại ảnh
        </button>
      </div>
    );
  }

  return (
    <img
      data-page-idx={dataPageIdx}
      src={effectiveSrc}
      alt={alt}
      loading={loading}
      decoding="async"
      onError={() => {
        if (retryCount < 1) {
          setRetryCount((c) => c + 1);
        } else {
          setFailed(true);
        }
      }}
      className={className}
    />
  );
};

type ReadTheme = 'oled' | 'dim' | 'warm';

const THEME_BG: Record<ReadTheme, string> = {
  oled: 'bg-[#050507] text-zinc-100',
  dim: 'bg-[#14151a] text-zinc-100',
  warm: 'bg-[#1b1814] text-amber-50',
};

export const ReaderView: React.FC<ReaderViewProps> = ({
  data,
  onBack,
  onOpenChapter,
  onOpenComic,
  onProgress,
  currentUser,
  onRequireAuth,
  spotlights,
  onTriggerAffiliate,
}) => {
  const hasVpack = React.useMemo(
    () => data.pages.some((p) => p.format === 'vpack'),
    [data.pages]
  );
  const [vpackPages, setVpackPages] = useState<PageItem[]>([]);
  const [vpackLoading, setVpackLoading] = useState<boolean>(false);
  const [vpackError, setVpackError] = useState<string>('');
  const [vpackRetrySeed, setVpackRetrySeed] = useState<number>(0);

  const [imgServer, setImgServer] = useState<'auto' | 'backup'>(() =>
    localStorage.getItem('vr_reader_srv') === 'backup' ? 'backup' : 'auto'
  );

  useEffect(() => {
    if (!hasVpack) {
      setVpackPages([]);
      setVpackLoading(false);
      setVpackError('');
      return;
    }

    const ac = new AbortController();
    const createdUrls: string[] = [];
    setVpackPages([]);
    setVpackLoading(true);
    setVpackError('');

    (async () => {
      try {
        let nextIndex = 0;
        for (const p of data.pages) {
          if (ac.signal.aborted) return;
          if (p.format === 'vpack') {
            const baseUrl = resolveAssetUrl(p.url);
            const finalUrl =
              imgServer === 'backup'
                ? `${baseUrl}${baseUrl.includes('?') ? '&' : '?'}srv=backup`
                : baseUrl;
            const decodedCount = await streamDecodeVpack(
              finalUrl,
              (page) => {
                if (ac.signal.aborted) {
                  URL.revokeObjectURL(page.url);
                  return;
                }
                createdUrls.push(page.url);
                setVpackPages((prev) => [...prev, page]);
              },
              nextIndex,
              ac.signal
            );
            nextIndex += decodedCount;
          } else {
            const directPage: PageItem = { ...p, index: nextIndex };
            nextIndex += 1;
            setVpackPages((prev) => [...prev, directPage]);
          }
        }
      } catch (err) {
        if (!ac.signal.aborted) {
          setVpackError((err as Error).message || 'Không thể tải gói ảnh chương.');
        }
      } finally {
        if (!ac.signal.aborted) {
          setVpackLoading(false);
        }
      }
    })();

    return () => {
      ac.abort();
      for (const u of createdUrls) {
        try {
          URL.revokeObjectURL(u);
        } catch {}
      }
    };
  }, [data.chapter.id, data.pages, hasVpack, imgServer, vpackRetrySeed]);

  const effectivePages = hasVpack ? vpackPages : data.pages;
  const totalPages = effectivePages.length;

  const endCampaign = React.useMemo(
    () => pickWeightedCampaign(spotlights || [], 'reader_end'),
    [spotlights, data.chapter.id]
  );

  const isWebtoonStrip = React.useMemo(() => {
    if (totalPages === 0) return true;
    const tallCount = effectivePages.filter((p) => p.width > 0 && p.height / p.width >= 1.8).length;
    return tallCount >= Math.ceil(totalPages * 0.4);
  }, [effectivePages, totalPages]);

  const [readMode, setReadMode] = useState<'vertical' | 'horizontal'>('vertical');
  const [currentPageIdx, setCurrentPageIdx] = useState(0);
  const [hudVisible, setHudVisible] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [chapterModalOpen, setChapterModalOpen] = useState(false);

  const [maxWidthPct, setMaxWidthPct] = useState<number>(() => {
    const saved = Number(localStorage.getItem('vr_reader_width') || '100');
    return Number.isFinite(saved) && saved >= 60 && saved <= 100 ? saved : 100;
  });
  const [theme, setTheme] = useState<ReadTheme>(() => {
    const saved = localStorage.getItem('vr_reader_theme') as ReadTheme | null;
    return saved && ['oled', 'dim', 'warm'].includes(saved) ? saved : 'oled';
  });
  const [gapMode, setGapMode] = useState<boolean>(() => {
    const saved = localStorage.getItem('vr_reader_gap');
    return saved === null ? true : saved === '1';
  });
  const [readDir, setReadDir] = useState<'ltr' | 'rtl'>(() =>
    localStorage.getItem('vr_reader_dir') === 'rtl' ? 'rtl' : 'ltr'
  );

  // Auto-scroll state & refs
  const [autoScrollPps, setAutoScrollPps] = useState<number>(0);
  const rafRef = useRef<number | null>(null);
  const lastFrameRef = useRef<number>(0);
  const subPixelRef = useRef<number>(0);
  const lastScrollYRef = useRef<number>(0);

  const horizontalScrollRef = useRef<HTMLDivElement | null>(null);
  const verticalContainerRef = useRef<HTMLDivElement | null>(null);
  const touchStartXRef = useRef<number>(0);
  const touchEndXRef = useRef<number>(0);

  const handleTouchStart = (e: React.TouchEvent) => {
    touchStartXRef.current = e.targetTouches[0].clientX;
  };

  const handleTouchMove = (e: React.TouchEvent) => {
    touchEndXRef.current = e.targetTouches[0].clientX;
  };

  const handleTouchEnd = () => {
    if (readMode !== 'horizontal') return;
    const diff = touchStartXRef.current - touchEndXRef.current;
    const threshold = 50;
    if (Math.abs(diff) > threshold) {
      if (diff > 0) {
        if (currentPageIdx < totalPages - 1) {
          setCurrentPageIdx((p) => p + 1);
        } else if (data.next_chapter) {
          onTriggerAffiliate?.();
          onOpenChapter(data.next_chapter!.id);
        }
      } else {
        if (currentPageIdx > 0) {
          setCurrentPageIdx((p) => p - 1);
        } else if (data.prev_chapter) {
          onOpenChapter(data.prev_chapter.id);
        }
      }
    }
  };

  const [reportOpen, setReportOpen] = useState(false);
  const [reportReason, setReportReason] = useState('Ảnh bị lỗi / không tải được');
  const [reportDetail, setReportDetail] = useState('');
  const [reportMsg, setReportMsg] = useState('');
  const [reportSending, setReportSending] = useState(false);

  // Auto-hide HUD on scroll down, show on scroll up
  useEffect(() => {
    const handleScroll = () => {
      const currentScrollY = window.scrollY;
      if (currentScrollY > lastScrollYRef.current + 12 && currentScrollY > 100) {
        setHudVisible(false);
        setSettingsOpen(false);
        setChapterModalOpen(false);
      } else if (currentScrollY < lastScrollYRef.current - 12 || currentScrollY <= 40) {
        setHudVisible(true);
      }
      lastScrollYRef.current = currentScrollY;
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    setCurrentPageIdx(0);
    setAutoScrollPps(0);
    window.scrollTo({ top: 0, behavior: 'auto' });
  }, [data.chapter.id]);

  useEffect(() => {
    localStorage.setItem('vr_reader_width', String(maxWidthPct));
    localStorage.setItem('vr_reader_theme', theme);
    localStorage.setItem('vr_reader_gap', gapMode ? '1' : '0');
    localStorage.setItem('vr_reader_dir', readDir);
    localStorage.setItem('vr_reader_srv', imgServer);
  }, [maxWidthPct, theme, gapMode, readDir, imgServer]);

  useEffect(() => {
    if (readMode !== 'vertical' || !verticalContainerRef.current) return;
    const nodes = verticalContainerRef.current.querySelectorAll<HTMLElement>('[data-page-idx]');
    if (!nodes.length) return;
    const obs = new IntersectionObserver(
      (entries) => {
        let bestIdx = -1;
        for (const e of entries) {
          if (e.isIntersecting) {
            const idx = Number(e.target.getAttribute('data-page-idx'));
            if (idx > bestIdx) bestIdx = idx;
          }
        }
        if (bestIdx >= 0) {
          setCurrentPageIdx(bestIdx);
          onProgress?.(bestIdx, totalPages);
        }
      },
      { rootMargin: '-20% 0px -50% 0px', threshold: 0.01 }
    );
    nodes.forEach((n) => obs.observe(n));
    return () => obs.disconnect();
  }, [data.chapter.id, readMode, totalPages, onProgress]);

  useEffect(() => {
    if (readMode === 'horizontal') {
      onProgress?.(currentPageIdx, totalPages);
      if (horizontalScrollRef.current) {
        horizontalScrollRef.current.scrollTo({ top: 0, behavior: 'auto' });
      }
    }
  }, [currentPageIdx, readMode, totalPages, onProgress]);

  useEffect(() => {
    [currentPageIdx + 1, currentPageIdx + 2, currentPageIdx + 3].forEach((idx) => {
      const p = data.pages[idx];
      if (p?.url) {
        const img = new Image();
        img.src = resolveAssetUrl(p.url);
      }
    });
  }, [currentPageIdx, data.pages]);

  // Vòng lặp requestAnimationFrame cho Auto-scroll siêu mượt
  useEffect(() => {
    if (autoScrollPps <= 0 || readMode !== 'vertical') {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
      return;
    }

    const htmlEl = document.documentElement;
    const bodyEl = document.body;
    const prevHtmlScroll = htmlEl.style.scrollBehavior;
    const prevBodyScroll = bodyEl.style.scrollBehavior;
    htmlEl.style.scrollBehavior = 'auto';
    bodyEl.style.scrollBehavior = 'auto';

    lastFrameRef.current = performance.now();
    subPixelRef.current = 0;

    const tick = (now: number) => {
      const dt = Math.min(0.05, (now - lastFrameRef.current) / 1000);
      lastFrameRef.current = now;

      const docHeight = Math.max(document.documentElement.scrollHeight, document.body.scrollHeight);
      const maxScrollY = docHeight - window.innerHeight;
      if (maxScrollY > 0 && window.scrollY >= maxScrollY - 2) {
        setAutoScrollPps(0);
        return;
      }

      subPixelRef.current += autoScrollPps * dt;
      const moveY = Math.floor(subPixelRef.current);
      if (moveY >= 1) {
        window.scrollBy({ top: moveY, left: 0, behavior: 'instant' as ScrollBehavior });
        subPixelRef.current -= moveY;
      }

      rafRef.current = requestAnimationFrame(tick);
    };

    rafRef.current = requestAnimationFrame(tick);
    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
      htmlEl.style.scrollBehavior = prevHtmlScroll;
      bodyEl.style.scrollBehavior = prevBodyScroll;
    };
  }, [autoScrollPps, readMode]);

  useEffect(() => {
    if (autoScrollPps <= 0) return;
    const handleWheel = () => {
      setAutoScrollPps(0);
    };
    window.addEventListener('wheel', handleWheel, { passive: true });
    return () => {
      window.removeEventListener('wheel', handleWheel);
    };
  }, [autoScrollPps]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (reportOpen) return;
      if (e.key === 'ArrowLeft') {
        if (readMode === 'horizontal') setCurrentPageIdx((p) => Math.max(0, p - 1));
        else if (data.prev_chapter) onOpenChapter(data.prev_chapter.id);
      } else if (e.key === 'ArrowRight') {
        if (readMode === 'horizontal') setCurrentPageIdx((p) => Math.min(totalPages - 1, p + 1));
        else if (data.next_chapter) {
          onTriggerAffiliate?.();
          onOpenChapter(data.next_chapter!.id);
        }
      } else if (e.key === ' ') {
        if (readMode === 'vertical') {
          e.preventDefault();
          setAutoScrollPps((p) => (p > 0 ? 0 : 120));
        }
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [readMode, totalPages, data.prev_chapter, data.next_chapter, onOpenChapter, reportOpen]);

  const handleStageClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest('button, input, textarea, select')) return;
    const w = window.innerWidth;
    const x = e.clientX;
    if (readMode === 'horizontal') {
      const goLeft = readDir === 'rtl';
      const clickLeft = x < w * 0.28;
      const clickRight = x > w * 0.72;
      if (clickLeft || clickRight) {
        const goNext = goLeft ? clickLeft : clickRight;
        if (goNext) {
          if (currentPageIdx < totalPages - 1) setCurrentPageIdx((p) => p + 1);
          else if (data.next_chapter) {
            onTriggerAffiliate?.();
            onOpenChapter(data.next_chapter!.id);
          }
        } else {
          if (currentPageIdx > 0) setCurrentPageIdx((p) => p - 1);
          else if (data.prev_chapter) onOpenChapter(data.prev_chapter.id);
        }
        return;
      }
    }
    setHudVisible((v) => !v);
  };

  const handleSendReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setReportSending(true);
    setReportMsg('');
    try {
      const msg = await submitReport({
        comic_id: data.chapter.comic_id,
        chapter_id: data.chapter.id,
        reason: reportReason,
        detail: reportDetail,
      });
      setReportMsg(msg);
      setReportDetail('');
      setTimeout(() => {
        setReportOpen(false);
        setReportMsg('');
      }, 1200);
    } catch (err) {
      setReportMsg((err as Error).message || 'Gửi báo lỗi thất bại.');
    } finally {
      setReportSending(false);
    }
  };

  const currentPage = effectivePages[currentPageIdx];
  const currentIsTall = currentPage && currentPage.width > 0 && currentPage.height / currentPage.width > 1.75;

  const scrollToTop = () => {
    if (readMode === 'horizontal') {
      setCurrentPageIdx(0);
    } else {
      const firstImg = verticalContainerRef.current?.querySelector('[data-page-idx="0"]');
      if (firstImg) {
        firstImg.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    }
  };

  const scrollToBottom = () => {
    if (readMode === 'horizontal') {
      setCurrentPageIdx(Math.max(0, totalPages - 1));
    } else {
      const lastIdx = Math.max(0, totalPages - 1);
      const lastImg = verticalContainerRef.current?.querySelector(`[data-page-idx="${lastIdx}"]`);
      if (lastImg) {
        lastImg.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else {
        window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'smooth' });
      }
    }
  };

  const progressPct = totalPages > 0 ? Math.round(((currentPageIdx + 1) / totalPages) * 100) : 0;

  return (
    <div className={`min-h-dvh flex flex-col select-none transition-colors duration-300 ${THEME_BG[theme]}`}>
      {/* Thanh tiến độ đọc siêu mỏng */}
      {totalPages > 0 && (
        <div className="fixed top-0 inset-x-0 z-[60] h-[2.5px] bg-white/5 pointer-events-none">
          <div
            className="h-full bg-gradient-to-r from-lav-500 to-mag-500 transition-all duration-200"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      )}
      {/* Thanh điều hướng trên cùng */}
      {hudVisible && (
        <header className="fixed top-0 inset-x-0 z-50 bg-[#09090d]/90 backdrop-blur-2xl border-b border-white/10 pt-[calc(0.625rem+var(--sat))] px-safe pb-2.5 shadow-lg transition-transform duration-300">
          <div className="max-w-5xl mx-auto flex items-center justify-between gap-2 px-3 sm:px-5">
            <button
              onClick={onBack}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white/5 hover:bg-white/10 text-xs sm:text-sm font-semibold text-white transition min-h-[38px]"
            >
              <ArrowLeft className="w-4 h-4" />
              <span className="hidden sm:inline">Chi tiết</span>
            </button>

            <div className="flex items-center gap-2 flex-1 min-w-0 justify-center">
              <div className="text-center min-w-0">
                <p className="text-xs font-bold text-white truncate max-w-[200px] sm:max-w-[300px]">
                  {data.chapter.comic_title} — Chap {data.chapter.chapter_number}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1.5">
              <button
                onClick={() => setReportOpen(true)}
                title="Báo lỗi chương"
                className="p-2 rounded-xl bg-white/5 hover:bg-amber-500/20 text-zinc-300 hover:text-amber-400 transition min-w-[38px] min-h-[38px] flex items-center justify-center"
              >
                <Flag className="w-4 h-4" />
              </button>
              <button
                onClick={() => setSettingsOpen(true)}
                title="Cài đặt trình đọc"
                className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-zinc-200 transition min-w-[38px] min-h-[38px] flex items-center justify-center"
              >
                <Settings className="w-4 h-4" />
              </button>
            </div>
          </div>
        </header>
      )}

      {/* Vùng hiển thị ảnh chính */}
      <main
        onClick={handleStageClick}
        className="flex-1 w-full flex flex-col items-center pt-2 pb-16"
      >
        {totalPages === 0 ? (
          vpackLoading ? (
            <div className="py-24 text-center text-zinc-300 space-y-2">
              <div className="w-7 h-7 border-2 border-lav-500 border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-xs text-zinc-400">Đang tải gói chương tốc độ cao...</p>
            </div>
          ) : vpackError ? (
            <div className="py-24 text-center space-y-3">
              <p className="text-xs text-zinc-400">Không tải được chương: {vpackError}</p>
              <button
                type="button"
                onClick={() => setVpackRetrySeed((s) => s + 1)}
                className="px-4 py-2 rounded-xl bg-lav-500 hover:bg-lav-400 text-white text-xs font-bold transition cursor-pointer"
              >
                Tải lại chương
              </button>
            </div>
          ) : (
            <div className="py-24 text-center text-zinc-400">Chương này chưa có trang ảnh nào.</div>
          )
        ) : readMode === 'vertical' ? (
          <div
            ref={verticalContainerRef}
            style={{ width: `${maxWidthPct}%` }}
            className="max-w-4xl mx-auto flex flex-col items-center gap-2 px-1 bg-black"
          >
            {effectivePages.map((p, idx) => {
              const isBlob = p.url.startsWith('blob:');
              const baseUrl = isBlob ? p.url : resolveAssetUrl(p.url);
              const finalUrl = !isBlob && imgServer === 'backup' ? `${baseUrl}${baseUrl.includes('?') ? '&' : '?'}srv=backup` : baseUrl;
              return (
                <ReaderImage
                  key={`${data.chapter.id}-${p.index}-${idx}`}
                  dataPageIdx={idx}
                  src={finalUrl}
                  alt={`Trang ${idx + 1}`}
                  loading={idx < 3 ? 'eager' : 'lazy'}
                  className="w-full h-auto block select-none bg-black"
                />
              );
            })}

            {/* Khối chuyển chương cuối trang */}
            <div className="w-full max-w-2xl px-4 py-8 space-y-4">
              <div className="p-4 rounded-2xl bg-white/[0.04] border border-white/10 text-center space-y-3">
                <p className="text-xs font-bold uppercase tracking-widest text-zinc-400">
                  Hết Chương {data.chapter.chapter_number}
                  {data.chapter.title ? ` — ${data.chapter.title}` : ''}
                </p>
                {endCampaign && (
                  <a
                    href={getSpotlightGoUrl(endCampaign.code, data.chapter.comic_slug)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group block rounded-xl bg-[#171822] border border-lav-500/40 hover:border-lav-500 p-3 transition text-left shadow-lg"
                  >
                    <div className="flex items-center gap-3">
                      <img
                        src={endCampaign.image_url}
                        alt={endCampaign.title}
                        className="w-14 h-14 rounded-lg object-cover shrink-0 bg-bgc-layer2 border border-white/10"
                      />
                      <div className="flex-1 min-w-0 space-y-1">
                        <div className="flex items-center gap-2">
                          <span className={`px-1.5 py-0.5 rounded text-[9px] font-extrabold uppercase ${endCampaign.platform === 'shopee' ? 'bg-[#ee4d2d] text-white' : 'bg-[#ff0050] text-white'}`}>
                            {endCampaign.platform === 'shopee' ? 'Shopee Deal' : 'TikTok Shop'}
                          </span>
                          <span className="text-[10px] text-zinc-400">Ủng hộ nhóm dịch</span>
                        </div>
                        <p className="text-xs font-bold text-white truncate group-hover:text-lav-300">
                          {endCampaign.title}
                        </p>
                        {endCampaign.subtitle && (
                          <p className="text-[11px] text-amber-400 font-medium truncate">
                            {endCampaign.subtitle}
                          </p>
                        )}
                      </div>
                      <span className="shrink-0 px-3 py-1.5 rounded-lg bg-gradient-to-r from-lav-500 to-mag-500 text-white text-xs font-bold shadow">
                        {endCampaign.cta_text || 'Săn Ngay'}
                      </span>
                    </div>
                  </a>
                )}
                <div className="flex items-center gap-3">
                  <button
                    disabled={!data.prev_chapter}
                    onClick={() => data.prev_chapter && onOpenChapter(data.prev_chapter.id)}
                    className="flex-1 py-2.5 rounded-xl bg-white/10 hover:bg-white/15 disabled:opacity-30 font-bold text-xs flex items-center justify-center gap-1 transition"
                  >
                    <ChevronLeft className="w-4 h-4" /> Trước
                  </button>
                  <button
                    disabled={!data.next_chapter}
                    onClick={() => {
                      onTriggerAffiliate?.();
                      data.next_chapter && onOpenChapter(data.next_chapter.id);
                    }}
                    className="flex-[2] py-2.5 rounded-xl bg-gradient-to-r from-lav-500 to-mag-500 hover:brightness-110 disabled:opacity-30 font-bold text-xs text-white flex items-center justify-center gap-1 shadow-md shadow-lav-500/25 transition"
                  >
                    Chương sau <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>

            {/* Truyện Gợi Ý */}
            {data.recommended_comics && data.recommended_comics.length > 0 && (
              <div className="w-full max-w-3xl px-4 pt-4 pb-8 space-y-3">
                <h3 className="text-sm font-bold uppercase text-white flex items-center gap-2 border-l-4 border-lav-500 pl-3">
                  <Flame className="w-4 h-4 text-mag-400" /> CÓ THỂ BẠN SẼ THÍCH
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
                  {data.recommended_comics.map((rc) => (
                    <div
                      key={rc.id}
                      onClick={() => {
                        if (onOpenComic) {
                          onOpenComic(rc.slug);
                        } else {
                          window.location.href = `/comic/${encodeURIComponent(rc.slug)}`;
                        }
                      }}
                      className="cursor-pointer group space-y-1.5 bg-bgc-layer1 p-2 rounded-lg border border-bd-default hover:border-lav-500 transition"
                    >
                      <div className="aspect-[2/3] rounded overflow-hidden bg-bgc-layer2">
                        <img
                          src={resolveAssetUrl(rc.cover_url)}
                          alt={rc.title}
                          className="w-full h-full object-cover group-hover:scale-105 transition"
                        />
                      </div>
                      <p className="text-xs font-semibold text-txt-primary line-clamp-2 group-hover:text-lav-400">
                        {rc.title}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Bình luận */}
            <div className="w-full max-w-3xl px-4 pt-4 pb-12">
              <CommentSection
                comicId={data.chapter.comic_id}
                comicSlug={data.chapter.comic_slug}
                chapterId={data.chapter.id}
                currentUser={currentUser}
                onRequireAuth={onRequireAuth}
              />
            </div>
          </div>
        ) : (
          <div className="w-full max-w-4xl flex flex-col items-center px-2">
            {isWebtoonStrip && (
              <div className="mb-2 px-3 py-1.5 rounded-full bg-amber-500/15 border border-amber-500/30 text-[11px] text-amber-200 flex items-center gap-2">
                <span>Truyện khổ dài (Webtoon) — đọc mượt hơn ở chế độ Cuộn dọc.</span>
                <button
                  onClick={() => setReadMode('vertical')}
                  className="underline font-bold text-amber-300 hover:text-white"
                >
                  Chuyển ngay
                </button>
              </div>
            )}

            <div
              ref={horizontalScrollRef}
              style={{ width: `${maxWidthPct}%` }}
              onTouchStart={handleTouchStart}
              onTouchMove={handleTouchMove}
              onTouchEnd={handleTouchEnd}
              className="w-full h-[calc(100dvh-11rem)] overflow-y-auto overscroll-contain rounded-xl bg-black/40 border border-white/5 flex flex-col items-center justify-center"
            >
              {currentPage && (
                <ReaderImage
                  src={
                    currentPage.url.startsWith('blob:')
                      ? currentPage.url
                      : imgServer === 'backup'
                      ? `${resolveAssetUrl(currentPage.url)}${resolveAssetUrl(currentPage.url).includes('?') ? '&' : '?'}srv=backup`
                      : resolveAssetUrl(currentPage.url)
                  }
                  alt={`Trang ${currentPageIdx + 1}`}
                  loading="eager"
                  className={
                    currentIsTall
                      ? 'w-full h-auto block'
                      : 'max-h-[calc(100dvh-12rem)] max-w-full object-contain my-auto'
                  }
                />
              )}
            </div>

            <div className="w-full max-w-3xl px-4 pt-8 pb-12">
              <CommentSection
                comicId={data.chapter.comic_id}
                comicSlug={data.chapter.comic_slug}
                chapterId={data.chapter.id}
                currentUser={currentUser}
                onRequireAuth={onRequireAuth}
              />
            </div>
          </div>
        )}
      </main>

      {/* Nút mũi tên cuộn nhanh lên/xuống đầu chap và cuối chap (dừng ở ảnh cuối) */}
      {hudVisible && (
        <div className="fixed right-4 bottom-20 z-40 flex flex-col gap-2 transition-transform duration-300">
          <button
            onClick={scrollToTop}
            title="Lên đầu chương"
            className="w-11 h-11 rounded-2xl bg-[#171822]/95 backdrop-blur-xl border border-white/15 text-white shadow-xl hover:bg-white/15 flex items-center justify-center transition cursor-pointer"
          >
            <ArrowUp className="w-5 h-5" />
          </button>
          <button
            onClick={scrollToBottom}
            title="Đến ảnh cuối chương"
            className="w-11 h-11 rounded-2xl bg-[#171822]/95 backdrop-blur-xl border border-white/15 text-white shadow-xl hover:bg-white/15 flex items-center justify-center transition cursor-pointer"
          >
            <ArrowDown className="w-5 h-5" />
          </button>
        </div>
      )}

      {/* Floating Bottom Navigation Pill (y hệt ảnh mẫu) */}
      {hudVisible && (
        <footer className="fixed bottom-4 inset-x-0 z-50 flex justify-center px-4 pointer-events-none transition-transform duration-300">
          <div className="pointer-events-auto bg-[#171822]/95 backdrop-blur-2xl border border-white/15 px-3 py-2 rounded-2xl shadow-2xl flex items-center gap-3 max-w-sm w-full justify-between">
            <button
              disabled={!data.prev_chapter}
              onClick={() => data.prev_chapter && onOpenChapter(data.prev_chapter.id)}
              className="p-2 rounded-xl bg-white/5 hover:bg-white/10 disabled:opacity-30 text-white transition flex items-center justify-center min-w-[38px] min-h-[38px] cursor-pointer"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>

            <button
              onClick={() => setChapterModalOpen(true)}
              className="flex items-center gap-2 flex-1 min-w-0 justify-center px-2 py-1.5 rounded-xl hover:bg-white/5 transition text-center cursor-pointer"
            >
              <span className="text-xs sm:text-sm font-bold text-white truncate">
                {data.chapter.comic_title} — Chap {data.chapter.chapter_number}
              </span>
              <ChevronDown className="w-4 h-4 text-zinc-400 shrink-0" />
            </button>

            <button
              disabled={!data.next_chapter}
              onClick={() => {
                onTriggerAffiliate?.();
                data.next_chapter && onOpenChapter(data.next_chapter.id);
              }}
              className="p-2 rounded-xl bg-white/5 hover:bg-white/10 disabled:opacity-30 text-white transition flex items-center justify-center min-w-[38px] min-h-[38px] cursor-pointer"
            >
              <ChevronRight className="w-5 h-5" />
            </button>

            <button
              onClick={() => setSettingsOpen(true)}
              className="p-2 rounded-xl bg-white/5 hover:bg-white/10 text-white transition flex items-center justify-center min-w-[38px] min-h-[38px] cursor-pointer"
            >
              <Settings className="w-5 h-5" />
            </button>
          </div>
        </footer>
      )}

      {/* Modal Chọn Chương */}
      {chapterModalOpen && (
        <div className="fixed inset-0 z-[70] bg-black/80 backdrop-blur-md flex items-end sm:items-center justify-center p-0 sm:p-4 animate-fadeIn">
          <div className="w-full max-w-md rounded-t-3xl sm:rounded-3xl bg-[#14151a] border border-white/15 p-5 space-y-4 shadow-2xl pb-[calc(1.5rem+var(--sab))] sm:pb-5 max-h-[80dvh] overflow-y-auto">
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <div>
                <h3 className="font-extrabold text-base text-white">Chọn chương</h3>
                <p className="text-xs text-zinc-400">
                  {data.all_chapters?.length || 1} chương · Đang đọc {data.chapter.comic_title}
                </p>
              </div>
              <button onClick={() => setChapterModalOpen(false)} className="text-zinc-400 hover:text-white p-2">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-1.5 max-h-60 overflow-y-auto pr-1">
              {data.all_chapters?.map((ch) => {
                const isCurrent = ch.id === data.chapter.id;
                return (
                  <button
                    key={ch.id}
                    onClick={() => {
                      setChapterModalOpen(false);
                      onOpenChapter(ch.id);
                    }}
                    className={`w-full px-4 py-3 rounded-xl text-left text-xs sm:text-sm font-semibold flex items-center justify-between transition ${
                      isCurrent
                        ? 'bg-lav-500/20 border border-lav-500 text-lav-300'
                        : 'bg-white/5 hover:bg-white/10 text-zinc-200'
                    }`}
                  >
                    <span>Chap {ch.chapter_number}{ch.title ? ` — ${ch.title}` : ''}</span>
                    {isCurrent && <Check className="w-4 h-4 text-lav-400" />}
                  </button>
                );
              })}
            </div>

            <div className="pt-2 border-t border-white/10">
              <button
                onClick={() => {
                  setChapterModalOpen(false);
                  onBack();
                }}
                className="w-full py-3 rounded-xl bg-white/5 hover:bg-white/10 text-xs sm:text-sm font-bold text-lav-400 flex items-center justify-between px-4 transition cursor-pointer"
              >
                <span>Trang giới thiệu truyện</span>
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal Tùy Chọn Đọc (Settings) */}
      {settingsOpen && (
        <div className="fixed inset-0 z-[70] bg-black/80 backdrop-blur-md flex items-end sm:items-center justify-center p-0 sm:p-4 animate-fadeIn">
          <div className="w-full max-w-md rounded-t-3xl sm:rounded-3xl bg-[#14151a] border border-white/15 p-5 space-y-5 shadow-2xl pb-[calc(1.5rem+var(--sab))] sm:pb-5">
            <div className="flex items-center justify-between border-b border-white/10 pb-3">
              <div>
                <h3 className="font-extrabold text-base text-white">Tùy chọn đọc</h3>
                <p className="text-xs text-zinc-400">Điều chỉnh cách hiển thị truyện.</p>
              </div>
              <button onClick={() => setSettingsOpen(false)} className="text-zinc-400 hover:text-white p-2">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-2">
              <span className="text-xs font-semibold text-zinc-400">Chế độ đọc</span>
              <div className="grid grid-cols-2 gap-2">
                <button
                  onClick={() => setReadMode('vertical')}
                  className={`py-3 rounded-xl text-xs sm:text-sm font-bold border transition cursor-pointer ${
                    readMode === 'vertical'
                      ? 'bg-lav-500/20 border-lav-500 text-lav-300'
                      : 'bg-white/5 border-white/10 text-zinc-400 hover:text-white'
                  }`}
                >
                  Dọc
                </button>
                <button
                  onClick={() => setReadMode('horizontal')}
                  className={`py-3 rounded-xl text-xs sm:text-sm font-bold border transition cursor-pointer ${
                    readMode === 'horizontal'
                      ? 'bg-lav-500/20 border-lav-500 text-lav-300'
                      : 'bg-white/5 border-white/10 text-zinc-400 hover:text-white'
                  }`}
                >
                  Ngang
                </button>
              </div>
            </div>

            <div className="space-y-2">
              <span className="text-xs font-semibold text-zinc-400">Máy chủ ảnh</span>
              <div className="relative">
                <select
                  value={imgServer}
                  onChange={(e) => setImgServer(e.target.value === 'backup' ? 'backup' : 'auto')}
                  className="w-full rounded-xl bg-black/50 border border-white/10 px-3 py-3 text-sm text-white outline-none focus:border-lav-500 appearance-none"
                >
                  <option value="auto">Tự động (Telegram + CDN)</option>
                  <option value="backup">Dự phòng (Force refresh)</option>
                </select>
                <ChevronDown className="absolute right-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-400 pointer-events-none" />
              </div>
              <p className="text-[11px] text-zinc-500">Tự đổi nguồn khi ảnh lỗi. Chọn Dự phòng nếu ảnh vẫn khó tải.</p>
            </div>

            {readMode === 'horizontal' && (
              <div className="space-y-2">
                <span className="text-xs font-semibold text-zinc-400">Hướng đọc</span>
                <div className="relative">
                  <select
                    value={readDir}
                    onChange={(e) => setReadDir(e.target.value === 'rtl' ? 'rtl' : 'ltr')}
                    className="w-full rounded-xl bg-black/50 border border-white/10 px-3 py-3 text-sm text-white outline-none focus:border-lav-500 appearance-none"
                  >
                    <option value="ltr">Trái → phải (Webtoon / Manhwa)</option>
                    <option value="rtl">Phải → trái (Manga Nhật)</option>
                  </select>
                  <ChevronDown className="absolute right-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-zinc-400 pointer-events-none" />
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Modal Báo lỗi chương */}
      {reportOpen && (
        <div className="fixed inset-0 z-[60] bg-black/75 backdrop-blur-sm flex items-end sm:items-center justify-center p-0 sm:p-4">
          <form
            onSubmit={handleSendReport}
            className="w-full max-w-md rounded-t-3xl sm:rounded-3xl bg-[#121218] border border-white/10 p-5 space-y-4 shadow-2xl pb-[calc(1.25rem+var(--sab))] sm:pb-5 max-h-[85dvh] overflow-y-auto"
          >
            <div className="flex items-center justify-between">
              <h3 className="font-extrabold text-base text-white flex items-center gap-2">
                <Flag className="w-4 h-4 text-amber-400" /> Báo lỗi Chương {data.chapter.chapter_number}
              </h3>
              <button type="button" onClick={() => setReportOpen(false)} className="text-zinc-400 hover:text-white p-2">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400">Vấn đề gặp phải</label>
              <select
                value={reportReason}
                onChange={(e) => setReportReason(e.target.value)}
                className="w-full rounded-xl bg-black/50 border border-white/10 px-3 py-3 text-sm text-white outline-none focus:border-rose-500 min-h-[44px]"
              >
                <option>Ảnh bị lỗi / không tải được</option>
                <option>Thiếu trang hoặc trùng lặp trang</option>
                <option>Ảnh bị cắt chữ / sai thứ tự</option>
                <option>Chứa ảnh quảng cáo nguồn khác</option>
                <option>Lỗi khác</option>
              </select>
            </div>

            <div className="space-y-2">
              <label className="text-xs font-semibold text-zinc-400">Mô tả thêm (không bắt buộc)</label>
              <textarea
                rows={3}
                value={reportDetail}
                onChange={(e) => setReportDetail(e.target.value)}
                placeholder="Ví dụ: Trang 4 bị mất hình..."
                className="w-full rounded-xl bg-black/50 border border-white/10 p-3 text-sm text-white outline-none focus:border-rose-500"
              />
            </div>

            {reportMsg && <p className="text-xs font-semibold text-emerald-400">{reportMsg}</p>}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setReportOpen(false)}
                className="px-4 py-2.5 rounded-xl bg-white/5 hover:bg-white/10 text-xs font-bold text-zinc-300 min-h-[40px] cursor-pointer"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={reportSending}
                className="px-5 py-2.5 rounded-xl bg-rose-500 hover:bg-rose-600 disabled:opacity-50 text-xs font-bold text-white min-h-[40px] cursor-pointer"
              >
                {reportSending ? 'Đang gửi...' : 'Gửi báo lỗi'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
