# Stack High-Water Mark Report (`0x01FF0000–0x02000000`)

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**Heap Ceiling:** `0x01FF0000` (Retained — no further expansion)
**Stack Guard Region:** `0x01FF0000–0x02000000` (`65,536 bytes` / `64.00 KiB`)

---

## 1. Live & Forensic Stack High-Water Mark Measurements

Measured via read-only PINE scan (`musashi_memory_monitor.py:measure_stack_hwm`) across Phase 2 live PCSX2 runs plus forensic `eeMemory.bin` inspection of the owner's multi-hour Area 3 save state:

| Workload / Scenario | Lowest Non-Zero Word | Observed Stack Used | Remaining Untouched Guard Above `0x01FF0000` | Guard Safety Factor |
|---|---|---|---|---|
| Title Menu -> Memory Card Continue Screen | `0x01FFDCF4` | `8,972 B` (`8.76 KiB`) | `56,564 B` (`55.24 KiB`) | `7.30×` |
| Normal Gameplay & Pause Menu (`Area 1/11`, `Area 0/1`) | `0x01FFDCB4` | `9,036 B` (`8.82 KiB`) | `56,500 B` (`55.18 KiB`) | `7.25×` |
| Arena Battle (`Area 7/1`) & OOM Recovery Probe (`0x00101EF4`) | `0x01FFDCB4` | `9,036 B` (`8.82 KiB`) | `56,500 B` (`55.18 KiB`) | `7.25×` |
| 50 Consecutive Modern Respawn Cycles (3 Areas) | `0x01FFD990` | `9,840 B` (`9.61 KiB`) | `55,696 B` (`54.39 KiB`) | `6.66×` |
| 101 Consecutive Scene Transitions (Areas 0–7) | `0x01FFD990` | `9,840 B` (`9.61 KiB`) | `55,696 B` (`54.39 KiB`) | `6.66×` |
| `#2` Heaviest Scene (`Area 7 Scene 31`, `10.89 MiB` Boss Arena) | `0x01FFD2F0` | `11,536 B` (`11.27 KiB`) | `54,000 B` (`52.73 KiB`) | `5.68×` |
| `#3` Heaviest Scene (`Area 4 Scene 6`, `10.62 MiB` Antigrav Tunnel) | `0x01FFCD94` | `12,908 B` (`12.61 KiB`) | `52,628 B` (`51.39 KiB`) | `5.08×` |
| **Owner's Multi-Hour Area 3 Save State (`SLUS-20983.01.p2s`)** | **`0x01FFBF54`** | **`16,556 B` (`16.17 KiB`)** | **`48,980 B` (`47.83 KiB`)** | **`3.96×`** |

---

## 2. Safety Verdict & Caveats

- Across every live Phase 2 stress test (101 transitions, 50 respawns, boss arena, Antigrav heavy scenes, OOM recovery, Pause/MC menus), observed stack usage never exceeded **`12,908 B`** (`16,556 B` in the owner's multi-hour save state), leaving **`>= 48,980 B` (`47.83 KiB`)** of zero-filled guard margin above `0x01FF0000`.
- **Honest Caveat:** `16,556 B` is an observed high-water mark, not a formal worst-case upper bound across all unexplored cutscenes or physical PS2 BIOS/MCSERV interrupt nesting. Physical PS2 hardware verification remains **PENDING**.
