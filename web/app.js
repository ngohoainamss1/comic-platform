const COVER_GRADIENTS = [
  "linear-gradient(145deg,#4b3475,#143b58)",
  "linear-gradient(145deg,#ad526e,#364571)",
  "linear-gradient(145deg,#294f67,#8d4d80)",
  "linear-gradient(145deg,#2a7280,#56458d)",
  "linear-gradient(145deg,#9c6442,#594274)",
  "linear-gradient(145deg,#173a5b,#374477)",
  "linear-gradient(145deg,#77517f,#274b61)",
  "linear-gradient(145deg,#735335,#4d4d78)"
];

const defaultStories = [
  { id: 1, slug: "thanh-pho-duoi-vet-sao", title: "Thành phố dưới vệt sao", author: "Minh An", genre: "fantasy", genres: ["Fantasy", "Phiêu lưu"], status: "Đang ra", chapters: 12, views: "18,4k", totalViews: 18400, color: COVER_GRADIENTS[0], summary: "Một người giao thư trẻ đi tìm nguồn gốc của các bức thư rơi từ bầu trời đêm.", featured: true },
  { id: 2, slug: "ga-cuoi-mua-ha", title: "Ga cuối mùa hạ", author: "Nhi Lam", genre: "slice", genres: ["Đời thường", "Tâm lý"], status: "Hoàn thành", chapters: 28, views: "15,2k", totalViews: 15200, color: COVER_GRADIENTS[1], summary: "Một ga tàu nhỏ, những hành khách lạ và mùa hạ không muốn khép lại.", featured: true },
  { id: 3, slug: "thu-vien-khong-co-cua", title: "Thư viện không có cửa", author: "Hạo Khang", genre: "mystery", genres: ["Bí ẩn", "Fantasy"], status: "Đang ra", chapters: 7, views: "11,8k", totalViews: 11800, color: COVER_GRADIENTS[2], summary: "Mỗi cuốn sách ở đây đều mở ra một nơi chưa từng tồn tại trên bản đồ.", featured: true },
  { id: 4, slug: "nhung-nguoi-giu-mua", title: "Những người giữ mưa", author: "Linh Trà", genre: "fantasy", genres: ["Fantasy", "Hành động"], status: "Đang ra", chapters: 19, views: "9,4k", totalViews: 9400, color: COVER_GRADIENTS[3], summary: "Đội tuần tra trẻ bảo vệ cơn mưa cuối cùng của lục địa khô cằn.", featured: true },
  { id: 5, slug: "ban-do-cua-mot-ngay-mai", title: "Bản đồ của một ngày mai", author: "Hạ Vy", genre: "slice", genres: ["Đời thường", "Lãng mạn"], status: "Hoàn thành", chapters: 16, views: "7,6k", totalViews: 7600, color: COVER_GRADIENTS[4], summary: "Hai người bạn dùng bản đồ cũ để tìm lại con đường mà họ đã bỏ lỡ.", featured: false },
  { id: 6, slug: "song-ngam-o-dao-lang", title: "Sóng ngầm ở đảo lặng", author: "Quân Tín", genre: "mystery", genres: ["Bí ẩn", "Phiêu lưu"], status: "Đang ra", chapters: 9, views: "6,9k", totalViews: 6900, color: COVER_GRADIENTS[5], summary: "Hòn đảo không xuất hiện trên lịch thủy triều và một tín hiệu phát lúc nửa đêm.", featured: false },
  { id: 7, slug: "nguoi-ve-duong-chan-troi", title: "Người vẽ đường chân trời", author: "Sơn Hà", genre: "fantasy", genres: ["Fantasy", "Đời thường"], status: "Hoàn thành", chapters: 22, views: "5,3k", totalViews: 5300, color: COVER_GRADIENTS[6], summary: "Một họa sĩ nhận ra những bức tranh của mình đang thay đổi thời tiết thật.", featured: false },
  { id: 8, slug: "mat-ma-hat-de", title: "Mật mã hạt dẻ", author: "Tú Nghi", genre: "mystery", genres: ["Bí ẩn", "Đời thường"], status: "Đang ra", chapters: 5, views: "4,8k", totalViews: 4800, color: COVER_GRADIENTS[7], summary: "Nhóm bạn tìm thấy một hộp thư bí mật trong khu nhà cũ.", featured: false },
  { id: 9, slug: "tiem-tra-ben-bo-vuc", title: "Tiệm trà bên bờ vực", author: "Gia Hân", genre: "slice", genres: ["Đời thường", "Fantasy"], status: "Đang ra", chapters: 14, views: "8,2k", totalViews: 8200, color: "linear-gradient(145deg,#6d3b5b,#384c75)", summary: "Nơi dừng chân cho những lữ khách lỡ bước giữa các chiều không gian.", featured: false },
  { id: 10, slug: "hanh-trinh-nguoc-thoi-gian", title: "Hành trình ngược thời gian", author: "Khải Minh", genre: "fantasy", genres: ["Fantasy", "Hành động"], status: "Hoàn thành", chapters: 30, views: "14,1k", totalViews: 14100, color: "linear-gradient(145deg,#345e78,#784234)", summary: "Sửa chữa quá khứ bằng cái giá của những ký ức quý giá nhất.", featured: false },
  { id: 11, slug: "ban-giao-huong-dem-dong", title: "Bản giao hưởng đêm đông", author: "Lan Chi", genre: "mystery", genres: ["Bí ẩn", "Tâm lý"], status: "Đang ra", chapters: 11, views: "6,3k", totalViews: 6300, color: "linear-gradient(145deg,#413478,#34786d)", summary: "Giai điệu kỳ lạ vang lên mỗi khi tuyết bắt đầu rơi dày đặc.", featured: false },
  { id: 12, slug: "ke-san-may", title: "Kẻ săn mây", author: "Hoàng Long", genre: "fantasy", genres: ["Phiêu lưu", "Fantasy"], status: "Đang ra", chapters: 25, views: "12,9k", totalViews: 12900, color: "linear-gradient(145deg,#2d6878,#786d2d)", summary: "Bay qua những tầng mây bão để tìm kiếm vương quốc đã mất tích.", featured: false },
  { id: 13, slug: "hanh-tinh-co-doc", title: "Hành tinh cô độc", author: "Gia Huy", genre: "fantasy", genres: ["Fantasy", "Khoa học viễn tưởng"], status: "Đang ra", chapters: 2, views: "1,2k", totalViews: 1200, color: "linear-gradient(145deg,#324158,#6f4370)", summary: "Cuộc phiêu lưu tìm kiếm sự sống trên hành tinh xa xôi.", featured: true }
];

