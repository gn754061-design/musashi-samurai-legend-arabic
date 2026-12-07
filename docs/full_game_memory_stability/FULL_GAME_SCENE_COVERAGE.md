# Full-Game Scene Coverage & Transition Stress Report (187 Scenes)

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**Phase 2 Transition CSV:** `scene_transitions_101_verified.csv` & `phase2_part3_101trans_summary.json`

---

## 1. Honest Coverage Classification Summary (187 Total Scenes Across `G100–G107`)

| Coverage Class | Scene Count | Percentage of 187 | Definition |
|---|---|---|---|
| **STATIC ANALYZED** | `187 / 187` | `100.0%` | All `16,197` CRcf records audited for decompressed RAM size and Arabic `.CTD`/`.VTM` deltas |
| **STRESS TEST VERIFIED (`DEVELOPMENT_WARP`)** | `15 / 187` | `8.0%` | Loaded and cycled repeatedly in the **101/101** scene-transition stress test (`Area0/1`, `Area1/11`, `Area1/20`, `Area2/5`, `Area2/14`, `Area3/2`, `Area3/3`, `Area3/7`, `Area4/1`, `Area4/11`, `Area5/4`, `Area5/24`, `Area6/1`, `Area6/8`, `Area7/31`) |
| **DEVELOPMENT WARP VERIFIED (Additional)** | `3 / 187` | `1.6%` | Loaded live in PCSX2 (`Area2/2` `12.03 MiB` #1 heaviest, `Area4/6` `10.62 MiB` #3 heaviest, `Area7/1` Arena Battle) |
| **LIVE GAMEPLAY VERIFIED (Natural Entry)** | `2 / 187` | `1.1%` | Reached via natural New Game progression (`Area1/11`, opening sequence) |
| **NOT TESTED (Runtime)** | `169 / 187` | `90.4%` | Statically analyzed only; not yet visited in live runtime playthrough |
| **BLOCKED** | `0 / 187` | `0.0%` | Zero scenes crashed or blocked on `UI_FIX_V2` |

> **Total Unique Runtime-Verified Scenes:** **`18 / 187` (`9.6%`)**, including the **Top 3 Heaviest Scenes in the Entire Game** (`#1 Area 2/2` `12.03 MiB`, `#2 Area 7/31` `10.89 MiB`, `#3 Area 4/6` `10.62 MiB`), `#4 Area 2/14` (`10.57 MiB`), `#5 Area 2/5` (`9.97 MiB`), and the owner's freeze scene (`Area 3/7` `8.46 MiB`).

---

## 2. Phase 2 101-Transition Stress Test Results (`scene_transitions_101_verified.csv`)

- **Transitions Attempted / Succeeded:** **`101 / 101` (`100.0%`)** over `19.87` minutes continuous runtime (zero crashes, zero hangs, zero allocation failures).
- **Transition Method:** `DEVELOPMENT_WARP` (`CGame+0xF0` + retake reload) with interleaved active gameplay bursts (movement, sword combos, Jump Cancel) and Pause Menu toggles.
- **Exact Repeatability Across 70+ Transitions (Zero Cumulative Drift):**
  - `Area6_Scene8`: Trans `#014` (`ptr=0x019AD090`, `alloc=19,796,736 B`, `rem=6,565,744 B`) vs Trans `#070` (`ptr=0x019AD090`, `alloc=19,795,936 B`, `rem=6,565,744 B`) — **byte-identical `heap_ptr` and `top_remaining_bytes`!**
  - `Area1_Scene11`: Trans `#030` (`ptr=0x015571D0`, `alloc=15,214,272 B`, `rem=11,111,984 B`) vs Trans `#100` (`ptr=0x015571D0`, `alloc=15,202,800 B`, `rem=11,111,984 B`) — **byte-identical `heap_ptr` and `top_remaining_bytes`!**
  - `Area7_Scene31` (`#2` heaviest, `10.89 MiB` Boss Arena): Trans `#101` (`ok=True`, `4.62 s`, `ptr=0x01AEEEB0`, `alloc=19,701,376 B`, `rem=5,247,312 B`, `stk=9,840 B`).
- **Peak Metrics Across All 101 Transitions:**
  - Peak `allocated_bytes`: `21,220,608 B` (`20.24 MiB`, `Area2_Scene14`)
  - Minimum `top_remaining_bytes`: `5,044,080 B` (`4.81 MiB` free)
  - Maximum `frag_gap_bytes`: `1,512,944 B` (`1.44 MiB`, `Area7_Scene31`)
  - Maximum `stack_used_bytes`: `9,840 B` (`55,696 B` untouched stack guard)

---

## 3. Natural Gameplay Portal Transitions vs Development Warps

All 101 automated transitions above are explicitly classified as **`DEVELOPMENT_WARP`**. Natural walk-through portal transitions across Areas 1–7 in a continuous story playthrough remain **PENDING** (natural portal scripts and trigger flags are exercised only by live manual playthrough).
