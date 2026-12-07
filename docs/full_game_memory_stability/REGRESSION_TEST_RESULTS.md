# Regression Test Results — Phase 1 + Phase 2 Combined

**Updated:** 2026-12-06
**Audited ISO (Retained Unmodified):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**Size:** `1,829,896,192` bytes | **SHA-1:** `0979711ad4fe4ed74df462f3e2bd65a6428a39fc` | **SHA-256:** `71aa6cb15d37bd78e22bf1f71982c79f7fad375847a1a0a999e05676b7c24f47`

---

## 1. Master Results Table

| Test ID | Test Case | Result | Verified Evidence |
|---|---|---|---|
| `REG-01` | ISO Identity (`ORIG_EN`, `UI_FIX_V1`, `UI_FIX_V2`) & ELF Patch Sites | **PASS** | Exact SHA-1/SHA-256 verified; `UI_FIX_V2` untouched |
| `REG-02` | High-RAM `lui 0x01F0..0x0200` Scan (`SLUS_209.83` + 22 `.rel` overlays) | **PASS** | Zero conflicts in `0x01FC0000–0x01FF0000` |
| `REG-03` | 16,197-Record Localization RAM Audit | **PASS** | `+0 B` graphics delta; `+15.1 KiB` `.CTD` delta in Area 3/7 |
| `REG-04` | **Phase 2 3-Build Comparison (`ORIG_EN` vs `UI_FIX_V1` vs `UI_FIX_V2`)** | **PASS** | 12-scene route across `G100–G107`; `UI_FIX_V2` has **`+129–184 KiB` MORE free RAM than `ORIG_EN`** in every scene; Arena death triggers identical `~950 KiB` frag on all 3 builds (`three_build_fragmentation_comparison.csv`) |
| `REG-05` | **Phase 2 50-Cycle Modern Respawn V1 Stress Test** | **PASS (`50/50`)** | 25x `Area 1/11` + 15x `Area 3/7` + 10x `Area 2/14` (`10.6 MB`); `<= 0 B/cycle` leak; stack `<= 9,840 B` (`respawn_50_cycles_memory.csv`) |
| `REG-06` | **Phase 2 101-Transition Stress Test (`G100–G107`)** | **PASS (`101/101`)** | 15 unique scenes incl. `Area 7/31` (`10.89 MB` #2 heaviest); byte-identical `heap_ptr` after 70 transitions; `min free = 4.81 MiB` (`scene_transitions_101_verified.csv`) |
| `REG-07` | **Phase 2 Live OOM Recovery Validation (`0x00101EF4`)** | **PASS** | Under artificial `+64 KiB` ceiling: clean stall (no crash) + **`-3.16 MiB` `reconstituteHeap()` retraction**; restoring `0x01FF0000` resumed load to 60 FPS (`phase2_oom_recovered_area3_s7.png`) |
| `REG-08` | **Phase 2 Live Stack HWM Monitoring (`0x01FF0000–0x02000000`)** | **PASS** | Max live observed: `12,908 B` (`Area 4/6`), `11,536 B` (`Area 7/31`), `9,840 B` (50 respawns / 101 transitions), `16,556 B` (multi-hour save state) -> `>= 48.98 KiB` untouched guard |
| `REG-09` | **UI Regressions (Live + Static)** | **PARTIAL PASS** | **LIVE PASS:** Pause Menu (`مستوى 1`, `phase2_ui_pause_menu.png`), Arena countdown (`1:56.70 -> 1:46.65`, `عدد المهزومين: 0`, `phase2_ui_arena_timer_t2.png`), Title/MC boot stack (`8,972 B`). **STATIC VERIFIED / PENDING LIVE SAVE:** Arena defeated counter at `21`/`50`, 50-cycle cleared-cup Arena scrolling, occupied/empty MC Port 1/2 slots, Shiranzu & Hosomaki live dialogue scenes |
| `REG-10` | **Extended Soak (30m / 1h / 2h / 4h / 8h)** | **30m PASS (Cumulative) / 1h–8h PENDING** | `~64 min` cumulative active PCSX2 runtime completed; single-session 1h/2h/4h/8h soaks remain **PENDING** |
| `REG-11` | **Physical PS2 Hardware (`HW-01..HW-08`)** | **NOT EXECUTED (PENDING)** | Requires retail PS2 Fat/Slim console per `PHYSICAL_PS2_TEST_PLAN.md` |