const adminSavedSeries = JSON.parse(localStorage.getItem("nebula_admin_series") || "null");
let stories = adminSavedSeries
  ? adminSavedSeries.map((s, idx) => ({
      id: s.id || idx + 1,
      slug: s.slug || "",
      title: s.title,
      author: s.author || "Sưu tầm",
      genre: s.genres?.[0] ? s.genres[0].toLowerCase() : "fantasy",
      genres: s.genres || ["Fantasy"],
      status: s.status || "Đang ra",
      chapters: s.chapters || 12,
      views: s.views || "10,2k",
      totalViews: s.totalViews || 10200,
      color: s.cover || COVER_GRADIENTS[idx % COVER_GRADIENTS.length],
      summary: s.summary || "Bộ truyện được cập nhật từ hệ thống quản trị.",
      featured: idx < 4
    }))
  : [...defaultStories];

const demoComments = [
  { name: "Bình An", text: "Không khí của chương mới rất cuốn, chờ chuyến tàu tiếp theo!", time: "8 phút" },
  { name: "Nami", text: "Mình thích cách tác giả dùng màu để kể chuyện.", time: "24 phút" },
  { name: "Quỳnh", text: "Đã lưu vào tủ truyện để đọc cuối tuần.", time: "1 giờ" }
];

const urlParams = new URLSearchParams(window.location.search);

const state = {
  apiOnline: false,
  filter: urlParams.get("filter") || "all",
  statusFilter: urlParams.get("status") || "",
  sort: urlParams.get("sort") || "latest",
  query: urlParams.get("q") || "",
  rankPeriod: "week",
  bookmarks: new Set(JSON.parse(localStorage.getItem("nebula-bookmarks") || "[1,3]")),
  history: JSON.parse(localStorage.getItem("nebula-history") || '[{"id":2,"chapter":9,"page":4}]'),
  excludedGenres: new Set(JSON.parse(localStorage.getItem("nebula-excluded-genres") || "[]")),
  readerWidth: localStorage.getItem("nebula-reader-width") || "normal",
  readerMode: localStorage.getItem("nebula-reader-mode") || "scroll",
  readerPage: 1,
  currentStory: null,
  currentStoryDetail: null,
  currentChapter: 1,
  currentChapterData: null,
  user: null
};

