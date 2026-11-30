import React, { useState, useMemo } from 'react';
import { Search, SlidersHorizontal, Filter, Languages, Check, X } from 'lucide-react';
import type { GenreItem } from '../lib/api';
import type { RouteState } from '../lib/router';

interface AdvancedSearchViewProps {
  genres: GenreItem[];
  onNavigate: (route: RouteState) => void;
}

export const AdvancedSearchView: React.FC<AdvancedSearchViewProps> = ({ genres, onNavigate }) => {
  const [keyword, setKeyword] = useState('');
  const [status, setStatus] = useState<string>('all');
  const [incGenres, setIncGenres] = useState<string[]>([]);
  const [excGenres, setExcGenres] = useState<string[]>([]);
  const [genreSearch, setGenreSearch] = useState('');
  const [activeTab, setActiveTab] = useState<'inc' | 'exc'>('inc');

  const filteredGenres = useMemo(() => {
    const q = genreSearch.trim().toLowerCase();
    if (!q) return genres;
    return genres.filter((g) => g.name.toLowerCase().includes(q));
  }, [genres, genreSearch]);

  const alphabetGroups = useMemo(() => {
    const groups: Record<string, GenreItem[]> = {};
    for (const g of filteredGenres) {
      const first = g.name.charAt(0).toUpperCase();
      const letter = /[A-ZÀ-Ỹ]/.test(first) ? first : '#';
      if (!groups[letter]) groups[letter] = [];
      groups[letter].push(g);
    }
    return Object.keys(groups)
      .sort()
      .map((letter) => [letter, groups[letter]] as [string, GenreItem[]]);
  }, [filteredGenres]);

  const toggleInc = (slug: string) => {
    setIncGenres((prev) => {
      const nextInc = prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug];
      // remove from exc if in inc
      setExcGenres((ex) => ex.filter((s) => s !== slug));
      return nextInc;
    });
  };

  const toggleExc = (slug: string) => {
    setExcGenres((prev) => {
      const nextExc = prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug];
      // remove from inc if in exc
      setIncGenres((inC) => inC.filter((s) => s !== slug));
      return nextExc;
    });
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    onNavigate({
      view: 'browse',
      q: keyword.trim() || undefined,
      status: status !== 'all' ? status : undefined,
      inc: incGenres.length > 0 ? incGenres : undefined,
      exc: excGenres.length > 0 ? excGenres : undefined,
      page: 1,
    });
  };

  return (
    <div className="max-w-4xl mx-auto space-y-5 pb-32">
      <div className="flex items-center gap-3 border-b border-bd-default pb-4">
        <SlidersHorizontal className="w-6 h-6 text-lav-500" />
        <h1 className="text-xl sm:text-2xl font-black text-white">Tìm kiếm nâng cao</h1>
      </div>

      <form onSubmit={handleSearch} className="rounded-2xl border border-bd-default bg-bgc-layer1 p-4 sm:p-5 shadow-xl space-y-5">
        {/* Input tìm kiếm */}
        <div className="relative">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-txt-secondary" />
          <input
            type="text"
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            placeholder="Nhập tên truyện hoặc mã truyện (không bắt buộc)..."
            className="w-full rounded-xl bg-bgc-layer2 border border-bd-default py-3 pl-10 pr-4 text-sm text-txt-primary outline-none focus:border-lav-500 focus:ring-1 focus:ring-lav-500"
          />
        </div>

        {/* Tình trạng */}
        <div className="space-y-2">
          <label className="text-xs font-bold uppercase tracking-wider text-txt-secondary">Tình trạng</label>
          <div className="flex flex-wrap gap-2">
            {[
              ['all', 'Tất cả'],
              ['ongoing', 'Đang tiến hành'],
              ['completed', 'Đã hoàn thành'],
              ['oneshot', 'Oneshot'],
            ].map(([val, label]) => (
              <button
                key={val}
                type="button"
                onClick={() => setStatus(val)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold border transition ${
                  status === val
                    ? 'bg-lav-500 border-lav-500 text-white shadow'
                    : 'bg-bgc-layer2 border-bd-default text-txt-secondary hover:text-white hover:border-white/20'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* Thể loại bao gồm */}
        <div className="space-y-3 rounded-xl border border-bd-default bg-bgc-layer2/50 p-3.5 sm:p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-txt-primary flex items-center gap-2">
              <Filter className="w-4 h-4 text-lav-400" /> Thể loại bao gồm ({incGenres.length} đã chọn)
            </span>
            {incGenres.length > 0 && (
              <button
                type="button"
                onClick={() => setIncGenres([])}
                className="text-xs text-rose-400 hover:underline"
              >
                Xóa chọn
              </button>
            )}
          </div>

          <p className="text-xs text-txt-secondary">
            Gõ <b>a,b,c…</b> để lọc theo chữ đầu; gõ <b>nhiều từ khóa</b> để tìm nhanh.
          </p>

          <div className="flex items-center gap-2">
            <input
              type="text"
              value={genreSearch}
              onChange={(e) => setGenreSearch(e.target.value)}
              placeholder="Có thể nhập nhiều từ khóa cùng lúc để tìm"
              className="w-full rounded-md border border-bd-default bg-bgc-layer2 px-3 py-2 text-xs sm:text-sm text-txt-primary outline-none focus:border-lav-500"
            />
            <button
              type="button"
              className="shrink-0 inline-flex h-9 items-center gap-1 rounded-md border border-bd-default/60 bg-bgc-layer2 px-2.5 text-xs font-bold text-txt-secondary hover:text-white"
            >
              <Languages className="w-3.5 h-3.5" /> <span>VN</span>
            </button>
          </div>

          <div className="max-h-[360px] overflow-y-auto rounded-lg p-2 bg-bgc-layer1/80 border border-bd-default space-y-4 pr-1">
            {alphabetGroups.map(([letter, items]) => (
              <div key={letter} className="space-y-2">
                <div className="flex items-center gap-2">
                  <div className="text-sm font-bold text-lav-400">{letter}</div>
                  <div className="h-px flex-1 bg-bd-default/60" />
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-2">
                  {items.map((g) => {
                    const isChecked = incGenres.includes(g.slug);
                    return (
                      <label
                        key={g.id}
                        onClick={() => toggleInc(g.slug)}
                        className="flex cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 select-none hover:bg-white/5 transition"
                      >
                        <div className="relative shrink-0">
                          <input
                            type="checkbox"
                            checked={isChecked}
                            onChange={() => {}}
                            className="bg-bgc-layer2 border-bd-default checked:bg-lav-500 checked:border-lav-500 h-4 w-4 cursor-pointer appearance-none rounded border"
                          />
                          {isChecked && <Check className="w-3 h-3 text-white absolute inset-0 m-auto pointer-events-none" />}
                        </div>
                        <span className="text-txt-primary line-clamp-1 font-sans text-xs font-medium">
                          <span className="font-bold text-lav-300">{g.name.charAt(0)}</span>
                          {g.name.slice(1)}
                        </span>
                      </label>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Thể loại loại trừ */}
        <div className="space-y-3 rounded-xl border border-bd-default bg-bgc-layer2/50 p-3.5 sm:p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-txt-primary flex items-center gap-2">
              <X className="w-4 h-4 text-rose-400" /> Thể loại loại trừ ({excGenres.length} đã loại)
            </span>
            {excGenres.length > 0 && (
              <button
                type="button"
                onClick={() => setExcGenres([])}
                className="text-xs text-rose-400 hover:underline"
              >
                Xóa loại trừ
              </button>
            )}
          </div>

          <div className="max-h-48 overflow-y-auto rounded-lg p-2 bg-bgc-layer1/80 border border-bd-default grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-2 pr-1">
            {genres.map((g) => {
              const isExcluded = excGenres.includes(g.slug);
              return (
                <label
                  key={g.id}
                  onClick={() => toggleExc(g.slug)}
                  className="flex cursor-pointer items-center gap-2 rounded-md px-2 py-1.5 select-none hover:bg-white/5 transition"
                >
                  <div className="relative shrink-0">
                    <input
                      type="checkbox"
                      checked={isExcluded}
                      onChange={() => {}}
                      className="bg-bgc-layer2 border-bd-default checked:bg-rose-500 checked:border-rose-500 h-4 w-4 cursor-pointer appearance-none rounded border"
                    />
                    {isExcluded && <Check className="w-3 h-3 text-white absolute inset-0 m-auto pointer-events-none" />}
                  </div>
                  <span className="text-txt-secondary line-clamp-1 font-sans text-xs font-medium">
                    {g.name}
                  </span>
                </label>
              );
            })}
          </div>
        </div>

        {/* Thanh hành động cố định dưới cùng ưu tiên mobile */}
        <div className="fixed bottom-0 inset-x-0 z-40 bg-[#09090d]/95 backdrop-blur-xl border-t border-white/10 p-3.5 sm:relative sm:bg-transparent sm:border-0 sm:p-0 flex flex-col sm:flex-row items-center justify-between gap-2 shadow-[0_-10px_30px_rgba(0,0,0,0.5)]">
          <p className="text-[11px] text-txt-secondary text-center sm:text-left hidden sm:block">
            Chọn xong, bấm <b>Áp dụng bộ lọc</b> hoặc Enter để xem kết quả.
          </p>
          <button
            type="submit"
            className="w-full sm:w-auto px-8 py-3.5 rounded-xl bg-gradient-to-r from-lav-500 via-mag-500 to-lav-500 hover:brightness-110 text-white text-sm font-black shadow-xl shadow-lav-500/30 transition cursor-pointer flex items-center justify-center gap-2"
          >
            <Search className="w-4 h-4" /> Áp dụng bộ lọc
          </button>
        </div>
      </form>
    </div>
  );
};
