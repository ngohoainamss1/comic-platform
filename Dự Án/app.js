const defaultStories = [
  { id: 1, title: "Thành phố dưới vệt sao", author: "Minh An", genre: "fantasy", genres: ["Fantasy", "Phiêu lưu"], status: "Đang ra", chapters: 12, views: "18,4k", color: "linear-gradient(145deg,#4b3475,#143b58)", summary: "Một người giao thư trẻ đi tìm nguồn gốc của các bức thư rơi từ bầu trời đêm.", featured: true },
  { id: 2, title: "Ga cuối mùa hạ", author: "Nhi Lam", genre: "slice", genres: ["Đời thường", "Tâm lý"], status: "Hoàn thành", chapters: 28, views: "15,2k", color: "linear-gradient(145deg,#ad526e,#364571)", summary: "Một ga tàu nhỏ, những hành khách lạ và mùa hạ không muốn khép lại.", featured: true },
  { id: 3, title: "Thư viện không có cửa", author: "Hạo Khang", genre: "mystery", genres: ["Bí ẩn", "Fantasy"], status: "Đang ra", chapters: 7, views: "11,8k", color: "linear-gradient(145deg,#294f67,#8d4d80)", summary: "Mỗi cuốn sách ở đây đều mở ra một nơi chưa từng tồn tại trên bản đồ.", featured: true },
  { id: 4, title: "Những người giữ mưa", author: "Linh Trà", genre: "fantasy", genres: ["Fantasy", "Hành động"], status: "Đang ra", chapters: 19, views: "9,4k", color: "linear-gradient(145deg,#2a7280,#56458d)", summary: "Đội tuần tra trẻ bảo vệ cơn mưa cuối cùng của lục địa khô cằn.", featured: true },
  { id: 5, title: "Bản đồ của một ngày mai", author: "Hạ Vy", genre: "slice", genres: ["Đời thường", "Lãng mạn"], status: "Hoàn thành", chapters: 16, views: "7,6k", color: "linear-gradient(145deg,#9c6442,#594274)", summary: "Hai người bạn dùng bản đồ cũ để tìm lại con đường mà họ đã bỏ lỡ.", featured: false },
  { id: 6, title: "Sóng ngầm ở đảo lặng", author: "Quân Tín", genre: "mystery", genres: ["Bí ẩn", "Phiêu lưu"], status: "Đang ra", chapters: 9, views: "6,9k", color: "linear-gradient(145deg,#173a5b,#374477)", summary: "Hòn đảo không xuất hiện trên lịch thủy triều và một tín hiệu phát lúc nửa đêm.", featured: false },
  { id: 7, title: "Người vẽ đường chân trời", author: "Sơn Hà", genre: "fantasy", genres: ["Fantasy", "Đời thường"], status: "Hoàn thành", chapters: 22, views: "5,3k", color: "linear-gradient(145deg,#77517f,#274b61)", summary: "Một họa sĩ nhận ra những bức tranh của mình đang thay đổi thời tiết thật.", featured: false },
  { id: 8, title: "Mật mã hạt dẻ", author: "Tú Nghi", genre: "mystery", genres: ["Bí ẩn", "Đời thường"], status: "Đang ra", chapters: 5, views: "4,8k", color: "linear-gradient(145deg,#735335,#4d4d78)", summary: "Nhóm bạn tìm thấy một hộp thư bí mật trong khu nhà cũ.", featured: false },
  { id: 9, title: "Tiệm trà bên bờ vực", author: "Gia Hân", genre: "slice", genres: ["Đời thường", "Fantasy"], status: "Đang ra", chapters: 14, views: "8,2k", color: "linear-gradient(145deg,#6d3b5b,#384c75)", summary: "Nơi dừng chân cho những lữ khách lỡ bước giữa các chiều không gian.", featured: false },
  { id: 10, title: "Hành trình ngược thời gian", author: "Khải Minh", genre: "fantasy", genres: ["Fantasy", "Hành động"], status: "Hoàn thành", chapters: 30, views: "14,1k", color: "linear-gradient(145deg,#345e78,#784234)", summary: "Sửa chữa quá khứ bằng cái giá của những ký ân quý giá nhất.", featured: false },
  { id: 11, title: "Bản giao hưởng đêm đông", author: "Lan Chi", genre: "mystery", genres: ["Bí ẩn", "Tâm lý"], status: "Đang ra", chapters: 11, views: "6,3k", color: "linear-gradient(145deg,#413478,#34786d)", summary: "Giai điệu kỳ lạ vang lên mỗi khi tuyết bắt đầu rơi dày đặc.", featured: false },
  { id: 12, title: "Kẻ săn mây", author: "Hoàng Long", genre: "fantasy", genres: ["Phiêu lưu", "Fantasy"], status: "Đang ra", chapters: 25, views: "12,9k", color: "linear-gradient(145deg,#2d6878,#786d2d)", summary: "Bay qua những tầng mây bão để tìm kiếm vương quốc đã mất tích.", featured: false },
  { id: 13, title: "Hành tinh cô độc", author: "Gia Huy", genre: "fantasy", genres: ["Fantasy", "Khoa học viễn tưởng"], status: "Đang ra", chapters: 2, views: "1,2k", color: "linear-gradient(145deg,#324158,#6f4370)", summary: "Cuộc phiêu lưu tìm kiếm sự sống trên hành tinh xa xôi.", featured: true }
];

