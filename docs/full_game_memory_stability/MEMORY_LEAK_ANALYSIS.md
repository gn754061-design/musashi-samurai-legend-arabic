# Memory Leak Analysis — *Musashi: Samurai Legend* (`UI_FIX_V2`)

**Test Harness:** `build/qa/regression/run_regression_suite.py` (Live PCSX2 on `DISPLAY=:102`, `PINESlot=28015`)
**Focus:** Detecting any cumulative leak introduced by Arabic localization, Modern Camera, Jump Cancel V1, Modern Sprint V1, Modern Respawn V1, or UI Fix V1/V2.

---

## 1. Static Patch Allocation Audit

All custom code patches in `SLUS_209.83` (`0x003A9000–0x003ACFFF`):
- Arabic V2 proportional font & `CFnt::getSize` (`0x0010A9CC -> 0x003AB964`)
- Modern Camera
- Jump Cancel V1 (`0x003AB700`)
- Modern Sprint V1 (`0x003AB380–0x003AB600`)
- Modern Respawn V1 (`0x003AB000–0x003AB0FF`)
- UI Fix V2 Arena buffer (`0x002060D0`, stack-allocated) and CLUT swap (`0x00206134`/`0x00206150`)
- Heap Expansion (`0x00107048`, `0x001084AC`) & `reconstituteHeap` hook (`0x00101EF4`)

**Result:** **Zero** custom patches call `CMemMan::alloc` or `CMemMan::allocAligned`. Custom code cannot directly leak heap allocations.

---

## 2. Live 20-Cycle Modern Respawn Leak Measurement (`Area 1 Scene 11`)

| Sample | `heap_ptr` | `allocated_bytes` | `top_remaining_bytes` | Delta vs Cycle #01 |
|---|---|---|---|---|
| Initial Boot | `0x0156DBF0` | `15,256,528 B` | `11,019,280 B` | — |
| **Respawn #01** | `0x0155B4D0` | `15,229,216 B` | `11,094,832 B` | `0 B` (baseline) |
| **Respawn #05** | `0x01558360` | `15,208,368 B` | `11,107,488 B` | `-20,848 B` |
| **Respawn #10** | `0x01558360` | `15,208,720 B` | `11,107,488 B` | `-20,496 B` |
| **Respawn #15** | `0x015586E0` | `15,207,824 B` | `11,106,592 B` | `-21,392 B` |
| **Respawn #20** | `0x015586E0` | `15,203,328 B` | `11,106,592 B` | **`-25,888 B` (`<= 0 B/cycle`)** |

---

## 3. Heavy-Scene Reclamation Check (`Area 2/2 -> Area 4/6 -> Area 3/7`)

After jumping from `Area 1 Scene 11` (`15.20 MiB`) through the two heaviest scenes in the game:
- `Area 2 Scene 2` (`12.03 MiB` archive): `allocated_bytes` peaked at `23,198,144 B` (`22.12 MiB`), `heap_ptr = 0x01D0C890`.
- `Area 4 Scene 6` (`10.62 MiB` archive): `allocated_bytes` peaked at `23,224,544 B` (`22.15 MiB`), `heap_ptr = 0x01D90630`.
- Returning to `Area 3 Scene 7`: `allocated_bytes` dropped cleanly back to **`19,699,840 B` (`18.79 MiB`)**, `heap_ptr` retracted cleanly to **`0x01996E50`** (**`34,112 B` LOWER** than clean-boot `Area 3 Scene 7` at `19,733,952 B`!), reclaiming **`3.52 MiB`** of peak scene allocations with zero retained leak.

---

## 4. Verdict

- **Custom Patch & Respawn Leak Test:** **PASS** — `0 B/cycle` cumulative drift across 20 consecutive Modern Respawn cycles and full `3.52 MiB` reclamation after back-to-back heaviest scenes.
- **Long-Duration Retail Engine Drift:** Retail engine fragmentation over multi-hour sessions is documented separately in `MEMORY_FRAGMENTATION_ANALYSIS.md` and `LONG_DURATION_STABILITY_REPORT.md`.
