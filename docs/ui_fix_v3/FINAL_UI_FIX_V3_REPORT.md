# Final UI Fix V3 & Musashi's Room Stability Report (`SLUS-20983`)

## 1. Deliverable Build
- **Output ISO:** `C:\Users\reva4\Desktop\game\build\MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso`
- **Size:** `1,829,896,192` bytes
- **SHA-1:** `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2`
- **SHA-256:** `ccd5e74d7d0889b9b057edc67f119570b18f699e8de55a99fea0b0147d890a51`
- **Original Retail Heap Limit:** `0x01FC0000` (strictly preserved; no `+192 KiB` expansion).

## 2. Summary of All Resolved Issues
| Priority | Issue | Root Cause | Fix Implemented | Verification |
|---|---|---|---|---|
| **P0** | Musashi's Room Blue Screen (`Area 0 Scene 103`) | Retail PS2 engine bug: `CPathDataCamera` evaluated `eye == target == (10,20,-35)`, causing `CCamera::lookAt` -> VU0 `vrsqrt(0)` to explode `CWorldEnv` view matrix to `±2^64` (`0x5F7FFFFE`) | `0x00115914 -> 0x003AB100` (`92B` lookAt zero-length/NaN guard returning unit `(0,0,1)`) | **PASS** — 20/20 `A0S1 <-> A0S103` cycles, finite view matrix, `0` heap errors, `0` leak |
| **P1** | Shop UI Overlap & `W`/`X` Corruption | `CShopNormal::setListWndText` appended `28B` of `\x81@` per row, overflowing `$s3+0xB54` (`384B`) into `$s3+0xCD4` (price buffer) and slicing 2-byte Arabic glyphs (`0x8A 0x58` -> `'X'`) | Shortened single-xref `0x003C5CD8` (`28B -> 12B` at `0x003C5CE4`) + shortened `يمتلك موساشي %d.` -> `لديك: %d` (`SY0001[832]`, `SY0900[14]` × 3 copies) | **PASS** — Live Bakery UI (`07_bakery_buy_list.png`), zero overlap, zero `W`/`X`, `0` heap errors |
| **P1** | Equipment Purchase Confirmation (`سعر a# هو 20000` & swapped RTL stats) | `musashi_arabic.py:L169` omitted `#`, reversing `%#a` -> `a#%`; `safe_sprintf6` filled RTL stat lines left-to-right (swapping str/def & foc/luck) | Added `#` to `musashi_arabic.py:L169`, re-encoded `SY0001[836, 1103]` (`69B`, atomic `%#a`), swapped 4 halfword offsets at `0x0021B940..0x0021B94C` | **PASS** — Raw byte + ELF verification (`b"%#a"` intact, `b"a#"` absent, `69B << 128B`) |
| **P2** | Elgie Rescue-Count Grammar (`أرى 1 محتجزين`) | Hardcoded plural `محتجزين` after `%x` | Replaced all 5 locations in `SY1012.CTD[7..11]` (both EN disc copies) with count-independent `عدد المحتجزين في\n[الموقع]: [0xF950]%x[0xF941]` | **PASS** — Byte-verified across both EN copies (`G000 m1012`, `G100 m111`) |
| **P2** | Hosomaki Dialogue Audit | Reviewed `media_1796616907331_70cb8c7a.jpg` (`SY1000.CTD[83]`) | Confirmed clean grammar, margins, and red highlight — **left untouched** | **PASS** |
| **P2** | Lingering English `Checkpoint Reached` | 12 additional copies of English `check01.tm2` were embedded at `+0x8E0` inside `EF2230.EVT` | Localized `check01.tm2` (`نقطة الحفظ`, royal-purple neon glow, `4224B`) across **all 24 disc copies** (12 `EF2230.EVT` + 12 `EF2230.RTM`) | **PASS** — `0` remaining English `check01.tm2` signatures in entire 1.8 GB ISO |

## 3. Report Suite Index (`build/research/ui_fix_v3/`)
1. `MUSASHI_ROOM_CRASH_ROOT_CAUSE.md`
2. `MUSASHI_ROOM_RUNTIME_VALIDATION.md`
3. `SHOP_UI_LAYOUT_AUDIT.md`
4. `SHOP_DYNAMIC_PLACEHOLDER_AUDIT.md`
5. `SHOP_SCROLLING_STRESS_TEST.md`
6. `PURCHASE_CONFIRMATION_FIX.md`
7. `ARABIC_DYNAMIC_COUNT_DIALOGUE_FIX.md`
8. `CHECKPOINT_NOTIFICATION_LOCALIZATION.md`
9. `UI_FIX_V3_REGRESSION_REPORT.md`
10. `FINAL_UI_FIX_V3_REPORT.md`

## 4. Hardware Verification Status
- **PCSX2 Automated & Visual QA:** **PASSED**
- **Physical PS2 Hardware Validation:** **PENDING**
