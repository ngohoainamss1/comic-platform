import React, { useState } from 'react';
import { Search, SlidersHorizontal, Check, X, Filter } from 'lucide-react';
import type { GenreItem } from '../lib/api';
import type { RouteState } from '../lib/router';

interface AdvancedSearchViewProps {
  genres: GenreItem[];
  onNavigate: (route: RouteState) => void;
}

export const AdvancedSearchView: React.FC<AdvancedSearchViewProps> = ({ genres, onNavigate }) => {
  const [keyword, setKeyword] = useState('');
  const [status, setStatus] = useState<string>('all');
  const [selectedGenres, setSelectedGenres] = useState<string[]>([]);
  const [genreSearch, setGenreSearch] = useState('');

  const toggleGenre = (slug: string) => {
    setSelectedGenres((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]
    );
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    onNavigate({
      view: 'browse',
      q: keyword.trim() || undefined,
      status: status !== 'all' ? status : undefined,
      inc: selectedGenres.length > 0 ? selectedGenres : undefined,
      page: 1,
    });
  };

  const filteredGenres = genres.filter((g) =>
    g.name.toLowerCase().includes(genreSearch.toLowerCase())
  );

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-20">
      <div className="flex items-center gap-3 border-b border-bd-default pb-4">
        <SlidersHorizontal className="w-6 h-6 text-lav-500" />
        <h1 className="text-xl sm:text-2xl font-black text-white">Tìm kiếm nâng cao</h1>
      </div>

      <form onSubmit={handleSearch} className="rounded-2xl border border-bd-default bg-bgc-layer1 p-5 shadow-xl space-y-5">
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
                className={`px-4 py-2 rounded-full text-xs font-semibold border transition ${
                  status === val
                    ? 'bg-lav-500 border-lav-500 text-white'
                    : 'bg-bgc-layer2 border-bd-default text-txt-secondary hover:text-white hover:border-white/20'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="space-y-3 rounded-xl border border-bd-default bg-bgc-layer2/50 p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-bold text-txt-primary flex items-center gap-2">
              <Filter className="w-4 h-4 text-lav-400" /> Thể loại bao gồm ({selectedGenres.length} đã chọn)
            </span>
            {selectedGenres.length > 0 && (
              <button
                type="button"
                onClick={() => setSelectedGenres([])}
                className="text-xs text-rose-400 hover:underline"
              >
                Bỏ chọn tất cả
              </button>
            )}
          </div>

          <input
            type="text"
            value={genreSearch}
            onChange={(e) => setGenreSearch(e.target.value)}
            placeholder="Lọc nhanh thể loại..."
            className="w-full rounded-lg bg-bgc-layer1 border border-bd-default px-3 py-2 text-xs text-txt-primary outline-none focus:border-lav-500"
          />

          <div className="max-h-72 overflow-y-auto grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2 pr-1">
            {filteredGenres.map((g) => {
              const isSelected = selectedGenres.includes(g.slug);
              return (
                <label
                  key={g.id}
                  onClick={() => toggleGenre(g.slug)}
                  className={`flex items-center gap-2.5 p-2 rounded-lg border text-xs font-medium cursor-pointer transition select-none ${
                    isSelected
                      ? 'bg-lav-500/20 border-lav-500 text-lav-300'
                      : 'bg-bgc-layer1 border-bd-default text-txt-secondary hover:text-white hover:border-white/20'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={isSelected}
                    onChange={() => {}}
                    className="accent-lav-500 w-3.5 h-3.5 rounded"
                  />
                  <span className="truncate">{g.name}</span>
                </label>
              );
            })}
          </div>
        </div>

        <div className="flex justify-end gap-3 pt-2">
          <button
            type="submit"
            className="px-6 py-3 rounded-xl bg-gradient-to-r from-lav-500 to-mag-500 hover:brightness-110 text-white text-sm font-bold shadow-lg shadow-lav-500/25 transition cursor-pointer"
          >
            Tìm kiếm ngay
          </button>
        </div>
      </form>
    </div>
  );
};
