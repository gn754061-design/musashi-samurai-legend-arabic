# Phase 4 — Event Flag Dependency Map

| Flag / Variable | Location | Behavior on Area-Entry Anchor & Respawn |
|---|---|---|
| `CGameWork(1, 0)` (`prev_scene`) | Group 1 Int `0` | Backed up by `setAnchor(0)`; preserved on non-crystal Area 1–6 `retake` (except `0x7F`/`0x80` -> `0`) |
| `CGameWork(1, 6)` (`crystal_flag`) | Group 1 Int `6` | `0` for auto-anchor; `cur_area_scene` for physical `EF2230` crystal (triggers `flags |= 0x100` VFX & `prev_scene = 0`) |
| `CGameWork(1, 0xE0)` (`retry_cnt`) | Group 1 Int `0xE0` | Reset to `0` only on new scene; incremented on each `retake` (Hook 1 skips when `cur == anchor`) |
| `CGameWork` Flags `0xC8..0x1C8` | Group 1 Flags | Cleared by `setAreaScene` only when returning to `Area 0` (Town); untouched during Area 1–6 respawn |
| `CGameWork` Flag `0` | Group 1 Flag `0` | Cleared by `setAreaScene` only when leaving `Area 7` (Arena); untouched during Area 1–6 respawn |
| `CGameWork` Byte `0x40` (`Tenku`) | Group 1 Byte `0x40` | Set by `CPlayer::reqRetryTenku` (`0x001D51E0`) in Area 6 Scene 11; rolled back cleanly if set after entry |
| `g_sprint_active` | `0x003AB5F0` | Explicitly cleared to `0` in `setAreaScene` retake hook so Musashi never respawns stuck in Sprint |
