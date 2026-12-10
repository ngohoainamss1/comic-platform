# Specification: Auto-Hide Header & Footer in Comic Reader

## 1. Objective
Implement an auto-hide scroll behavior for the comic reader's top bar (`.reader-top`) and bottom navigation (`.reader-nav`) to maximize screen estate for reading artwork, matching premium comic apps (Webtoon, MangaDex).

## 2. Requirements & User Stories
- **Scroll Direction Detection**:
  - When the user scrolls down inside the reader, `.reader-top` and `.reader-nav` smoothly slide out of view (`transform: translateY`).
  - When the user scrolls up, `.reader-top` and `.reader-nav` instantly slide back into view.
- **Tap to Toggle**:
  - Tapping anywhere in the middle of the reader area toggles the visibility of the header and footer manually.
- **Smooth Transitions**:
  - CSS transitions (`transform 0.25s ease`) ensure buttery smooth motion without layout jumps.