let searchDebounce;
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const storyById = id => stories.find(story => story.id === Number(id));
const escapeHtml = value => String(value ?? "").replace(/[&<>'"]/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" }[char]));

// ============================================================================
// Toast Notifications & API Helper
// ============================================================================

function ensureToastStack() {
  let stack = $("#toastStack");
  if (!stack) {
    stack = document.createElement("div");
    stack.id = "toastStack";
    stack.className = "toast-stack";
    stack.setAttribute("aria-live", "polite");
    document.body.appendChild(stack);
  }
  return stack;
}

function showToast(message, type = "info", duration = 3200) {
  const stack = ensureToastStack();
  const el = document.createElement("div");
  el.className = `toast toast--${type}`;
  const icon = type === "success" ? "✓" : type === "error" ? "✕" : "✦";
  el.innerHTML = `<span>${icon}</span><span>${escapeHtml(message)}</span>`;
  stack.appendChild(el);
  setTimeout(() => {
    el.style.opacity = "0";
    el.style.transform = "translateY(8px)";
    el.style.transition = "all .2s ease";
    setTimeout(() => el.remove(), 220);
  }, duration);
}

async function apiFetch(path, options = {}) {
  try {
    const res = await fetch(path, {
      credentials: "same-origin",
      ...options,
      headers: {
        ...(options.body ? { "content-type": "application/json" } : {}),
        ...(options.headers || {})
      }
    });
    const contentType = res.headers.get("content-type") || "";
    if (!contentType.includes("application/json")) return null;
    const payload = await res.json();
    return { ok: res.ok, status: res.status, ...payload };
  } catch {
    return null;
  }
}

function normalizeStatusLabel(status) {
  if (status === "completed" || status === "Hoàn thành") return "Hoàn thành";
  if (status === "hiatus" || status === "Tạm ngưng") return "Tạm ngưng";
  return "Đang ra";
}

function formatViews(num) {
  const n = Number(num || 0);
  if (n >= 1000) return `${(n / 1000).toFixed(1).replace(".", ",")}k`;
  return n.toLocaleString("vi-VN");
}

function mapApiSeries(item, idx = 0) {
  const statusLabel = normalizeStatusLabel(item.status);
  const totalViews = Number(item.totalViews || 0);
  const tags = Array.isArray(item.tags)
    ? item.tags.map(t => (typeof t === "string" ? t : t.name || t.slug)).filter(Boolean)
    : ["Fantasy"];
  return {
    id: item.id,
    slug: item.slug,
    title: item.title,
    author: item.author || "Sưu tầm",
    genre: (tags[0] || "fantasy").toLowerCase(),
    genres: tags.length ? tags : ["Fantasy"],
    status: statusLabel,
    rawStatus: item.status || "ongoing",
    chapters: item.chapters?.length || item.chapterCount || 12,
    views: totalViews > 0 ? formatViews(totalViews) : "1,2k",
    totalViews,
    color: item.cover?.key && item.cover.key.startsWith("linear-gradient")
      ? item.cover.key
      : COVER_GRADIENTS[(item.id || idx) % COVER_GRADIENTS.length],
    summary: item.summary || "Bộ truyện đang được cập nhật trên Nebula Comics.",
    featured: idx < 4
  };
}

// ============================================================================
// Rendering Helpers
// ============================================================================

function coverStyle(story) {
  return `style="--cover:${story.color}"`;
}

function card(story) {
  const statusClass = story.status === "Hoàn thành"
    ? "cover-status--completed"
    : story.status === "Tạm ngưng"
      ? "cover-status--hiatus"
      : "";
  return `<article class="story-card" data-story="${story.id}" tabindex="0" role="button" aria-label="Mở ${escapeHtml(story.title)}">
    <div class="cover" ${coverStyle(story)}>
      <span class="cover-status ${statusClass}">${escapeHtml(story.status)}</span>
      <span class="cover-label">Chương ${story.chapters}</span>
    </div>
    <div class="story-card__body">
      <h3>${escapeHtml(story.title)}</h3>
      <div class="meta">
        <span class="tag">${escapeHtml(story.genres[0] || "Truyện")}</span>
        <span>◉ ${escapeHtml(story.views)}</span>
      </div>
    </div>
  </article>`;
}

function renderHome() {
  const featuredRail = $("#featuredRail");
  if (featuredRail) featuredRail.innerHTML = stories.filter(story => story.featured).map(card).join("");
  const newGrid = $("#newGrid");
  if (newGrid) newGrid.innerHTML = stories.slice(0, 8).map(card).join("");
  renderRankLists();
  const commentList = $("#commentList");
  if (commentList) {
    commentList.innerHTML = demoComments.map(comment =>
      `<article class="comment"><span class="avatar">${escapeHtml(comment.name.slice(0, 1))}</span><div><small>${escapeHtml(comment.name)} · ${escapeHtml(comment.time)}</small><p>${escapeHtml(comment.text)}</p></div></article>`
    ).join("");
  }
}

function rankedStories(period = state.rankPeriod) {
  const sets = { week: [1, 2, 3, 4, 5, 10], month: [3, 1, 6, 2, 7, 12], all: [2, 1, 4, 3, 5, 6, 7, 8, 10, 12] };
  return (sets[period] || sets.week).map(storyById).filter(Boolean);
}

function rankMarkup(period, items = null) {
  const list = items || rankedStories(period).map((story, index) => ({
    series: story,
    score: index === 0 ? 3742 : Math.max(100, 2412 - index * 171)
  }));
  return list.map((entry, index) => {
    const story = entry.series;
    return `<li class="rank-item" data-story="${story.id}" role="button" tabindex="0">
      <span class="rank-thumb" ${coverStyle(story)}></span>
      <span class="rank-name">${escapeHtml(story.title)}</span>
      <span class="rank-stat">◉ ${Number(entry.score || 0).toLocaleString("vi-VN")}</span>
    </li>`;
  }).join("");
}

async function renderRankLists() {
  const rankList = $("#rankList");
  const leaderboardList = $("#leaderboardList");
  if (!rankList && !leaderboardList) return;

  $$("[data-rank]").forEach(tab => tab.classList.toggle("is-active", tab.dataset.rank === state.rankPeriod));

  let apiItems = null;
  if (state.apiOnline) {
    const res = await apiFetch(`/api/v1/leaderboard?period=${encodeURIComponent(state.rankPeriod)}`);
    if (res?.ok && Array.isArray(res.data) && res.data.length > 0) {
      apiItems = res.data.map((row, idx) => ({
        score: row.score,
        series: mapApiSeries(row.series, idx)
      }));
    }
  }

  const html = rankMarkup(state.rankPeriod, apiItems);
  if (rankList) rankList.innerHTML = html;
  if (leaderboardList) leaderboardList.innerHTML = html;
}

function getAllGenres() {
  const map = {};
  stories.forEach(story => {
    (story.genres || []).forEach(g => {
      map[g] = (map[g] || 0) + 1;
    });
  });
  return Object.entries(map).sort((a, b) => b[1] - a[1]);
}

function filteredStories() {
  const query = state.query.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const list = stories.filter(story => {
    let matchesFilter = true;
    if (state.filter === "completed") {
      matchesFilter = story.status === "Hoàn thành";
    } else if (state.filter !== "all") {
      matchesFilter = (story.genres || []).some(g => g.toLowerCase() === state.filter.toLowerCase()) || story.genre === state.filter;
    }

    let matchesStatus = true;
    if (state.statusFilter) {
      const target = normalizeStatusLabel(state.statusFilter);
      matchesStatus = story.status === target;
    }

    const haystack = `${story.title} ${story.author} ${story.genres.join(" ")}`.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const isExcluded = story.genres.some(genre => state.excludedGenres.has(genre));
    return matchesFilter && matchesStatus && !isExcluded && haystack.includes(query);
  });

  if (state.sort === "title") {
    list.sort((a, b) => a.title.localeCompare(b.title, "vi"));
  } else if (state.sort === "popular") {
    list.sort((a, b) => (b.totalViews || 0) - (a.totalViews || 0));
  } else if (state.sort === "updated") {
    list.sort((a, b) => b.chapters - a.chapters);
  }
  return list;
}

function renderCatalog() {
  const catalogGrid = $("#catalogGrid");
  if (!catalogGrid) return;
  const results = filteredStories();
  catalogGrid.innerHTML = results.length
    ? results.map(card).join("")
    : `<p class="empty-state">Không có truyện phù hợp. Hãy thử đổi từ khóa hoặc bộ lọc.</p>`;
  const resultCount = $("#resultCount");
  if (resultCount) resultCount.textContent = `${results.length} truyện được tìm thấy`;
  $$(".genre-option").forEach(button => button.classList.toggle("is-active", button.dataset.filter === state.filter));
}

function renderGenres() {
  const genreList = $("#genreList");
  if (!genreList) return;
  const dynamicGenres = getAllGenres();
  const completedCount = stories.filter(s => s.status === "Hoàn thành").length;

  let html = `
    <div class="genre-search-box" style="margin-bottom:8px;">
      <input type="search" id="genreSearchInput" placeholder="🔍 Tìm thể loại..." style="width:100%; padding:9px 12px; border:1px solid var(--line); border-radius:10px; background:var(--surface); color:var(--text); font-size:0.84rem; outline:none;" />
    </div>
    <button class="genre-option ${state.filter === "all" ? "is-active" : ""}" data-filter="all">⚡ Tất cả truyện <span>${stories.length}</span></button>
    <button class="genre-option ${state.filter === "completed" ? "is-active" : ""}" data-filter="completed">✅ Hoàn thành <span>${completedCount}</span></button>
  `;

  dynamicGenres.forEach(([genreName, count]) => {
    const isActive = state.filter === genreName;
    const letter = genreName.normalize("NFD").replace(/[\u0300-\u036f]/g, "").charAt(0).toUpperCase();
    html += `<button class="genre-option ${isActive ? "is-active" : ""}" data-filter="${escapeHtml(genreName)}" data-letter="${escapeHtml(letter)}">🏷️ ${escapeHtml(genreName)} <span>${count}</span></button>`;
  });

  genreList.innerHTML = html;

  const genreIndex = $("#genreIndex");
  if (genreIndex) {
    const letters = [...new Set(dynamicGenres.map(([name]) => name.normalize("NFD").replace(/[\u0300-\u036f]/g, "").charAt(0).toUpperCase()))].sort();
    genreIndex.innerHTML = letters.map(letter => `<button data-letter="${escapeHtml(letter)}" aria-label="Lọc thể loại bắt đầu bằng ${escapeHtml(letter)}">${escapeHtml(letter)}</button>`).join("");
  }

  const genreSearchInput = $("#genreSearchInput");
  if (genreSearchInput) {
    genreSearchInput.addEventListener("input", e => {
      const q = e.target.value.toLowerCase();
      $$(".genre-option").forEach(btn => {
        const text = btn.textContent.toLowerCase();
        btn.style.display = text.includes(q) ? "flex" : "none";
      });
    });
  }
}

// ============================================================================
// Story Detail Modal (with Stats, Chapters, Comments, Reports)
// ============================================================================

async function showStory(story) {
  if (!story) return;
  state.currentStory = story;
  state.currentStoryDetail = null;

  const dialog = $("#storyDialog");
  renderStoryDetailContent(story, null, []);
  if (dialog && !dialog.open) dialog.showModal();

  if (state.apiOnline && story.slug) {
    const [detailRes, commentsRes] = await Promise.all([
      apiFetch(`/api/v1/series/${encodeURIComponent(story.slug)}`),
      apiFetch(`/api/v1/series/${story.id}/comments?limit=15`)
    ]);
    if (detailRes?.ok && detailRes.data) {
      state.currentStoryDetail = detailRes.data;
      if (detailRes.data.userState?.bookmarked) state.bookmarks.add(story.id);
      const commentItems = commentsRes?.ok && Array.isArray(commentsRes.data) ? commentsRes.data : [];
      renderStoryDetailContent(story, detailRes.data, commentItems);
    }
  }
}

function renderStoryDetailContent(story, detail, commentsList) {
  const isBookmarked = state.bookmarks.has(story.id);
  const progress = detail?.userState?.progress
    ? { chapter: detail.userState.progress.chapterId, page: detail.userState.progress.pageNo }
    : state.history.find(item => item.id === story.id);

  const continueButton = progress
    ? `<button class="button" data-read-story="${story.id}" data-chapter="${progress.chapter}">Đọc tiếp · Chương ${progress.chapter}</button>`
    : "";

  const chapters = detail?.chapters?.length
    ? detail.chapters
    : Array.from({ length: Math.min(story.chapters, 8) }, (_, index) => {
        const chNo = story.chapters - index;
        return { id: chNo, sequence_no: chNo, title: chNo === story.chapters ? "Mới nhất" : "Diễn biến tiếp theo" };
      });

  const statsHtml = detail?.stats
    ? `<div class="detail-stats">
        <span>👁️ <strong>${Number(detail.stats.totalViews || 0).toLocaleString("vi-VN")}</strong> lượt đọc</span>
        <span>♥ <strong>${Number(detail.stats.bookmarks || 0).toLocaleString("vi-VN")}</strong> lưu</span>
        <span>💬 <strong>${Number(detail.stats.comments || 0).toLocaleString("vi-VN")}</strong> bình luận</span>
      </div>`
    : "";

  const commentsHtml = commentsList.length
    ? commentsList.map(c => `
        <article class="comment" style="margin-bottom:10px;">
          <span class="avatar">${escapeHtml((c.author || "Đ").slice(0, 1).toUpperCase())}</span>
          <div>
            <small>${escapeHtml(c.author || "Độc giả")} · ${escapeHtml(new Date(c.createdAt).toLocaleDateString("vi-VN"))}</small>
            <p>${escapeHtml(c.body)}</p>
          </div>
        </article>`).join("")
    : `<p style="color:var(--muted); font-size:0.86rem;">Chưa có bình luận nào. Hãy là người đầu tiên chia sẻ cảm nhận!</p>`;

  $("#storyDetail").innerHTML = `
    <div class="detail">
      <div class="cover" ${coverStyle(story)}><span class="cover-label">${escapeHtml(story.status)}</span></div>
      <div>
        <p class="eyebrow">${escapeHtml(story.author)}</p>
        <h2>${escapeHtml(story.title)}</h2>
        <div class="detail-tags">${story.genres.map(genre => `<span>${escapeHtml(genre)}</span>`).join("")}</div>
        ${statsHtml}
        <p>${escapeHtml(story.summary)}</p>
        <div class="hero-actions">
          ${continueButton}
          <button class="button ${progress ? "button--ghost" : ""}" data-read-story="${story.id}">Đọc từ đầu</button>
          <button class="button button--ghost" data-bookmark="${story.id}">${isBookmarked ? "♥ Đã lưu" : "♡ Lưu vào tủ"}</button>
          <button class="button button--ghost btn-sm" id="toggleReportBtn" type="button">⚑ Báo cáo</button>
        </div>

        <div class="report-box" id="reportBox" hidden>
          <input type="text" id="reportReasonInput" maxlength="500" placeholder="Nhập lý do báo cáo (lỗi ảnh, sai nội dung, bản quyền...)" />
          <div style="display:flex; gap:8px; justify-content:end;">
            <button type="button" class="button button--ghost btn-sm" id="cancelReportBtn">Hủy</button>
            <button type="button" class="button btn-sm" id="submitReportBtn">Gửi báo cáo</button>
          </div>
        </div>

        <div class="chapter-list">
          ${chapters.slice(0, 12).map(ch => `
            <button class="chapter-button" data-read-story="${story.id}" data-chapter="${ch.sequence_no}" data-chapter-id="${ch.id}">
              <span>Chương ${ch.sequence_no}${ch.title ? `: ${escapeHtml(ch.title)}` : ""}</span>
              <span>→</span>
            </button>`).join("")}
        </div>

        <div class="detail-section">
          <h3>💬 Bình luận</h3>
          <form class="comment-form" id="storyCommentForm">
            <textarea id="commentInput" maxlength="2000" placeholder="Viết bình luận của bạn..." required></textarea>
            <button type="submit" class="button btn-sm">Gửi</button>
          </form>
          <div id="storyCommentsList">${commentsHtml}</div>
        </div>
      </div>
    </div>`;

  const toggleReportBtn = $("#toggleReportBtn");
  const reportBox = $("#reportBox");
  const cancelReportBtn = $("#cancelReportBtn");
  const submitReportBtn = $("#submitReportBtn");

  if (toggleReportBtn && reportBox) {
    toggleReportBtn.addEventListener("click", () => { reportBox.hidden = !reportBox.hidden; });
  }
  if (cancelReportBtn && reportBox) {
    cancelReportBtn.addEventListener("click", () => { reportBox.hidden = true; });
  }
  if (submitReportBtn) {
    submitReportBtn.addEventListener("click", async () => {
      const reason = $("#reportReasonInput")?.value.trim();
      if (!reason) return showToast("Vui lòng nhập lý do báo cáo.", "error");
      if (state.apiOnline) {
        const res = await apiFetch("/api/v1/reports", {
          method: "POST",
          body: JSON.stringify({ seriesId: story.id, reason })
        });
        if (res?.ok) {
          showToast("Đã gửi báo cáo tới quản trị viên.", "success");
          reportBox.hidden = true;
          return;
        }
      }
      showToast("Đã ghi nhận báo cáo cục bộ.", "info");
      reportBox.hidden = true;
    });
  }

  const commentForm = $("#storyCommentForm");
  if (commentForm) {
    commentForm.addEventListener("submit", async e => {
      e.preventDefault();
      const input = $("#commentInput");
      const text = input?.value.trim();
      if (!text) return;

      if (state.apiOnline) {
        const res = await apiFetch(`/api/v1/series/${story.id}/comments`, {
          method: "POST",
          body: JSON.stringify({ body: text })
        });
        if (res?.ok) {
          input.value = "";
          showToast("Đã đăng bình luận!", "success");
          const listRes = await apiFetch(`/api/v1/series/${story.id}/comments?limit=15`);
          if (listRes?.ok) renderStoryDetailContent(story, detail, listRes.data || []);
          return;
        }
      }

      const listEl = $("#storyCommentsList");
      const author = state.user?.handle || "Độc giả";
      const itemHtml = `<article class="comment" style="margin-bottom:10px;"><span class="avatar">${escapeHtml(author.slice(0, 1).toUpperCase())}</span><div><small>${escapeHtml(author)} · Vừa xong</small><p>${escapeHtml(text)}</p></div></article>`;
      if (listEl) listEl.insertAdjacentHTML("afterbegin", itemHtml);
      input.value = "";
      showToast("Đã thêm bình luận!", "success");
    });
  }
}

// ============================================================================
// Bookmarks & History
// ============================================================================

function saveBookmarks() {
  localStorage.setItem("nebula-bookmarks", JSON.stringify([...state.bookmarks]));
}

async function toggleBookmark(id) {
  if (state.apiOnline) {
    const res = await apiFetch(`/api/v1/series/${id}/bookmark`, { method: "POST" });
    if (res?.ok && res.data) {
      if (res.data.bookmarked) state.bookmarks.add(id);
      else state.bookmarks.delete(id);
      saveBookmarks();
      showToast(res.data.bookmarked ? "Đã lưu truyện vào tủ!" : "Đã bỏ lưu truyện.", "success");
      if (state.currentStory?.id === id && $("#storyDialog")?.open) showStory(state.currentStory);
      renderBookmarks();
      return;
    }
  }

  if (state.bookmarks.has(id)) {
    state.bookmarks.delete(id);
    showToast("Đã bỏ lưu truyện.", "info");
  } else {
    state.bookmarks.add(id);
    showToast("Đã lưu truyện vào tủ!", "success");
  }
  saveBookmarks();
  if (state.currentStory?.id === id && $("#storyDialog")?.open) showStory(state.currentStory);
  renderBookmarks();
}

async function renderBookmarks() {
  const bookmarkGrid = $("#bookmarkGrid");
  if (!bookmarkGrid) return;

  let selected = stories.filter(story => state.bookmarks.has(story.id));
  if (state.apiOnline) {
    const res = await apiFetch("/api/v1/me/bookmarks");
    if (res?.ok && Array.isArray(res.data) && res.data.length > 0) {
      selected = res.data.map(mapApiSeries);
      res.data.forEach(item => state.bookmarks.add(item.id));
    }
  }

  bookmarkGrid.innerHTML = selected.length
    ? selected.map(card).join("")
    : `<p class="empty-state">Tủ truyện đang trống. Hãy lưu một truyện để đọc sau.</p>`;
}

async function renderHistory() {
  const historyGrid = $("#historyGrid");
  if (!historyGrid) return;

  let items = state.history.map(item => ({ ...item, story: storyById(item.id) })).filter(item => item.story);
  if (state.apiOnline) {
    const res = await apiFetch("/api/v1/me/history");
    if (res?.ok && Array.isArray(res.data) && res.data.length > 0) {
      items = res.data.map(row => ({
        id: row.series.id,
        chapter: row.chapterSequenceNo || row.chapterId || 1,
        page: row.pageNo || 1,
        story: mapApiSeries(row.series)
      }));
    }
  }

  historyGrid.innerHTML = items.length
    ? items.map(item => `
        <article class="history-item" data-story="${item.story.id}" tabindex="0">
          <span class="rank-thumb" ${coverStyle(item.story)}></span>
          <div>
            <strong>${escapeHtml(item.story.title)}</strong>
            <p>Chương ${item.chapter} · Trang ${item.page}</p>
            <div class="progress"><span style="width:${Math.min(100, Math.round(item.page / 8 * 100))}%"></span></div>
          </div>
        </article>`).join("")
    : `<p class="empty-state">Bạn chưa đọc truyện nào trên thiết bị này.</p>`;
}

// ============================================================================
// Enhanced Reader UX
// ============================================================================

function enhanceReaderChrome() {
  const readerDialog = $("#readerDialog");
  if (!readerDialog || readerDialog.dataset.enhanced) return;
  readerDialog.dataset.enhanced = "1";

  const topBar = $(".reader-top", readerDialog);
  if (topBar) {
    const rightGroup = document.createElement("div");
    rightGroup.className = "reader-top__right";

    const widthSelect = document.createElement("select");
    widthSelect.className = "reader-tool-select";
    widthSelect.id = "readerWidthSelect";
    widthSelect.setAttribute("aria-label", "Độ rộng trang");
    widthSelect.innerHTML = `
      <option value="compact">Khung vừa</option>
      <option value="normal">Tiêu chuẩn</option>
      <option value="wide">Toàn chiều rộng</option>
    `;
    widthSelect.value = state.readerWidth;
    widthSelect.addEventListener("change", e => {
      state.readerWidth = e.target.value;
      localStorage.setItem("nebula-reader-width", state.readerWidth);
      applyReaderWidth();
    });

    const modeSelect = document.createElement("select");
    modeSelect.className = "reader-tool-select";
    modeSelect.id = "readerModeSelect";
    modeSelect.setAttribute("aria-label", "Chế độ đọc");
    modeSelect.innerHTML = `
      <option value="scroll">Cuộn dọc</option>
      <option value="page">Từng trang</option>
    `;
    modeSelect.value = state.readerMode;
    modeSelect.addEventListener("change", e => {
      state.readerMode = e.target.value;
      state.readerPage = 1;
      localStorage.setItem("nebula-reader-mode", state.readerMode);
      renderReaderPages();
    });

    const bmBtn = $("#readerBookmark", topBar);
    if (bmBtn) {
      bmBtn.parentNode.insertBefore(rightGroup, bmBtn);
      rightGroup.append(widthSelect, modeSelect, bmBtn);
    }
  }

  const progressWrap = document.createElement("div");
  progressWrap.className = "reader-progress";
  progressWrap.innerHTML = `<div class="reader-progress__bar" id="readerProgressBar"></div>`;
  const pagesEl = $("#readerPages", readerDialog);
  if (pagesEl) pagesEl.parentNode.insertBefore(progressWrap, pagesEl);

  readerDialog.addEventListener("scroll", () => {
    const bar = $("#readerProgressBar");
    if (!bar) return;
    const maxScroll = Math.max(1, readerDialog.scrollHeight - readerDialog.clientHeight);
    const pct = Math.min(100, Math.round((readerDialog.scrollTop / maxScroll) * 100));
    bar.style.width = `${pct}%`;
  });
}

function applyReaderWidth() {
  const pagesEl = $("#readerPages");
  if (!pagesEl) return;
  pagesEl.classList.remove("is-compact", "is-wide");
  if (state.readerWidth === "compact") pagesEl.classList.add("is-compact");
  if (state.readerWidth === "wide") pagesEl.classList.add("is-wide");
}

async function openReader(story, chapter = 1, chapterId = null) {
  if (!story) return;
  enhanceReaderChrome();
  state.currentStory = story;
  state.currentChapter = Number(chapter);
  state.readerPage = 1;
  state.currentChapterData = null;

  const storyDialog = $("#storyDialog");
  if (storyDialog && storyDialog.open) storyDialog.close();

  $("#readerTitle").textContent = `${story.title} — Chương ${state.currentChapter}`;
  $("#chapterSelect").innerHTML = Array.from({ length: story.chapters }, (_, index) =>
    `<option value="${index + 1}" ${index + 1 === state.currentChapter ? "selected" : ""}>Chương ${index + 1}</option>`
  ).join("");
  $("#readerBookmark").textContent = state.bookmarks.has(story.id) ? "♥" : "♡";

  if (state.apiOnline) {
    apiFetch(`/api/v1/series/${story.id}/view`, { method: "POST" });
    if (chapterId) {
      const chRes = await apiFetch(`/api/v1/chapters/${chapterId}`);
      if (chRes?.ok && chRes.data) state.currentChapterData = chRes.data;
    }
  }

  applyReaderWidth();
  renderReaderPages();
  const readerDialog = $("#readerDialog");
  readerDialog.showModal();
  readerDialog.scrollTo({ top: 0 });
  updateProgress(story.id, chapterId || state.currentChapter, 1);
}

function renderReaderPages() {
  const story = state.currentStory;
  if (!story) return;

  const apiPages = state.currentChapterData?.pages || [];
  const pageCount = apiPages.length || state.currentChapterData?.page_count || 8;
  const gradients = [
    story.color,
    "linear-gradient(145deg,#20274b,#744e86)",
    "linear-gradient(145deg,#3d4c71,#805456)",
    "linear-gradient(145deg,#1b3b5f,#482963)",
    "linear-gradient(145deg,#5f2b45,#294863)",
    "linear-gradient(145deg,#324158,#6f4370)",
    "linear-gradient(145deg,#462d61,#235147)",
    "linear-gradient(145deg,#1f3242,#52395d)"
  ];

  const renderSinglePage = index => {
    if (apiPages[index]) {
      return `<div class="reader-page"><img class="reader-img" src="${escapeHtml(apiPages[index])}" alt="${escapeHtml(story.title)} - Trang ${index + 1}" loading="lazy" /></div>`;
    }
    const bg = gradients[index % gradients.length];
    return `<div class="reader-page" style="--page:${bg}"><span>${escapeHtml(story.title)} · Chương ${state.currentChapter} · Trang ${index + 1}/${pageCount}</span></div>`;
  };

  if (state.readerMode === "page") {
    const idx = Math.min(pageCount - 1, Math.max(0, state.readerPage - 1));
    $("#readerPages").innerHTML = `
      ${renderSinglePage(idx)}
      <div class="reader-page-controls">
        <button class="button button--ghost btn-sm" id="prevPageBtn" ${idx === 0 ? "disabled" : ""}>← Trang trước</button>
        <span style="font-size:0.85rem; color:var(--muted);">Trang ${idx + 1} / ${pageCount}</span>
        <button class="button btn-sm" id="nextPageBtn" ${idx >= pageCount - 1 ? "disabled" : ""}>Trang sau →</button>
      </div>`;
    $("#prevPageBtn")?.addEventListener("click", () => {
      if (state.readerPage > 1) { state.readerPage -= 1; renderReaderPages(); }
    });
    $("#nextPageBtn")?.addEventListener("click", () => {
      if (state.readerPage < pageCount) { state.readerPage += 1; renderReaderPages(); }
    });
  } else {
    $("#readerPages").innerHTML = Array.from({ length: pageCount }, (_, i) => renderSinglePage(i)).join("");
  }

  $("#readerTitle").textContent = `${story.title} — Chương ${state.currentChapter}`;
  const readerDialog = $("#readerDialog");
  if (readerDialog && readerDialog.open) requestAnimationFrame(() => readerDialog.scrollTo({ top: 0, behavior: "smooth" }));
}

async function updateProgress(id, chapter, page) {
  state.history = [{ id, chapter, page }, ...state.history.filter(item => item.id !== id)].slice(0, 12);
  localStorage.setItem("nebula-history", JSON.stringify(state.history));
  if (state.apiOnline && state.currentChapterData?.id) {
    await apiFetch(`/api/v1/series/${id}/progress`, {
      method: "PUT",
      body: JSON.stringify({ chapterId: state.currentChapterData.id, pageNo: page })
    });
  }
}

function changeChapter(next) {
  const max = state.currentStory.chapters;
  state.currentChapter = Math.min(max, Math.max(1, state.currentChapter + next));
  state.readerPage = 1;
  $("#chapterSelect").value = state.currentChapter;
  renderReaderPages();
  updateProgress(state.currentStory.id, state.currentChapter, 1);
}

// ============================================================================
// Account & Initialization
// ============================================================================

async function loadAccount() {
  const res = await apiFetch("/auth/me");
  const data = res?.data;
  state.user = data || null;

  const accountStatus = $("#accountStatus");
  const googleLogin = $("#googleLogin");
  const logoutButton = $("#logoutButton");

  if (data?.authenticated) {
    if (googleLogin) googleLogin.hidden = true;
    if (accountStatus) {
      accountStatus.textContent = `Tài khoản: ${data.handle} (${data.role === "admin" ? "Quản trị viên" : "Độc giả"})`;
      accountStatus.hidden = false;
    }
    if (logoutButton) logoutButton.hidden = false;
  } else {
    if (accountStatus) {
      accountStatus.textContent = data?.handle ? `Khách: ${data.handle}` : "Trạng thái: Khách vãng lai (Guest)";
      accountStatus.hidden = false;
    }
  }

  // Add inline handle editor in side panel if API is online
  const sidePanel = $("#sidePanel");
  if (sidePanel && state.apiOnline && !$("#profileEditRow")) {
    const row = document.createElement("div");
    row.id = "profileEditRow";
    row.className = "profile-edit-row";
    row.innerHTML = `<input type="text" id="handleEditInput" maxlength="40" placeholder="Đổi tên hiển thị..." value="${escapeHtml(data?.handle || "")}" />
      <button type="button" class="button btn-sm" id="saveHandleBtn">Lưu</button>`;
    if (accountStatus && accountStatus.parentNode) {
      accountStatus.parentNode.insertBefore(row, accountStatus.nextSibling);
      $("#saveHandleBtn")?.addEventListener("click", async () => {
        const handle = $("#handleEditInput")?.value.trim();
        if (!handle || handle.length < 3) return showToast("Tên hiển thị tối thiểu 3 ký tự.", "error");
        const upd = await apiFetch("/api/v1/me/profile", { method: "PATCH", body: JSON.stringify({ handle }) });
        if (upd?.ok) {
          showToast("Đã cập nhật tên hiển thị!", "success");
          loadAccount();
        } else {
          showToast(upd?.error?.message || "Không thể cập nhật tên.", "error");
        }
      });
    }
  }
}

async function hydrateFromBackend() {
  const health = await apiFetch("/api/v1/health");
  if (!health?.ok) return;
  state.apiOnline = true;

  const seriesRes = await apiFetch("/api/v1/series?limit=24");
  if (seriesRes?.ok && Array.isArray(seriesRes.data) && seriesRes.data.length > 0) {
    stories = seriesRes.data.map(mapApiSeries);
    renderHome();
    renderGenres();
    renderCatalog();
    renderBookmarks();
    renderHistory();
  }
  renderRankLists();
}

function randomStory() {
  return stories[Math.floor(Math.random() * stories.length)];
}

function closePanel() {
  const sp = $("#sidePanel");
  const scrim = $("#scrim");
  const mt = $("#menuToggle");
  if (sp) { sp.classList.remove("is-open"); sp.setAttribute("aria-hidden", "true"); }
  if (scrim) scrim.hidden = true;
  if (mt) mt.setAttribute("aria-expanded", "false");
}

function openPanel() {
  const sp = $("#sidePanel");
  const scrim = $("#scrim");
  const mt = $("#menuToggle");
  if (sp) { sp.classList.add("is-open"); sp.setAttribute("aria-hidden", "false"); }
  if (scrim) scrim.hidden = false;
  if (mt) mt.setAttribute("aria-expanded", "true");
}

// ============================================================================
// Global Event Listeners
// ============================================================================

document.addEventListener("click", event => {
  const cardElement = event.target.closest("[data-story]");
  if (cardElement) showStory(storyById(cardElement.dataset.story));

  const filter = event.target.closest("[data-filter]");
  if (filter) {
    state.filter = filter.dataset.filter;
    if ($("#catalogGrid")) {
      renderCatalog();
    } else {
      window.location.href = `catalog.html?filter=${encodeURIComponent(state.filter)}`;
    }
  }

  const genreLetter = event.target.closest("[data-letter]");
  if (genreLetter) {
    const genre = $(`.genre-option[data-letter="${genreLetter.dataset.letter}"]`);
    if (genre) {
      state.filter = genre.dataset.filter;
      renderCatalog();
      genre.focus();
    }
  }

  const bookmark = event.target.closest("[data-bookmark]");
  if (bookmark) toggleBookmark(Number(bookmark.dataset.bookmark));

  const reader = event.target.closest("[data-read-story]");
  if (reader) openReader(storyById(reader.dataset.readStory), reader.dataset.chapter || 1, reader.dataset.chapterId || null);

  if (event.target.matches("[data-close-dialog]")) $("#storyDialog")?.close();
  if (event.target.matches("[data-close-reader]")) $("#readerDialog")?.close();

  if (event.target.matches("[data-action='random']") || event.target.id === "heroRandom") {
    event.preventDefault();
    closePanel();
    showStory(randomStory());
  }
  if (event.target.matches("[data-action='focus-search']")) {
    event.preventDefault();
    closePanel();
    const searchArea = $("#searchArea");
    if (searchArea) searchArea.hidden = false;
    $("#searchInput")?.focus();
  }
  if (event.target.matches("[data-action='puzzle']")) {
    event.preventDefault();
    closePanel();
    showToast("Minigame xếp hình sẽ sớm ra mắt!", "info");
  }
  if (event.target.matches("[data-action='store']")) {
    event.preventDefault();
    closePanel();
    showToast("Cửa hàng vật phẩm đang được chuẩn bị.", "info");
  }
  if (event.target.matches("[data-action='open-comments']")) {
    showStory(stories[0]);
  }
});

document.addEventListener("keydown", event => {
  if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-story]")) {
    event.preventDefault();
    showStory(storyById(event.target.dataset.story));
  }
  const readerDialog = $("#readerDialog");
  if (readerDialog && readerDialog.open && !event.altKey && !event.ctrlKey && !event.metaKey && !["SELECT", "INPUT", "TEXTAREA"].includes(event.target.tagName)) {
    if (event.key === "ArrowLeft") { event.preventDefault(); changeChapter(-1); }
    if (event.key === "ArrowRight") { event.preventDefault(); changeChapter(1); }
  }
  if (event.key === "Escape") closePanel();
});

