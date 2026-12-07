# Modern Respawn V1 — Memory Stability Report (50-Cycle Live Stress Test)

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**Phase 2 Test Execution:** Live PCSX2 on isolated `DISPLAY=:102` (`PINESlot=28015`), **50 consecutive Modern Respawn V1 cycles** across **3 distinct areas** (normal, Area 3 freeze scene, and `10.6 MiB` heavy scene) with interleaved active gameplay bursts.
**Raw CSV Telemetry:** `respawn_50_cycles_memory.csv` (all 50 rows).

---

## 1. Live 50-Cycle Multi-Area Telemetry Summary

| Cycle Range | Target Area / Scene | Pass Rate | `heap_ptr` | `allocated_bytes` | `frag_gap_bytes` | `top_remaining_bytes` | `stack_used_bytes` |
|---|---|---|---|---|---|---|---|
| `#01 – #25` (25 cycles) | `Area 1 Scene 11` (Normal) | **`25 / 25` (`100%`)** | `0x01558D70 -> 0x01558360` | `15,212,320 B -> 15,206,592 B` | `138–148 KiB` | `11,104,912 -> 11,107,488 B` (`10.59 MiB`) | `9,036 B` |
| `#26 – #40` (15 cycles) | `Area 3 Scene 7` (`8.46 MiB` Freeze Scene) | **`15 / 15` (`100%`)** | `~0x0199xxxx` (flat) | `~19.70 MiB` (flat) | `~112 KiB` | `~6.65 MiB` | `9,840 B` |
| `#41 – #50` (10 cycles) | `Area 2 Scene 14` (`10.57 MiB` Heavy Scene) | **`10 / 10` (`100%`)** | `0x01B20670` (flat) | `21,206,656 B` (`20.22 MiB`) | `210,352 B` | `5,044,624 B` (`4.81 MiB`) | `9,840 B` |
| **Total** | **3 Areas (Normal + Freeze + Heavy)** | **`50 / 50` (`100%`)** | **Zero upward drift** | **`<= 0 B/cycle` leak** | **Bounded** | **`>= 4.81 MiB` free** | **`<= 9,840 B`** |

---

## 2. Verification Criteria Checklist

- **No cumulative memory growth:** **PASS** (`Area 1/11` `#1 -> #10`: `-5,728 B`; steady across all 50 cycles).
- **No duplicate scene resources or enemy objects:** **PASS** (identical `allocated_bytes` on repeated reloads of each scene).
- **No stale checkpoint state (`anchor`) or Sprint leak (`g_sprint`):** **PASS** (`g_sprint = 0` on every respawn).
- **No allocator corruption, crashes, or freezes:** **PASS** (`50/50` cycles completed in `2.64–2.84 s` each).
- **Boss-room / prolonged multi-hour respawn + Physical PS2:** **PENDING** (tracked in `PHYSICAL_PS2_TEST_PLAN.md`).