const adminSavedSeries = JSON.parse(localStorage.getItem("nebula_admin_series"));
const stories = adminSavedSeries ? adminSavedSeries.map((s, idx) => ({
  id: s.id || idx + 1,
  title: s.title,
  author: s.author || "Sưu tầm",
  genre: (s.genres && s.genres[0]) ? s.genres[0].toLowerCase() : "fantasy",
  genres: s.genres || ["Fantasy"],
  status: s.status || "Đang ra",
  chapters: s.chapters || 12,
  views: "10,2k",
  color: s.cover || "linear-gradient(145deg,#4b3475,#143b58)",
  summary: s.summary || "Bộ truyện được cập nhật từ hệ thống quản trị.",
  featured: idx < 4
})) : defaultStories;

const comments = [
  { name: "Bình An", text: "Không khí của chương mới rất cuốn, chờ chuyến tàu tiếp theo!", time: "8 phút" },
  { name: "Nami", text: "Mình thích cách tác giả dùng màu để kể chuyện.", time: "24 phút" },
  { name: "Quỳnh", text: "Đã lưu vào tủ truyện để đọc cuối tuần.", time: "1 giờ" }
];

const urlParams = new URLSearchParams(window.location.search);
const initialFilter = urlParams.get("filter") || "all";

const state = {
  filter: initialFilter,
  query: "",
  rankPeriod: "week",
  bookmarks: new Set(JSON.parse(localStorage.getItem("nebula-bookmarks") || "[1,3]")),
  history: JSON.parse(localStorage.getItem("nebula-history") || "[{\"id\":2,\"chapter\":9,\"page\":4}]"),
  excludedGenres: new Set(JSON.parse(localStorage.getItem("nebula-excluded-genres") || "[]")),
  currentStory: null,
  currentChapter: 1
};