$("#searchToggle")?.addEventListener("click", () => {
  const sa = $("#searchArea");
  if (sa) sa.hidden = false;
  $("#searchInput")?.focus();
});
$("#searchClose")?.addEventListener("click", () => {
  const sa = $("#searchArea");
  if (sa) sa.hidden = true;
});
$("#searchInput")?.addEventListener("input", event => {
  const query = event.target.value;
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(() => {
    state.query = query;
    if ($("#catalogGrid")) {
      renderCatalog();
    } else {
      window.location.href = `catalog.html?q=${encodeURIComponent(query)}`;
    }
  }, 250);
});

$("#statusFilter")?.addEventListener("change", event => {
  state.statusFilter = event.target.value;
  renderCatalog();
});
$("#sortSelect")?.addEventListener("change", event => {
  state.sort = event.target.value;
  renderCatalog();
});

$("#menuToggle")?.addEventListener("click", openPanel);
$("#menuClose")?.addEventListener("click", closePanel);
$("#scrim")?.addEventListener("click", closePanel);

$("#tagFilter")?.addEventListener("click", () => {
  $$("input[name='excludedGenre']").forEach(input => { input.checked = state.excludedGenres.has(input.value); });
  closePanel();
  $("#genreFilterDialog")?.showModal();
});

$("#saveGenreFilter")?.addEventListener("click", () => {
  state.excludedGenres = new Set($$("input[name='excludedGenre']:checked").map(input => input.value));
  localStorage.setItem("nebula-excluded-genres", JSON.stringify([...state.excludedGenres]));
  $("#genreFilterDialog")?.close();
  renderCatalog();
  showToast("Đã lưu bộ lọc thể loại ẩn.", "success");
});

