# Long-Duration Active Gameplay Soak Report — Phase 2

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`

---

## 1. Honest Soak Checkpoint Status Table

| Soak Tier | Status | Actual Elapsed Active Time | Completed Scenarios | Notes |
|---|---|---|---|---|
| **30-Minute Cumulative Active Soak** | **PASS (Cumulative Active)** | **`~64.0 min` cumulative active PCSX2 runtime** across Phase 2 sessions (`15.2m` Part 1 3-build + OOM + UI; `29.0m` Part 2 50-respawn + transitions; `19.87m` Part 3 101-transition continuous run) | `50/50` Modern Respawn cycles (3 areas), `101/101` scene transitions (15 scenes across `G100–G107`), `36` 3-build comparison transitions, live OOM recovery, Pause/Arena/MC UI, active movement/combat/Jump-Cancel bursts | Zero idle emulator time counted; zero leaks (`0 B/cycle` across 50 respawns & 101 transitions); max live stack `12,908 B` |
| **1-Hour Single Continuous Session** | **NOT EXECUTED (PENDING)** | — | — | Reusable CLI available: `run_phase2_part2_soak_100trans_50respawn.py --target-minutes 60` |
| **2-Hour Single Continuous Session** | **NOT EXECUTED (PENDING)** | — | — | Reusable CLI available: `--target-minutes 120` |
| **4-Hour Single Continuous Session** | **NOT EXECUTED (PENDING)** | — | — | Reusable CLI available: `--target-minutes 240` |
| **8-Hour Single Continuous Session** | **NOT EXECUTED (PENDING)** | — | — | Reusable CLI available: `--target-minutes 480` |
| **Physical PS2 2+ Hour Playthrough** | **NOT EXECUTED (PENDING)** | — | — | Tracked as `HW-08` in `PHYSICAL_PS2_TEST_PLAN.md` |

---

## 2. Fragmentation Trend Observed Over Active Runtime

- Across **101 consecutive on-foot transitions** (`19.87` min continuous), `frag_gap_bytes` stayed strictly bounded at **`82–210 KiB`** (`1.44 MiB` transiently in `Area 7/31` Boss Arena) with **zero upward slope**.
- Across **50 consecutive Modern Respawn cycles** (`10.45` min continuous), `frag_gap_bytes` stayed strictly bounded at **`138–210 KiB`** with **zero upward slope**.
- **Arena-Induced Fragmentation:** Entering and dying in `Area 7 Scene 1` (Arena) caused an immediate `~930–985 KiB` fragmentation jump identically on `ORIG_EN`, `UI_FIX_V1`, and `UI_FIX_V2`, confirming this fragmentation pattern is inherited from the retail engine.
- **No Claim of Impossibility:** Because retail `CMemMan` is non-compacting, we explicitly do **not** claim that future multi-hour freezes are impossible under extreme unreset play; `UI_FIX_V2` provides `+192 KiB` (`+129–184 KiB` net over `ORIG_EN`) of additional margin plus semaphore-safe `reconstituteHeap()` recovery.
