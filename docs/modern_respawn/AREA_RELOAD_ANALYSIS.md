# Phase 4 — Area Reload & `prev_scene` Analysis

Static inspection of `SL10001.ABC`, `SL10002.ABC`, `SL10007.ABC`, `SL10009.ABC`, and `SL10016.ABC` confirmed that sub-area ATEL scripts compare `CGameWork(1, 0)` (`prev_scene`, packed as `(area << 16) | scene`) against adjacent room IDs (e.g., `SL10002.ABC` checks `(1, 1)` and `(1, 8)`) to select Musashi's spawn coordinates and facing angle.

- **Key Discovery:** When `CGame::setAnchor(0)` runs in `CGame::preSetupAtel`, `CGame::setAreaScene` has already written the true entrance `prev_scene` into `CGameWork(1, 0)`, so `CGameWork::backup()` captures it automatically!
- **Required Fix in `CGame::setAreaScene` (`0x0024E798`):** On `retake` when `CGameWork(1, 6) == 0` (non-crystal anchor), `1 <= next_area <= 6`, and the rolled-back `CGameWork(1, 0)` is NOT `0x7F`/`0x80` (Town departure), preserve the rolled-back `CGameWork(1, 0)` instead of overwriting it with `0`. This makes every sub-area ATEL script execute identically to a fresh legitimate room entry!