$("#logoutButton")?.addEventListener("click", async () => {
  try { await fetch("/auth/logout", { method: "POST", credentials: "same-origin" }); } finally { window.location.reload(); }
});

$("#clearFilters")?.addEventListener("click", () => {
  state.filter = "all";
  state.statusFilter = "";
  state.sort = "latest";
  state.query = "";
  if ($("#searchInput")) $("#searchInput").value = "";
  if ($("#statusFilter")) $("#statusFilter").value = "";
  if ($("#sortSelect")) $("#sortSelect").value = "latest";
  renderCatalog();
});

$("#heroRead")?.addEventListener("click", () => showStory(stories[0]));
$$("[data-rank]").forEach(button => button.addEventListener("click", () => { state.rankPeriod = button.dataset.rank; renderRankLists(); }));

$("#chapterSelect")?.addEventListener("change", event => {
  state.currentChapter = Number(event.target.value);
  state.readerPage = 1;
  renderReaderPages();
  updateProgress(state.currentStory.id, state.currentChapter, 1);
});
$("#previousChapter")?.addEventListener("click", () => changeChapter(-1));
$("#nextChapter")?.addEventListener("click", () => changeChapter(1));
$("#readerBookmark")?.addEventListener("click", async () => {
  await toggleBookmark(state.currentStory.id);
  $("#readerBookmark").textContent = state.bookmarks.has(state.currentStory.id) ? "♥" : "♡";
});

