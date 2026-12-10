# TikTokLiveTugOfWar-Pro: Master Architectural & Implementation Specification

## Project Overview
**TikTokLiveTugOfWar-Pro** is a high-performance, real-time interactive multiplayer battle game designed for TikTok Live streamers and OBS Studio (Browser Source). Two opposing teams (Left Team: Water God / Frogs / Train vs Right Team: Stone Titan / Mountain) clash in real-time driven by live viewer gifts and chat interactions.

---

## System Architecture

```mermaid
flowchart TD
    TikTokLive[TikTok Live Stream / Webcast API] -->|WebSocket / Long Polling| Connector[TikTok Connector Service]
    Connector -->|Raw Gift & Chat Events| Backend[Node.js + Socket.io + Redis Backend]
    Backend -->|60Hz Physics Tick & State Sync| Redis[(Redis Fast State Store)]
    Backend -->|Match Persistence| PG[(PostgreSQL Database)]
    Backend -->|WebSocket Delta 120Hz| Frontend[Phaser 3 + React 18 Browser Source]
    Frontend -->|Render HUD, Train, Titans, VFX| OBS[OBS Studio Browser Source Overlay]
```

---

## Directory Structure
```
TikTokLiveTugOfWar-Pro/
├── README.md
├── docker-compose.yml
├── backend/
│   ├── package.json
│   ├── tsconfig.json
│   ├── prisma/
│   │   └── schema.prisma
│   └── src/
│       ├── server.js
│       ├── engine/
│       │   └── BattlePhysicsEngine.ts
│       └── services/
│           └── tiktok_listener.js
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       └── scenes/
│           └── GameScene.js
└── tests/
    └── BattlePhysicsEngine.test.ts
```

---

## Core Features & Mechanics
1. **Tug-of-War Physics Engine**: Dynamic mass-spring-damper physics simulating train position along a 0m to 40,000m track.
2. **TikTok Webcast Connector**: Full integration with `tiktok-live-connector`, mapping diamonds and gifts (Roses, Ice Cream, Rockets, Universes) to kinetic forces and combo multipliers.
3. **High-Performance WebGL Frontend**: Phaser 3 rendering game stage, statues, moving train, and particle explosion VFX.
4. **React HUD Overlay**: Real-time scores, velocity, win counters, interactive chat feed, and top-week gifter leaderboards.
5. **Scalable Backend**: Node.js, Express, Socket.io, Redis for sub-20ms tick sync, and PostgreSQL for persistent leaderboards.
