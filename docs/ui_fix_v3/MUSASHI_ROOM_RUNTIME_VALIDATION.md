# Musashi's Room Runtime Validation Report (`SLUS-20983`)

## 1. Test Candidate & Environment
- **ISO:** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso`
- **SHA-1:** `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2`
- **SHA-256:** `ccd5e74d7d0889b9b057edc67f119570b18f699e8de55a99fea0b0147d890a51`
- **Isolated Sandbox:** Docker `ps2-musashi-sandbox`, `DISPLAY=:102`, `PINESlot=28015`, read-only copy of owner's legitimate `Mcd001.ps2` (original Memory Card untouched).

## 2. Live Verification Results
### A. Legitimate Memory Card Load into Musashi's Room (`Area 0 Scene 103`)
- **Result:** **PASS** (`01_v3_musashi_room_initial.png`).
- **Heap Limit:** `m_pMallocEnd = 0x01FC0000` (original retail boundary preserved).
- **Allocated Bytes:** `8,910,544` bytes.
- **Heap Integrity Validator:** `0` structural errors.
- **`CWorldEnv` View Matrix (`0x006B3AC0`):** 100% finite (`max_abs = 40.386`, `bad_count = 0`).
- **Stack High-Water Mark:** `0x01FFE048` (`8,120 B` used / `57,416 B` guard free).

### B. 20-Cycle Entry/Exit Stress Test (`Area 0 Scene 1` Antheum <-> `Area 0 Scene 103` Musashi's Room)
| Metric | Cycle 1 | Cycle 10 | Cycle 20 | Verdict |
|---|---|---|---|---|
| Transition Success | `True` (`2.51s`) | `True` (`1.80s`) | `True` (`1.81s`) | **20/20 PASS** |
| Allocated Heap Bytes | `14,112,992 B` | `14,112,992 B` | `14,111,552 B` | **Zero cumulative leak** |
| `CWorldEnv` View Matrix | Finite (`bad=0`) | Finite (`bad=0`) | Finite (`bad=0`) | **Zero matrix explosion / blue screen** |
| Structural Heap Errors | `0` | `0` | `0` | **PASS** |
| Visual Verification | Clean 3D room & HUD | Clean 3D room & HUD | Clean 3D room & HUD (`02_v3_musashi_room_after_20_cycles.png`) | **PASS** |

### C. Area 3 Scene 7 Cross-Area Regression Check
- **Transition (`A0S103 -> Area 3 Scene 7`):** `ok=True`, `2.76s`, `alloc=19,879,600 B`, `m_pMallocEnd=0x01FC0000`, `heap_errors=0`, Stack HWM `0x01FFDD14` (`8,940 B` used / `56,596 B` guard free).

## 3. Hardware Safety Note
- **PCSX2 Validation:** **PASSED** (20/20 cycles, 0 heap errors, 0 view-matrix faults).
- **Physical PS2 Hardware Validation:** **PENDING** (real console testing required before final hardware sign-off).
