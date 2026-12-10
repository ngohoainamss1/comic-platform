# Technical Plan: Reader Auto-Hide Navigation

## 1. Files Affected
- `styles.css`: Add `.reader-top.is-hidden` (`transform: translateY(-100%)`) and `.reader-nav.is-hidden` (`transform: translateY(100%)`) with `transition: transform 0.25s ease`.
- `app.js`: Add scroll event listener on `#readerDialog` tracking `scrollTop` delta, plus click/tap event listener on `.reader-page` / reader container to toggle `.is-hidden`.

## 2. Constitution Alignment
- **UX**: Zero visual clutter while reading, effortless control access.
- **Performance**: Zero dependency native DOM scroll tracking.