let searchDebounce;

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const storyById = id => stories.find(story => story.id === Number(id));
const escapeHtml = value => String(value).replace(/[&<>'"]/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;" }[char]));

function coverStyle(story) { return `style="--cover:${story.color}"`; }
function card(story) {
  return `<article class="story-card" data-story="${story.id}" tabindex="0" role="button" aria-label="Mở ${escapeHtml(story.title)}">
    <div class="cover" ${coverStyle(story)}><span class="cover-label">Chương ${story.chapters}</span></div>
    <div class="story-card__body"><h3>${escapeHtml(story.title)}</h3><div class="meta"><span class="tag">${escapeHtml(story.genres[0])}</span><span>◉ ${story.views}</span></div></div>
  </article>`;
}

function renderHome() {
  const featuredRail = $("#featuredRail");
  if (featuredRail) featuredRail.innerHTML = stories.filter(story => story.featured).map(card).join("");
  const newGrid = $("#newGrid");
  if (newGrid) newGrid.innerHTML = stories.slice(4, 12).map(card).join("");
  renderRankLists();
  const commentList = $("#commentList");
  if (commentList) commentList.innerHTML = comments.map(comment => `<article class="comment"><span class="avatar">${comment.name.slice(0, 1)}</span><div><small>${escapeHtml(comment.name)} · ${comment.time}</small><p>${escapeHtml(comment.text)}</p></div></article>`).join("");
}

function rankedStories(period = state.rankPeriod) {
  const sets = { week: [1, 2, 3, 4, 5, 10], month: [3, 1, 6, 2, 7, 12], all: [2, 1, 4, 3, 5, 6, 7, 8, 10, 12] };
  return (sets[period] || sets.week).map(storyById).filter(Boolean);
}

function rankMarkup(period) {
  return rankedStories(period).map((story, index) => `<li class="rank-item" data-story="${story.id}" role="button" tabindex="0"><span class="rank-thumb" ${coverStyle(story)}></span><span class="rank-name">${escapeHtml(story.title)}</span><span class="rank-stat">◉ ${index === 0 ? "3,742" : (2412 - index * 171).toLocaleString("vi-VN")}</span></li>`).join("");
}

function renderRankLists() {
  const rankList = $("#rankList");
  if (rankList) rankList.innerHTML = rankMarkup(state.rankPeriod);
  const leaderboardList = $("#leaderboardList");
  if (leaderboardList) leaderboardList.innerHTML = rankMarkup(state.rankPeriod);
  $$("[data-rank]").forEach(tab => tab.classList.toggle("is-active", tab.dataset.rank === state.rankPeriod));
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
  return stories.filter(story => {
    let matchesFilter = true;
    if (state.filter === "all") {
      matchesFilter = true;
    } else if (state.filter === "completed") {
      matchesFilter = story.status === "Hoàn thành";
    } else {
      matchesFilter = (story.genres || []).includes(state.filter) || story.genre === state.filter;
    }
    const haystack = `${story.title} ${story.author} ${story.genres.join(" ")}`.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const isExcluded = story.genres.some(genre => state.excludedGenres.has(genre));
    return matchesFilter && !isExcluded && haystack.includes(query);
  });
}

function renderCatalog() {
  const catalogGrid = $("#catalogGrid");
  if (!catalogGrid) return;
  const results = filteredStories();
  catalogGrid.innerHTML = results.length ? results.map(card).join("") : `<p class="empty-state">Không có truyện phù hợp. Hãy thử đổi từ khóa hoặc bộ lọc.</p>`;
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
    <button class="genre-option ${state.filter === 'all' ? 'is-active' : ''}" data-filter="all">⚡ Tất cả truyện <span>${stories.length}</span></button>
    <button class="genre-option ${state.filter === 'completed' ? 'is-active' : ''}" data-filter="completed">✅ Hoàn thành <span>${completedCount}</span></button>
  `;

  dynamicGenres.forEach(([genreName, count]) => {
    const isActive = state.filter === genreName;
    html += `<button class="genre-option ${isActive ? 'is-active' : ''}" data-filter="${escapeHtml(genreName)}">🏷️ ${escapeHtml(genreName)} <span>${count}</span></button>`;
  });

  genreList.innerHTML = html;

  const genreIndex = $("#genreIndex");
  if (genreIndex) {
    const letters = [...new Set(dynamicGenres.map(([name]) => name.normalize("NFD").replace(/[\u0300-\u036f]/g, "").charAt(0).toUpperCase()))].sort();
    genreIndex.innerHTML = letters.map(letter => `<button data-letter="${letter}" aria-label="Lọc thể loại bắt đầu bằng ${letter}">${letter}</button>`).join("");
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

function showStory(story) {
  state.currentStory = story;
  const isBookmarked = state.bookmarks.has(story.id);
  const progress = state.history.find(item => item.id === story.id);
  const continueButton = progress ? `<button class="button" data-read-story="${story.id}" data-chapter="${progress.chapter}">Đọc tiếp · Chương ${progress.chapter}</button>` : "";
  $("#storyDetail").innerHTML = `<div class="detail"><div class="cover" ${coverStyle(story)}><span class="cover-label">${story.status}</span></div><div><p class="eyebrow">${escapeHtml(story.author)}</p><h2>${escapeHtml(story.title)}</h2><div class="detail-tags">${story.genres.map(genre => `<span>${escapeHtml(genre)}</span>`).join("")}</div><p>${escapeHtml(story.summary)}</p><div class="hero-actions">${continueButton}<button class="button ${progress ? "button--ghost" : ""}" data-read-story="${story.id}">Đọc từ đầu</button><button class="button button--ghost" data-bookmark="${story.id}">${isBookmarked ? "♥ Đã lưu" : "♡ Lưu vào tủ"}</button></div><div class="chapter-list">${Array.from({ length: Math.min(story.chapters, 6) }, (_, index) => { const chapter = story.chapters - index; return `<button class="chapter-button" data-read-story="${story.id}" data-chapter="${chapter}"><span>Chương ${chapter}: ${chapter === story.chapters ? "Khởi đầu hành trình" : "Diễn biến tiếp theo"}</span><span>→</span></button>`; }).join("")}</div></div></div>`;
  $("#storyDialog").showModal();
}

function saveBookmarks() { localStorage.setItem("nebula-bookmarks", JSON.stringify([...state.bookmarks])); }
function toggleBookmark(id) {
  if (state.bookmarks.has(id)) state.bookmarks.delete(id); else state.bookmarks.add(id);
  saveBookmarks();
  if (state.currentStory?.id === id && $("#storyDialog").open) showStory(state.currentStory);
  renderBookmarks();
}
function renderBookmarks() {
  const bookmarkGrid = $("#bookmarkGrid");
  if (!bookmarkGrid) return;
  const selected = stories.filter(story => state.bookmarks.has(story.id));
  bookmarkGrid.innerHTML = selected.length ? selected.map(card).join("") : `<p class="empty-state">Tủ truyện đang trống. Hãy lưu một truyện để đọc sau.</p>`;
}
function renderHistory() {
  const historyGrid = $("#historyGrid");
  if (!historyGrid) return;
  const history = state.history.map(item => ({ ...item, story: storyById(item.id) })).filter(item => item.story);
  historyGrid.innerHTML = history.length ? history.map(item => `<article class="history-item" data-story="${item.story.id}" tabindex="0"><span class="rank-thumb" ${coverStyle(item.story)}></span><div><strong>${escapeHtml(item.story.title)}</strong><p>Chương ${item.chapter} · Trang ${item.page}</p><div class="progress"><span style="width:${Math.round(item.page / 8 * 100)}%"></span></div></div></article>`).join("") : `<p class="empty-state">Bạn chưa đọc truyện nào trên thiết bị này.</p>`;
}

function openReader(story, chapter = 1) {
  state.currentStory = story; state.currentChapter = Number(chapter);
  const storyDialog = $("#storyDialog");
  if (storyDialog && storyDialog.open) storyDialog.close();
  $("#readerTitle").textContent = `${story.title} — Chương ${state.currentChapter}`;
  $("#chapterSelect").innerHTML = Array.from({ length: story.chapters }, (_, index) => `<option value="${index + 1}" ${index + 1 === state.currentChapter ? "selected" : ""}>Chương ${index + 1}</option>`).join("");
  $("#readerBookmark").textContent = state.bookmarks.has(story.id) ? "♥" : "♡";
  renderReaderPages();
  $("#readerDialog").showModal();
  $("#readerDialog").scrollTo({ top: 0 });
  updateProgress(story.id, state.currentChapter, 1);
}

function renderReaderPages() {
  const story = state.currentStory;
  const pageCount = 8;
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
  $("#readerPages").innerHTML = Array.from({ length: pageCount }, (_, index) => {
    const bg = gradients[index % gradients.length];
    return `<div class="reader-page" style="--page:${bg}"><span>${escapeHtml(story.title)} · Chương ${state.currentChapter} · Trang ${index + 1}/${pageCount}</span></div>`;
  }).join("");
  $("#readerTitle").textContent = `${story.title} — Chương ${state.currentChapter}`;
  const readerDialog = $("#readerDialog");
  if (readerDialog && readerDialog.open) requestAnimationFrame(() => readerDialog.scrollTo({ top: 0, behavior: "smooth" }));
}

function updateProgress(id, chapter, page) {
  state.history = [{ id, chapter, page }, ...state.history.filter(item => item.id !== id)].slice(0, 8);
  localStorage.setItem("nebula-history", JSON.stringify(state.history));
}

function changeChapter(next) {
  const max = state.currentStory.chapters;
  state.currentChapter = Math.min(max, Math.max(1, state.currentChapter + next));
  $("#chapterSelect").value = state.currentChapter;
  renderReaderPages(); updateProgress(state.currentStory.id, state.currentChapter, 1);
}

async function loadAccount() {
  try {
    const response = await fetch("/auth/me", { credentials: "same-origin" });
    if (!response.ok || !response.headers.get("content-type")?.includes("application/json")) return;
    const { data } = await response.json();
    
    if (data?.authenticated) {
      $("#googleLogin").hidden = true;
      $("#accountStatus").textContent = `Tài khoản: ${data.handle} (${data.role === 'admin' ? 'Quản trị viên' : 'Độc giả'})`;
      $("#accountStatus").hidden = false;
      $("#logoutButton").hidden = false;
    } else {
      $("#accountStatus").textContent = `Trạng thái: Khách vãng lai (Guest)`;
      $("#accountStatus").hidden = false;
    }
    
    const adminImportBtn = $("#adminImportBtn");
    if (adminImportBtn) {
      adminImportBtn.style.display = data?.role === 'admin' ? "block" : "none";
    }
  } catch { 
    const adminImportBtn = $("#adminImportBtn");
    if (adminImportBtn) adminImportBtn.style.display = "block"; 
  }
}

function randomStory() { return stories[Math.floor(Math.random() * stories.length)]; }
function closePanel() { $("#sidePanel").classList.remove("is-open"); $("#sidePanel").setAttribute("aria-hidden", "true"); $("#scrim").hidden = true; $("#menuToggle").setAttribute("aria-expanded", "false"); }
function openPanel() { $("#sidePanel").classList.add("is-open"); $("#sidePanel").setAttribute("aria-hidden", "false"); $("#scrim").hidden = false; $("#menuToggle").setAttribute("aria-expanded", "true"); }

document.addEventListener("click", event => {
  const cardElement = event.target.closest("[data-story]");
  if (cardElement) showStory(storyById(cardElement.dataset.story));
  const filter = event.target.closest("[data-filter]");
  if (filter) {
    state.filter = filter.dataset.filter;
    if ($("#catalogGrid")) { renderCatalog(); } else { window.location.href = `catalog.html?filter=${encodeURIComponent(state.filter)}`; }
  }
  const genreLetter = event.target.closest("[data-letter]");
  if (genreLetter) {
    const genre = $(`.genre-option[data-letter="${genreLetter.dataset.letter}"]`);
    if (genre) { state.filter = genre.dataset.filter; renderCatalog(); genre.focus(); }
  }
  const bookmark = event.target.closest("[data-bookmark]");
  if (bookmark) toggleBookmark(Number(bookmark.dataset.bookmark));
  const reader = event.target.closest("[data-read-story]");
  if (reader) openReader(storyById(reader.dataset.readStory), reader.dataset.chapter || 1);
  if (event.target.matches("[data-close-dialog]")) $("#storyDialog").close();
  if (event.target.matches("[data-close-reader]")) $("#readerDialog").close();
  if (event.target.matches("[data-action='random']") || event.target.id === "heroRandom") { event.preventDefault(); closePanel(); showStory(randomStory()); }
  if (event.target.matches("[data-action='focus-search']")) { event.preventDefault(); closePanel(); const searchArea = $("#searchArea"); if(searchArea) searchArea.hidden = false; $("#searchInput").focus(); }
  if (event.target.matches("[data-action='puzzle']")) { event.preventDefault(); closePanel(); alert("Minigame trò chơi xếp hình minh họa (tính năng phụ trợ từ ảnh mẫu)."); }
  if (event.target.matches("[data-action='store']")) { event.preventDefault(); closePanel(); alert("Cửa hàng vật phẩm / hỗ trợ độc giả (tính năng phụ trợ từ ảnh mẫu)."); }
  if (event.target.matches("[data-action='open-comments']")) { alert("Bình luận demo đang hiển thị trên trang chủ. Bản backend sẽ có form gửi và hàng đợi kiểm duyệt."); }
});

document.addEventListener("keydown", event => {
  if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-story]")) { event.preventDefault(); showStory(storyById(event.target.dataset.story)); }
  const readerDialog = $("#readerDialog");
  if (readerDialog && readerDialog.open && !event.altKey && !event.ctrlKey && !event.metaKey && !["SELECT", "INPUT", "TEXTAREA"].includes(event.target.tagName)) {
    if (event.key === "ArrowLeft") { event.preventDefault(); changeChapter(-1); }
    if (event.key === "ArrowRight") { event.preventDefault(); changeChapter(1); }
  }
  if (event.key === "Escape") closePanel();
});

const searchToggle = $("#searchToggle");
if (searchToggle) searchToggle.addEventListener("click", () => { const sa = $("#searchArea"); if(sa) sa.hidden = false; $("#searchInput").focus(); });
const searchClose = $("#searchClose");
if (searchClose) searchClose.addEventListener("click", () => { const sa = $("#searchArea"); if(sa) sa.hidden = true; });
const searchInput = $("#searchInput");
if (searchInput) {
  searchInput.addEventListener("input", event => {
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
}

const menuToggle = $("#menuToggle");
if (menuToggle) menuToggle.addEventListener("click", openPanel);
const menuClose = $("#menuClose");
if (menuClose) menuClose.addEventListener("click", closePanel);
const scrim = $("#scrim");
if (scrim) scrim.addEventListener("click", closePanel);

const tagFilter = $("#tagFilter");
if (tagFilter) tagFilter.addEventListener("click", () => {
  $$("input[name='excludedGenre']").forEach(input => { input.checked = state.excludedGenres.has(input.value); });
  closePanel();
  const gfd = $("#genreFilterDialog");
  if(gfd) gfd.showModal();
});

const saveGenreFilter = $("#saveGenreFilter");
if (saveGenreFilter) saveGenreFilter.addEventListener("click", () => {
  state.excludedGenres = new Set($$("input[name='excludedGenre']:checked").map(input => input.value));
  localStorage.setItem("nebula-excluded-genres", JSON.stringify([...state.excludedGenres]));
  const gfd = $("#genreFilterDialog");
  if(gfd) gfd.close();
  renderCatalog();
});

const logoutButton = $("#logoutButton");
if (logoutButton) logoutButton.addEventListener("click", async () => {
  try { await fetch("/auth/logout", { method: "POST", credentials: "same-origin" }); } finally { window.location.reload(); }
});

const clearFilters = $("#clearFilters");
if (clearFilters) clearFilters.addEventListener("click", () => { state.filter = "all"; state.query = ""; const si = $("#searchInput"); if(si) si.value = ""; renderCatalog(); });

const heroRead = $("#heroRead");
if (heroRead) heroRead.addEventListener("click", () => showStory(stories[0]));

$$("[data-rank]").forEach(button => button.addEventListener("click", () => { state.rankPeriod = button.dataset.rank; renderRankLists(); }));

const chapterSelect = $("#chapterSelect");
if (chapterSelect) chapterSelect.addEventListener("change", event => { state.currentChapter = Number(event.target.value); renderReaderPages(); updateProgress(state.currentStory.id, state.currentChapter, 1); });

const previousChapter = $("#previousChapter");
if (previousChapter) previousChapter.addEventListener("click", () => changeChapter(-1));
const nextChapter = $("#nextChapter");
if (nextChapter) nextChapter.addEventListener("click", () => changeChapter(1));

const readerBookmark = $("#readerBookmark");
if (readerBookmark) readerBookmark.addEventListener("click", () => { toggleBookmark(state.currentStory.id); readerBookmark.textContent = state.bookmarks.has(state.currentStory.id) ? "♥" : "♡"; });

const toTop = $("#toTop");
if (toTop) {
  toTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  window.addEventListener("scroll", () => { toTop.hidden = window.scrollY < 500; });
}

const enterSite = $("#enterSite");
if (enterSite) {
  enterSite.addEventListener("click", () => {
    const answer = $("#ageAnswer").value.trim().toLowerCase();
    if (["xanh lá", "xanh la", "green"].includes(answer)) {
      localStorage.setItem("nebula-age-ok", "1");
      const ageGate = $("#ageGate");
      if(ageGate) ageGate.hidden = true;
    } else {
      const ageError = $("#ageError");
      if(ageError) ageError.hidden = false;
    }
  });
}

const leaveSite = $("#leaveSite");
if (leaveSite) {
  leaveSite.addEventListener("click", () => {
    document.body.innerHTML = "<main class='exit-message'><h1>Hẹn gặp lại.</h1><p>Bạn đã chọn rời khỏi Nebula Comics.</p></main>";
  });
}

if (localStorage.getItem("nebula-age-ok") === "1") {
  const ageGate = $("#ageGate");
  if(ageGate) ageGate.hidden = true;
}

// Initialize based on available DOM elements
renderHome();
renderGenres();
renderCatalog();
renderBookmarks();
renderHistory();
loadAccount();

// --- Admin Importer / Web Scraper Simulation Tool ---
const sidePanel = $("#sidePanel");
if (sidePanel) {
  const hr = sidePanel.querySelector("hr");
  if (hr) {
    const importBtn = document.createElement("a");
    importBtn.className = "panel-button";
    importBtn.id = "adminImportBtn";
    importBtn.href = "admin.html";
    importBtn.textContent = "⚡ Trang Quản Trị (Admin Dashboard)";
    sidePanel.insertBefore(importBtn, hr);
  }
}

const modalHtml = `
<dialog id="adminImportDialog" class="filter-dialog">
  <form method="dialog">
    <h2>⚡ Công cụ quét &amp; đồng bộ truyện</h2>
    <p>Nhập URL trang nguồn hoặc API Feed từ trang web khác để hệ thống phân tích, quét metadata và copy về cơ sở dữ liệu của bạn.</p>
    <label class="gate-label" for="importUrlInput">URL trang nguồn hoặc API</label>
    <input id="importUrlInput" type="text" placeholder="https://example.com/manga/ten-truyen" style="width:100%; margin-top:6px; padding:11px; border:1px solid var(--line); border-radius:10px; background:var(--surface-2); color:#fff; font-size:0.9rem;" />
    <div style="margin-top:14px;">
      <label style="font-size:0.86rem; display:flex; align-items:center; gap:8px; cursor:pointer;"><input type="checkbox" id="autoSyncImages" checked /> Tự động tải và đồng bộ ảnh bìa/chương về R2 Storage</label>
    </div>
    <div class="dialog-actions" style="margin-top:20px;">
      <button class="button button--ghost" value="cancel">Hủy</button>
      <button class="button" type="button" id="startScrapeBtn">Bắt đầu quét &amp; Copy</button>
    </div>
    <div id="scrapeResult" style="margin-top:14px; font-size:0.88rem; color:var(--cyan); font-weight:600;" hidden></div>
  </form>
</dialog>
`;
document.body.insertAdjacentHTML("beforeend", modalHtml);

const adminImportBtn = $("#adminImportBtn");
const adminImportDialog = $("#adminImportDialog");
const startScrapeBtn = $("#startScrapeBtn");
const importUrlInput = $("#importUrlInput");
const scrapeResult = $("#scrapeResult");

if (adminImportBtn && adminImportDialog) {
  adminImportBtn.addEventListener("click", () => {
    closePanel();
    const isAdmin = localStorage.getItem("nebula-admin-auth") === "true";
    if (!isAdmin) {
      const passcode = prompt("🔐 Yêu cầu quyền Quản trị viên (Admin):\nNhập mật khẩu quản trị:");
      if (passcode === "admin123") {
        localStorage.setItem("nebula-admin-auth", "true");
        alert("Xác thực Admin thành công!");
        adminImportDialog.showModal();
      } else if (passcode !== null) {
        alert("Mật khẩu Admin không chính xác!");
      }
    } else {
      adminImportDialog.showModal();
    }
  });
}

if (startScrapeBtn) {
  startScrapeBtn.addEventListener("click", () => {
    const url = importUrlInput.value.trim();
    if (!url) {
      alert("Vui lòng nhập URL trang nguồn!");
      return;
    }
    scrapeResult.hidden = false;
    scrapeResult.textContent = "⏳ Đang kết nối và quét dữ liệu từ URL...";
    setTimeout(() => {
      scrapeResult.textContent = "🔍 Đang phân tích metadata, cấu trúc chương và tải ảnh...";
      setTimeout(() => {
        const newStoryId = stories.length + 1;
        const newTitle = "Truyện quét từ web: " + url.replace(/^https?:\/\//, "").split("/")[0];
        stories.unshift({
          id: newStoryId,
          title: newTitle,
          author: "Sưu tầm từ Web",
          genre: "fantasy",
          genres: ["Fantasy", "Phiêu lưu"],
          status: "Đang ra",
          chapters: 15,
          views: "3,4k",
          color: "linear-gradient(145deg,#2b5876,#4e4376)",
          summary: "Bộ truyện này vừa được quét và đồng bộ thành công từ nguồn bên ngoài vào hệ thống của bạn.",
          featured: true
        });
        scrapeResult.textContent = "✅ Quét thành công! Đã copy bộ truyện vào hệ thống.";
        setTimeout(() => {
          adminImportDialog.close();
          scrapeResult.hidden = true;
          importUrlInput.value = "";
          renderHome();
          renderCatalog();
          alert("Đã đồng bộ truyện mới thành công từ trang web khác vào danh mục của bạn!");
        }, 1200);
      }, 1200);
    }, 1000);
  });
}

// --- Reader Auto-Hide Header & Footer on Scroll ---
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