import { Hono } from 'hono';
import type { Env } from '../types';

const STATIC_COMICS = [{"id": 1, "slug": "co-be-hang-xom-co-ve-thich-toi-nen-toi-da-thu-bien-em-ay-thanh-thu-cung-tap-mini-1", "title": "Cô bé hàng xóm có vẻ thích tôi nên tôi đã thử biến em ấy thành thú cưng. ~tập mini 1~", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:24"}, {"id": 2, "slug": "the-new-survivor-hanh-trinh-sinh-ton", "title": "The New Survivor - Hành Trình Sinh Tồn", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:25"}, {"id": 3, "slug": "tap-truyen-khong-loi-cua-smhtn", "title": "Tập truyện không lời của nhiều tác giả", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:25"}, {"id": 4, "slug": "siu-ngonnnn", "title": "Siu ngonnnn", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:25"}, {"id": 5, "slug": "bua-an-bat-ngo-cua-soi", "title": "[nekko] Bữa ăn bất ngờ của sói", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:26"}, {"id": 6, "slug": "tai-men-say-va-mua-he", "title": "Tại men say và mùa hè", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:26"}, {"id": 7, "slug": "tong-hop-truyen-meo-tra-xanh", "title": "Tổng hợp \"Truyện Mèo Trà Xanh\"", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:27"}, {"id": 8, "slug": "nu-hon-cua-cai-chet", "title": "Nụ hôn của cái chết", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:27"}, {"id": 9, "slug": "co-nang-ngoc-nghech-ay-cau-chuyen-ve-viec-toi-bi-chieu-hu-boi-co-the-quyen-ru-cua-co-chi-gai-ngoc-nghech-luon-nuong-chieu-toi", "title": "Cô nàng ngốc nghếch ấy – Câu chuyện về việc tôi bị chiều hư bởi cơ thể quyến rũ của cô chị gái ngốc nghếch, luôn nuông chiều tôi", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:28"}, {"id": 10, "slug": "phai-nghiem-khac-day-bao-dua-em-gai-dang-ghet-nay-3640", "title": "Phải nghiêm khắc dạy bảo đứa em gái đáng ghét này 36–40", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:32"}, {"id": 11, "slug": "co-nang-gyaru-yeu-don-phuong-mai-chang-thanh-cu-khong-ngung-treu-choc-num-vu-iramura-kun", "title": "Cô nàng Gyaru yêu đơn phương mãi chẳng thành, cứ không ngừng trêu chọc núm vú Iramura-kun!", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:32"}, {"id": 12, "slug": "cu-lam-di-do-con-gai-nha-giau-ngu-ngoc-dam-dang-chuyen-duong-nhien-la-mot-tieu-thu-giau-co-nhu-toi-se-co-duoc-thu-minh-muon-voi-mot-thuong-dan-co-cua-quy-khung", "title": "Cứ làm đi, đồ con gái nhà giàu ngu ngốc dâm đãng! ~Chuyện đương nhiên là một tiểu thư giàu có như tôi sẽ có được thứ mình muốn với một thường dân có \"của quý\" khủng!~", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:33"}, {"id": 13, "slug": "lam-cho-mot-nguoi-phu-nu-da-ket-hon-co-thai", "title": "Làm cho một người phụ nữ đã kết hôn có thai", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:33"}, {"id": 14, "slug": "hametorare-full-color", "title": "Hametorare (Full Color)", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:33"}, {"id": 15, "slug": "takuran-no-musume", "title": "Đứa con gái \"đổ vỏ \"", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:34"}, {"id": 16, "slug": "dekaketsu-powerhara-tenchou-ni-shiboraretai-i-want-my-thick-power-tripping-manager-to-wring-me-dry", "title": "Tôi muốn bị Quản lí đít bự vắt đến khô !", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:34"}, {"id": 17, "slug": "godzilla-gamera-einherjar-daiguuzou-souinkou", "title": "Godzilla Gamera Einherjar Daiguuzou Souinkou", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:34"}, {"id": 18, "slug": "co-nang-ban-sua-1-5", "title": "Cô nàng bán sữa 1-5", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:39"}, {"id": 19, "slug": "bi-kich-tinh-yeu-bi-ngan-can-cua-cau-dong-nghiep-xinh-dep", "title": "Bi Kịch Tình Yêu Bị Ngăn Cản Của Cậu Đồng Nghiệp Xinh Đẹp", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:39"}, {"id": 20, "slug": "thoi-mien-vtuber-2", "title": "Thôi Miên Vtuber 2", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:44"}, {"id": 21, "slug": "thuan-hoa-chi-ke-cua-toi", "title": "Thuần Hóa Chị Kế Của Tôi", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:45"}, {"id": 22, "slug": "mizukagami-no-magnolia-2", "title": "Mizukagami no Magnolia", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:50"}, {"id": 23, "slug": "bi-nhot-trong-can-phong-khong-the-thoat-ra-neu-khong-quan-he-tinh-duc-voi-co-ban-thuo-nho-ma-truoc-gio-toi-chua-tung-coi-la-con-gai", "title": "Bị nhốt trong căn phòng không thể thoát ra nếu không quan hệ tình dục với cô bạn thuở nhỏ mà trước giờ tôi chưa từng coi là con gái", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:51"}, {"id": 24, "slug": "smoking-hypnosis", "title": "Smoking Hypnosis", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:51"}, {"id": 25, "slug": "real-no-watashi-ni-supercha-shite", "title": "Real no Watashi ni SuperCha Shite!", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:52"}, {"id": 26, "slug": "18master-me-harumi", "title": "[18master] Mẹ Harumi", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:52"}, {"id": 27, "slug": "songen-o-sutete-mazo-mesu-onaho-ni-narisagacchau-spa-chan", "title": "Songen o Sutete Mazo Mesu Onaho Ni Narisagacchau spa-chan", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:53"}, {"id": 28, "slug": "quynh-minh-than-nu-luctu-long", "title": "Quỳnh Minh Thần Nữ Lục(Tù Long)", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:53"}, {"id": 29, "slug": "levechi-na-swapping-full-color-khong-che", "title": "LeveChi na Swapping Full Color + Không che", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:53"}, {"id": 30, "slug": "mot-vai-tro-moi", "title": "Một vai trò mới", "description": "", "cover_url": "", "status": "ongoing", "views_day": 100, "views_week": 500, "views_month": 2000, "views_total": 5000, "rating_avg": 5.0, "updated_at": "2026-12-13 09:41:54"}];

export const apiRoutes = new Hono<{ Bindings: Env }>();

apiRoutes.get('/settings/public', (c) => {
  return c.json({
    success: true,
    data: {
      site_name: 'VinaReader',
      announcement_enabled: '0',
      announcement_text: '',
      maintenance_mode: '0',
    }
  });
});

apiRoutes.get('/genres', (c) => {
  return c.json({
    success: true,
    data: [
      { id: 1, slug: 'oneshot', name: 'OneShot', comic_count: 30 },
      { id: 2, slug: 'ahegao', name: 'Ahegao', comic_count: 25 },
      { id: 3, slug: 'big-boobs', name: 'Big Boobs', comic_count: 28 },
      { id: 4, slug: 'uncensored', name: 'Uncensored', comic_count: 20 },
      { id: 5, slug: '3d-hentai', name: '3D Hentai', comic_count: 15 }
    ]
  });
});

apiRoutes.get('/comics', (c) => {
  const q = (c.req.query('q') || '').trim().toLowerCase();
  let items = STATIC_COMICS;
  if (q) {
    items = items.filter(item => item.title.toLowerCase().includes(q) || item.slug.includes(q));
  }
  return c.json({
    success: true,
    data: items,
    pagination: { page: 1, limit: 24, total: items.length, totalPages: 1 }
  });
});

apiRoutes.get('/comics/:slug', async (c) => {
  const slug = c.req.param('slug');
  const comic = STATIC_COMICS.find(item => item.slug === slug) || STATIC_COMICS[0];
  return c.json({
    success: true,
    data: {
      ...comic,
      alt_titles: 'Alternatives',
      rating_count: 10,
      genres: [{ id: 1, slug: 'oneshot', name: 'OneShot' }],
      chapters: [
        { id: 1, chapter_number: 1, title: 'Chap 1', views: 1000, created_at: '2026-12-13 00:00:00' }
      ],
      same_author_comics: []
    }
  });
});

apiRoutes.get('/chapters/:id/pages', async (c) => {
  return c.json({
    success: true,
    data: {
      chapter: { id: 1, comic_id: 1, chapter_number: 1, title: 'Chap 1', comic_slug: 'siu-ngonnnn', comic_title: 'Siu ngonnnn' },
      prev_chapter: null,
      next_chapter: null,
      pages: [
        { index: 0, url: 'https://vnht.vinahentai.love/manga-images/c4e7ee8d-e242-48b7-bf23-576effd58639-1796805754484-5401f205.webp', width: 1000, height: 1400 },
        { index: 1, url: 'https://vnht.vinahentai.love/manga-images/1355626-1-__p1-1796805762922-5559a670.webp', width: 1000, height: 1400 },
        { index: 2, url: 'https://vnht.vinahentai.love/manga-images/1355626-1-__p2-1796805764765-a09674a1.webp', width: 1000, height: 1400 }
      ],
      all_chapters: [{ id: 1, chapter_number: 1, title: 'Chap 1' }],
      recommended_comics: []
    }
  });
});

apiRoutes.get('/leaderboard/:category', (c) => {
  return c.json({
    success: true,
    data: {
      category: c.req.param('category'),
      period: 'daily',
      items: STATIC_COMICS.slice(0, 10).map((item, idx) => ({ ...item, views: 1000 - idx * 50, likes_count: 100 - idx })),
      pagination: { page: 1, limit: 30, total: 10, totalPages: 1, startRank: 1 }
    }
  });
});

apiRoutes.get('/spotlights', (c) => {
  return c.json({ success: true, data: [] });
});
