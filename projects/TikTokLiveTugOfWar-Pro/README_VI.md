# 🎮 TikTokLiveTugOfWar-Pro: Hướng Dẫn Kỹ Thuật & Vận Hành Toàn Diện

## 1. Giới thiệu Dự án
**TikTokLiveTugOfWar-Pro** là hệ thống game tương tác trực tiếp trên TikTok Live (thể loại kéo co / Tàu Hỏa / Sơn Tinh Thủy Tinh) dành cho các Streamer. Người xem tương tác bằng cách gửi quà (Hoa hồng, Kem, Tên lửa, Vũ trụ) và bình luận, tạo ra lực vật lý đẩy đoàn tàu hoặc nhân vật qua lại trên thanh tiến trình từ `0m` đến `40,000m`.

---

## 2. Kiến trúc Hệ thống & Sơ đồ Luồng Dữ liệu

```mermaid
flowchart TD
    TikTok[TikTok Live Webcast API] -->|WebSocket / Long Polling| Connector[TikTok Listener Service]
    Connector -->|Sự kiện Tặng quà / Chat| Backend[Node.js + Socket.io Server]
    Backend -->|60Hz Physics Tick| Redis[(Redis Fast State Store)]
    Backend -->|Lưu trữ Trận đấu & Gifter| PG[(PostgreSQL + Prisma)]
    Backend -->|WebSocket Delta Sync| Frontend[Phaser 3 + React 18 Browser Source]
    Frontend -->|Render Giao diện HUD & Hiệu ứng VFX| OBS[OBS Studio Browser Source]
```

---

## 3. Cấu trúc Thư mục Dự án
```
TikTokLiveTugOfWar-Pro/
├── README.md
├── README_VI.md
├── docker-compose.yml
├── backend/
│   ├── package.json
│   ├── Dockerfile
│   ├── prisma/
│   │   └── schema.prisma
│   └── src/
│       ├── server.js
│       ├── engine/
│       │   └── BattlePhysicsEngine.ts
│       └── services/
│           ├── tiktok_listener.js
│           ├── skill_effects.js
│           └── db_service.js
├── frontend/
│   ├── package.json
│   ├── Dockerfile
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── AdminDashboard.jsx
│       └── scenes/
│           └── GameScene.js
└── tests/
    └── BattlePhysicsEngine.test.ts
```

---

## 4. Hướng dẫn Cài đặt & Chạy Thực tế

### Bước 1: Khởi động Dịch vụ Docker (Redis & PostgreSQL)
```bash
docker-compose up -d
```

### Bước 2: Cài đặt và Chạy Backend
```bash
cd backend
npm install
npx prisma db push
npm run dev
```

### Bước 3: Cài đặt và Chạy Frontend / OBS Overlay
```bash
cd frontend
npm install
npm run dev
```
Truy cập `http://localhost:3000` để xem giao diện game hoặc thêm vào OBS Studio dưới dạng **Browser Source** (Độ phân giải: `1920x1080`, bật trong suốt).

---

## 5. Cơ chế Kỹ năng Đặc biệt (Skill Effects)
- **Hoa hồng (Rose - 1 Diamond)**: Đẩy lực cơ bản `+10N`, tăng stack thông thường.
- **Kem (Ice Cream - 10 Diamonds)**: Đẩy lực `+120N`, đóng băng đối thủ trong 1 giây.
- **Tên lửa (Rocket - 100 Diamonds)**: Đẩy lực `+1,500N`, kích hoạt hiệu ứng rung màn hình và nổ tung (Explosion VFX).
- **Vũ trụ (Universe - 30,000 Diamonds)**: Đẩy cực mạnh `+500,000N`, kích hoạt siêu kỹ năng **"THỦY TRIỀU!"** hoặc **"ĐỊA CHẤN!"**.