const toTop = $("#toTop");
if (toTop) {
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  window.addEventListener("scroll", () => { toTop.hidden = window.scrollY < 500; });
}

$("#enterSite")?.addEventListener("click", () => {
  const answer = $("#ageAnswer")?.value.trim().toLowerCase();
  if (["xanh lá", "xanh la", "green"].includes(answer)) {
    localStorage.setItem("nebula-age-ok", "1");
    const ageGate = $("#ageGate");
    if (ageGate) ageGate.hidden = true;
  } else {
    const ageError = $("#ageError");
    if (ageError) ageError.hidden = false;
  }
});

$("#leaveSite")?.addEventListener("click", () => {
  document.body.innerHTML = "<main class='exit-message'><h1>Hẹn gặp lại.</h1><p>Bạn đã chọn rời khỏi Nebula Comics.</p></main>";
});

if (localStorage.getItem("nebula-age-ok") === "1") {
  const ageGate = $("#ageGate");
  if (ageGate) ageGate.hidden = true;
}

// Add direct Admin Dashboard link in side panel (no insecure hardcoded password)
const sidePanel = $("#sidePanel");
if (sidePanel && !$("#adminDashboardLink")) {
  const hr = sidePanel.querySelector("hr");
  if (hr) {
    const adminLink = document.createElement("a");
    adminLink.className = "panel-button";
    adminLink.id = "adminDashboardLink";
    adminLink.href = "admin.html";
    adminLink.textContent = "⚡ Trang Quản Trị (CMS)";
    sidePanel.insertBefore(adminLink, hr);
  }
}

