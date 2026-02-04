# Agent Office — Chronicle

A running dev journal for the JRPG-themed Agent Office UI.

## 2026-02-03
- Project intent clarified by Matt: a fun JRPG-themed UI to watch Claw + all subagents in real time.
- This is a continual project: iterate features and polish over time, and keep a written chronicle of changes.
- Added a **context compaction risk indicator** on the whiteboard (🟢/🟡/🟠/🔴) based on current context % used.
- Added **Channels** + **Last restart** lines on the whiteboard.
- Added **auto-reload**: the page reloads itself when `index.html` / `app.js` / `style.css` changes (via a `ui.buildId` emitted by `collector.py`).
- UI polish pass: reduced modern/glass feel; sharpened FFVI-ish window frames (crisp borders, less translucency).
- Whiteboard: tightened layout so values stay within the frame; added simple wall-mount brackets and anchored compaction indicator.
- Staging: small prop nudges + subtle grounding shadows for wall-hung items and furniture.
- FFVI polish sprint:
  - Removed modern “lift/slide” hover effects on inbox elements.
  - Replaced compaction emoji with a pixel-style dot indicator and moved it away from the board’s OK area.
  - Tightened HUD chip alignment and replaced the lobster emoji with a crisp AO mark.
  - Updated legend to use FF-style text badges (no emoji) and differentiated working vs online colors.
  - Hardened prop shadows (less blurred, more pixel-like) and de-modernized button hover states.
  - Switched agent idle bob animation to step-based timing for a snappier pixel feel.
  - Replaced role badge emojis with small text tags (MAIN/CRN/SUB) and replaced tool icons with compact text tags.
  - Added a subtle hard shadow under the rug and switched inbox hover + agent movement transitions to step-based timing.
  - Fixed rug/desk layering: desks now always render above the semi-transparent rug.
  - Removed the illegible scroll prop.
  - Replaced the wall “window” prop with a cleaner left wall (removed shoji).
  - Whiteboard: converted stats area into an inner FFVI-style panel so text stays away from the board frame; ensured whiteboard renders above agents.
  - Normalized pixelation across assets by removing crisp-edges overrides.
- Further render normalization: removed global `image-rendering: pixelated` (kept pixelation on sprites/props), tightened whiteboard labels (Sess./Today/Week/Total), and made the whiteboard bitmap fully opaque to avoid halo artifacts.
- Restored hard, pixel-ish grounding shadows under the desks (via `drop-shadow`), matching other props.
- Re-enabled global `image-rendering: pixelated` for a cohesive retro look (UI + background + sprites).
- Whiteboard: compacted token spend into a single row (Today/Week/All) to reduce clutter and keep all text within the panel.
- Whiteboard: nudged board height slightly to give the inner panel more breathing room.
- Office staging polish:
  - Unified floor-prop grounding shadows via CSS vars (consistent “hard” shadow language).
  - Re-anchored wall-side props (printer/cabinet/plants) to the wall/floor seam and ensured they sit above the floor layer.
- Ensured `#scene` and `#top-ui` explicitly use pixelated image rendering; improved the token spend row tooltip (clarifies Today/Week/Total).
- Removed deprecated `.whiteboard::before` overlay (board bitmap is fully handled by `<img.prop-img>`).
- Wrap-up: captured and refreshed `assets/latest.png` so the repo always has a current “what it looks like” snapshot.
- Wrap-up: added a “Sprint complete” inbox note with AO version, key changes, and next improvements.

### Screenshot
![Agent Office — sprint 3, chunk 6 (wrap-up)](assets/screenshots/2026-02-03-sprint3-chunk6.png)

(Previous: ![Agent Office — sprint 3, chunk 4](assets/screenshots/2026-02-03-sprint3-chunk4.png))

(Older: ![Agent Office — sprint 3, chunk 3](assets/screenshots/2026-02-03-sprint3-chunk3.png))

(Older: ![context indicator](assets/screenshots/2026-02-03-context-indicator.svg))

## 2026-02-04
- UI polish: auto-hide agent name labels when they overlap (restored on hover/selection) to reduce crowding.
- Nap/compaction UX: show a floating “Zzz” bubble + dim the avatar when `needsCompaction`.
- Life bar UX: improved readability with subtle tick marks, added legend entries, and expanded hover tooltip (% + remaining tokens; attached to sprite for easier hover).
- Inbox UX: added “Clear dismissed” button to reset locally dismissed deliverables.

## 2026-02-02
- Initial scaffold present:
  - `collector.py` generates `state.json` (watch mode updates ~every 2s)
  - Static UI (`index.html`, `style.css`, `app.js`) renders agents + tool/activity hints
  - `deliverables.json` and `names.json` support inbox + renames
  - `assets/` contains background/object sprites and previews
