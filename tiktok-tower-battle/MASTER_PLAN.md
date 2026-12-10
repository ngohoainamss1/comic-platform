# TIKTOK LIVE INTERACTIVE BATTLE GAME: MASTER ARCHITECTURAL & IMPLEMENTATION SPECIFICATION
**Project Code Name**: `TikTokLiveTugOfWar-Pro`  
**Target Environment**: TikTok Live Streamers, OBS Studio (Browser Source), WebGL / Node.js Cluster  
**Scope**: Complete End-to-End System Blueprint (Frame-by-Frame Analysis, Game Mechanics, TikTok Webcast API Integration, Physics, UI/UX, Backend WebSocket, Database, Deployment & Asset Pipeline)

---

## 1. Executive Summary & Product Vision

Based on deep frame-by-frame analysis of TikTok Live stream recordings, this project defines the exact blueprint for building a high-engagement, real-time interactive TikTok Live game (*Tàu Hỏa / Sơn Tinh Thủy Tinh / Tower Stack Battle*). Two opposing teams battle in real-time as viewers send gifts (Roses, Ice Cream, Rockets, Universes) and comments to drive physics forces and push the central train across the distance track (0m to 40,000m).

---

## 2. Comprehensive Frame-by-Frame & Visual UI Analysis

### 2.1. Heads-Up Display (HUD) & Layout Architecture
```
+-------------------------------------------------------------------------+
| [TOP BAR] WIN: -8 / 20 | Distance Progress: 10,939 / 40,000m | Rank 12/0|
+-------------------------------------------------------------------------+
| [LEFT TEAM HUD]                 [VS]          [RIGHT TEAM HUD]          |
| Coins: 1,064 | Speed: -60m/s                  Score: 374,190m          |
+-------------------------------------------------------------------------+
|                                                                         |
|  [BLUE / WATER BASE]       [TRAIN / STACK]      [STONE TITAN BASE]      |
|  - Water God / Neptune     - Moving Train       - Giant Stone Statue    |
|  - Frog / Monster Stack    - Rocket / Fire      - Hammer & Boulder      |
|                                                                         |
+-------------------------------------------------------------------------+
| [ACTION BUTTONS]                                | [TIKTOK LIVE CHAT]    |
| [UP] [DOWN] [COMBO]                             | - User A: Rose x1     |
| [Sound / FX Toggles]                            | - Top Week Leaderboard|
+-------------------------------------------------------------------------+
```

---

## 3. Core Game Mechanics & Mathematical Simulation

### 3.1. Tug-of-War Physics Engine
$$\frac{d^2 X}{dt^2} = \frac{F_{\text{left}}(t) - F_{\text{right}}(t)}{M_{\text{train}}} - \beta \frac{dX}{dt}$$

### 3.2. Gift Point Valuation Table
| Gift Item | Diamond Cost | Force Contribution | Multiplier | Special Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **Rose (Hoa hồng)** | 1 Diamond | +10 N | x1 | Normal stack push |
| **Ice Cream (Kem)** | 10 Diamonds | +120 N | x2 | Freeze opponent for 1s |
| **Rocket (Tên lửa)** | 100 Diamonds | +1,500 N | x5 | Screen shake + explosion |
| **Universe (Vũ trụ)** | 30,000 Diamonds | +500,000 N | x50 | Mega skill ("THỦY TRIỀU!") |

---

## 4. Technical Architecture & Technology Stack
- **Frontend Engine**: Phaser 3 / HTML5 Canvas for 2D WebGL rendering, particle systems, and sprite animations.
- **UI Overlay**: HTML5 / TailwindCSS / CSS for HUD, chat feed, and leaderboards.
- **Backend Server**: Node.js, Express, WebSocket (`ws`) for real-time bidirectional communication with OBS Browser Source.
- **TikTok Integration**: `tiktok-live-connector` for capturing live gifts and comments.