// Reader Auto-Hide Header & Footer on Scroll
let lastReaderScrollTop = 0;
const readerDialogEl = $("#readerDialog");
if (readerDialogEl) {
  readerDialogEl.addEventListener("scroll", () => {
    const st = readerDialogEl.scrollTop;
    const topBar = $(".reader-top", readerDialogEl);
    const navBar = $(".reader-nav", readerDialogEl);
    if (!topBar || !navBar) return;
    if (st > lastReaderScrollTop && st > 80) {
      topBar.classList.add("is-hidden");
      navBar.classList.add("is-hidden");
    } else {
      topBar.classList.remove("is-hidden");
      navBar.classList.remove("is-hidden");
    }
    lastReaderScrollTop = st <= 0 ? 0 : st;
  });

  readerDialogEl.addEventListener("click", event => {
    if (event.target.closest(".reader-top") || event.target.closest(".reader-nav") || event.target.closest("select") || event.target.closest("button")) return;
    const topBar = $(".reader-top", readerDialogEl);
    const navBar = $(".reader-nav", readerDialogEl);
    if (topBar && navBar) {
      topBar.classList.toggle("is-hidden");
      navBar.classList.toggle("is-hidden");
    }
  });
}

// Initial render + asynchronous backend hydration
renderHome();
renderGenres();
renderCatalog();
renderBookmarks();
renderHistory();
hydrateFromBackend().then(() => loadAccount());
