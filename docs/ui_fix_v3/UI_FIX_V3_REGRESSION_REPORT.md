# UI Fix V3 Regression & Preservation Report (`SLUS-20983`)

## 1. Build Identity
- **Base ISO (Untouched):** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso` (`SHA-1: 0544b8b2b0252d4f01712b9eb11dd35aecca677e`)
- **Output ISO:** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso`
  - **Size:** `1,829,896,192` bytes (exact match)
  - **SHA-1:** `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2`
  - **SHA-256:** `ccd5e74d7d0889b9b057edc67f119570b18f699e8de55a99fea0b0147d890a51`

## 2. Automated Prior-Patch Preservation Verification (13/13 PASS)
All 13 prior patches in `SLUS_209.83` were programmatically asserted byte-for-byte before and after applying UI Fix V3:
- Original Retail Heap Limit `0x01FC0000` (`0x00107048 = 0x3C0201FC`, `0x001084AC = 0x3C0501FC`) — **PRESERVED (no `+192 KiB` expansion)**
- `CRcf` OOM Recovery (`0x00101EF4 = jal 0x00107F80`) — **PRESERVED**
- `CMemMan::reconstituteHeap()` `m_pMallocPrev` NULL-Deref Fix (`0x0010805C = j 0x003AB9A0`) — **PRESERVED**
- UI Fix V1 Arena Timer Fix (`0x0010A9CC = j 0x003AB964`) — **PRESERVED**
- UI Fix V2 Arena Buffer & CLUT Swap (`0x002060D0`, `0x00206134`, `0x00206150`) — **PRESERVED**
- Modern Camera (`0x001CDCC4`, `0x001CDCD4`) — **PRESERVED**
- Jump Cancel V1 (`0x001DFEA8`, `0x003AB700`) — **PRESERVED**
- Modern Sprint V1 (`0x001DDC88..0x003AB600`) — **PRESERVED**
- Modern Respawn V1 (`0x0024EF3C`, `0x0024E798`, `0x003AB000..0x003AB0FF`) — **PRESERVED**
- Arabic V2 Font Width Table (`0x003AB800`) — **PRESERVED**
- `تعريب GAME-BOZZA` Title Credit (`SY0101.VTM/logo.tm2`) & all 159 localized graphics — **PRESERVED**

## 3. Live PCSX2 Regression Checks (`DISPLAY=:102`, `PINESlot=28015`)
- **Legitimate Memory Card (`Mcd001.ps2` copy) Load:** PASS (`Area 0 Scene 103`, `m_pMallocEnd = 0x01FC0000`, `0` heap errors).
- **20-Cycle Musashi's Room Entry/Exit Stress Test (`A0S1 <-> A0S103`):** **20/20 PASS** (`0` heap errors, `0` leak, `0` view-matrix faults, Stack HWM `8,120 B`).
- **Live Shop UI (`Tunnbrod's Bakery A0S105`):** PASS (`لديك: 0`, aligned prices, zero overlap, zero `W`/`X`, `0` heap errors).
- **Area 3 Scene 7 Transition (`0x00030007`):** PASS (`2.76s`, `alloc = 19,879,600 B`, `m_pMallocEnd = 0x01FC0000`, `0` heap errors, Stack HWM `8,940 B` / `56,596 B` guard free).
- **Physical PS2 Hardware Testing:** **PENDING** (real hardware test still required for final console sign-off).
