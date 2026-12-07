# Permanent Regression Test Catalog — *Musashi: Samurai Legend* (`SLUS-20983`)

**Suite Entrypoint:** `C:\Users\reva4\Desktop\game\build\qa\regression\run_regression_suite.py` (Docker: `/work/qa/regression/run_regression_suite.py`)
**Companion Read-Only Monitor:** `C:\Users\reva4\Desktop\game\build\tools\musashi_memory_monitor.py`
**Isolated QA Display & PINE Slot:** `DISPLAY=:102`, `PINESlot=28015` (never touches `DISPLAY=:101`).

---

## 1. Automated Regression Test Cases

| Test ID | Category | Test Case | Automated In | Pass Criteria |
|---|---|---|---|---|
| `REG-01` | Integrity | ISO size, SHA-1, SHA-256, and ELF patch-site verification | Static + `validate_iso.py` | Exact hashes; `0x00107048`/`0x001084AC` = `0x01FF`, `0x00101EF4` = `jal 0x00107F80`, `0x0010A9CC` = `j 0x003AB964` |
| `REG-02` | Static Safety | High-RAM `lui 0x01F0..0x0200` scan across `SLUS_209.83` + all 22 `.rel` overlays | Static audit | Zero conflicting references in `0x01FC0000–0x01FF0000` |
| `REG-03` | Localization | 10-point archive/CTD/LZ84/glyph/LBA validation (`validate_iso.py`) | `validate_iso.py` | All 10 checks PASS; zero LBA overlaps; zero `.VTM` RAM growth |
| `REG-04` | Memory Compare | Clean-boot `ORIG_EN` vs `UI_FIX_V2` on `Area 1 Scene 11 -> Area 3 Scene 3 -> Area 3 Scene 7` | `run_regression_suite.py` | Both builds load `Area 3 Scene 7` cleanly; `m_pMallocEnd = 0x01FF0000` on `UI_FIX_V2`; Arabic RAM delta `<= +32 KiB` |
| `REG-05` | Respawn Leak | 20 consecutive Modern Respawn V1 cycles on `UI_FIX_V2` with per-cycle `CMemMan` CSV logging | `run_regression_suite.py` | Zero freezes; steady-state `m_nAllocatedSize` drift `<= +1 KiB/cycle`; zero `bin[0]` collapse |
| `REG-06` | Peak Scene Load | Heavy scene loading (`Area 2 Scene 2` 12.03 MiB, `Area 4 Scene 6` 10.62 MiB, `Area 3 Scene 7` 8.47 MiB) | `run_regression_suite.py` | All 3 scenes reach playable state; screenshot captured; bump headroom `> 1 MiB` |
| `REG-07` | UI & HUD | Arena countdown timer, defeat counter (`عدد المهزومين: 21`), cleared cup titles, reward names, Pause/Rescue/Save screens | UI Fix V1/V2 QA + Visual Inspection | Zero clipping, zero CLUT corruption, zero garbled text |
| `REG-08` | Gameplay Mods | Modern Camera, Jump Cancel V1, Modern Sprint V1 (L3) + Sprint audio sync, Modern Respawn V1 | Feature QA suites | All mechanics functional; original save format intact |
| `REG-09` | Long-Duration | Extended continuous active play (30 min – 8 hr) across Areas 1–7 | Manual / Scheduled soak | Zero infinite loading screens; bounded fragmentation |
| `REG-10` | Real Hardware | Physical PS2 Fat/Slim verification (`HW-01` through `HW-08`) | `PHYSICAL_PS2_TEST_PLAN.md` | All 8 hardware tests PASS on retail 32 MiB PS2 |

---

## 2. Re-Running Before Every Future Release

```bash
# Inside ps2-musashi-sandbox (uses isolated DISPLAY=:102, PINESlot=28015):
python3 /work/qa/regression/run_regression_suite.py
```

Outputs are written to `/work/research/full_game_memory_stability/`:
- `live_memory_stability_results.json`
- `respawn_20_cycles_memory.csv`
- `screenshots/*.png`
