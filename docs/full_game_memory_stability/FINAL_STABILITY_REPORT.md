# Final Memory Stability, Regression & Hardware Safety Audit Report (Phase 1 + Phase 2)

**Game:** *Musashi: Samurai Legend* (PS2, NTSC-U, `SLUS-20983`)
**Approved Candidate ISO (Retained Unmodified — Zero New Defects Found):**
`build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**Size:** `1,829,896,192` bytes | **SHA-1:** `0979711ad4fe4ed74df462f3e2bd65a6428a39fc` | **SHA-256:** `71aa6cb15d37bd78e22bf1f71982c79f7fad375847a1a0a999e05676b7c24f47`

---

## 1. Release Decision

**RETAIN CURRENT `UI_FIX_V2.iso` WITHOUT REBUILDING.**
Phase 2 extended runtime testing confirmed **zero** memory leaks, **zero** crashes, **zero** freezes, **zero** stack collisions, and clean live mid-load allocation recovery across 50 Modern Respawn cycles, 101 scene transitions, and 3-build comparative testing.

---

## 2. Phase 2 Quantitative Summary

| Metric | Verified Phase 2 Result |
|---|---|
| **Actual Completed Active Gameplay Runtime** | `~64.0 min` cumulative active PCSX2 runtime (`19.87 min` continuous 101-transition run + `29.0 min` 50-respawn/transition run + `15.2 min` 3-build/OOM/UI run); **1h / 2h / 4h / 8h single-session soaks: PENDING** |
| **Actual Completed Scene Transitions** | **`101 / 101` (`100%`)** in Part 3 (`scene_transitions_101_verified.csv`) + `36` in 3-build comparison + `15` in Part 2 (`DEVELOPMENT_WARP`; natural portal playthrough: **PENDING**) |
| **Actual Completed Modern Respawn Cycles** | **`50 / 50` (`100%`)** across `Area 1/11` (25), `Area 3/7` (15), and `Area 2/14` `10.6 MB` (10) (`respawn_50_cycles_memory.csv`) |
| **Peak Live Memory Consumption (`UI_FIX_V2`)** | `23,224,544 B` (`22.15 MiB`) in `Area 4 Scene 6` (`#3` heaviest); `23,198,144 B` (`22.12 MiB`) in `Area 2 Scene 2` (`#1` heaviest); `21,220,608 B` (`20.24 MiB`) across 101 on-foot transitions |
| **Minimum Contiguous Free Heap (`top_remaining`)** | `2,488,784 B` (`2.37 MiB`) in `Area 4 Scene 6`; `5,044,080 B` (`4.81 MiB`) across all 101 on-foot transitions |
| **Maximum Observed Stack Usage** | `12,908 B` live PCSX2 (`Area 4/6`), `11,536 B` (`Area 7/31` Boss), `9,840 B` (50 respawns / 101 transitions), `16,556 B` (multi-hour save state) — leaving `>= 48,980 B` (`47.83 KiB`) untouched guard above `0x01FF0000` |
| **Fragmentation Trend** | Strictly flat (`82–210 KiB`) across 50 respawns and 101 on-foot transitions; Arena (`Area 7/1`) death triggers identical `~930–985 KiB` jump on `ORIG_EN`, `UI_FIX_V1`, and `UI_FIX_V2` |
| **Allocation Recovery (`0x00101EF4`)** | **LIVE VERIFIED:** Clean stall under genuine OOM + **`-3.16 MiB`** `reconstituteHeap()` retraction + immediate mid-load recovery to 60 FPS on headroom restoration |
| **3-Build Comparison (`ORIG_EN` vs `V1` vs `V2`)** | `UI_FIX_V2` retains **`+129 KiB` to `+184 KiB` MORE free heap** than unmodified `ORIG_EN` in every tested scene |
| **Scene Coverage** | `187/187` (`100%`) `STATIC ANALYZED`; **`18/187` (`9.6%`)** live runtime verified (`15` stress-tested, `3` dev-warp verified, incl. Top 5 heaviest scenes); `169/187` (`90.4%`) `NOT TESTED` at runtime |
| **Remaining Defects** | **Zero** new defects found in `UI_FIX_V2.iso` |
| **Pending Verification** | Single-session 1h–8h active soak, natural portal playthrough of remaining 169 scenes, late-game cleared-cup Arena/MC live save UI verification, and **Physical PS2 Hardware (`HW-01..HW-08`)** |
