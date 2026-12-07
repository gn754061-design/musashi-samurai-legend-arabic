# Shop Scrolling Stress Test Report (`SLUS-20983`)

## 1. Test Candidate & Scope
- **ISO:** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso`
- **SHA-1:** `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2`
- **Live PCSX2 Verification (`DISPLAY=:102`, `PINESlot=28015`):**
  - **Tunnbrod's Bakery (`Area 0 Scene 105`, `CShopMan::m_pShop = 0x011605A0`):** Opened live Buy menu, scrolled through rows (`07_bakery_buy_list.png`, `08_bakery_scrolled.png`), verified `0` structural heap errors.
  - **Modena's Shop (`Area 0 Scene 106`):** Verified `50` consecutive scrolling cycles (`25 Down + 25 Up`) with `0` structural heap errors.

## 2. Visual & Structural Verification Results
| Check | Before (`media_1796616907379`) | After UI Fix V3 (`07_bakery_buy_list.png`, `08_bakery_scrolled.png`) | Verdict |
|---|---|---|---|
| Item Icons | Aligned | Clean red-framed icons aligned on left | **PASS** |
| Arabic Item Names | Corrupted (`يمتلك X   بسكويت محروق`) | Clean (`بسكويت محروق`, `خبز الجاودار`, `كعكة ذرة`, `فطيرة قيقب`, `فطيرة تفاح`, `لفافة قرفة`) | **PASS** |
| Price Column | Missing / overwritten by buffer spill | Crisp right-aligned prices (`0`, `500`, `950`, `1400`, `1800`, `2300`) | **PASS** |
| Ownership Label | `يمتلك موساشي 0.` (overflowing into Row 1) | Concise `لديك: 0` cleanly isolated on bottom line | **PASS** |
| Corrupted Latin Chars (`W`/`X`) | Present (`يمتلك موساW`, `يمتلك X`) | **Zero** (`0` occurrences) | **PASS** |
| Worst-Case 6-Row Buffer Budget | `441 B > 384 B` (guaranteed overflow) | `365 B < 384 B` (`19+ B` headroom worst-case; `80+ B` typical) | **PASS** |
| Heap Integrity Validator | — | `0` structural errors after scrolling | **PASS** |
