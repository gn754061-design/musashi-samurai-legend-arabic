# Shop UI Layout & Buffer Overflow Audit (`SLUS-20983`)

## 1. Reported Defects (`media_1796616907371`, `384`, `379`)
- Long ownership label `يمتلك موساشي` overlapping product names (`كأس الحب المفقود`, `أقراط القلب`, `بسكويت محروق`).
- Unexpected corrupted Latin characters (`W`, `X`) appearing mid-word (`يمتلك موساW`, `يمتلك X`).
- Item prices (`450`) dropping to the bottom line or disappearing from their row.

## 2. Exact Root Cause (`CShopNormal::setListWndText @ 0x0021B2F0`)
Disassembly of `CShopNormal::setListWndText` (`0x0021B2F0..0x0021B6D8`) revealed a **dual fixed-buffer overflow** caused by 2-byte Shift-JIS Arabic glyph encoding combined with retail full-width space padding:

1. **Struct Layout inside `CShopNormal` (`$s3`):**
   - `$s3 + 0xB54`: Left-column items + ownership text buffer — **exact size `0x180` = `384` bytes**.
   - `$s3 + 0xCD4`: Right-column price overlay buffer — starts **immediately at byte 384** after `0xB54`.
2. **28-Byte Per-Row Padding (`0x003C5CD8`):**
   - At `0x0021B4B0`, `strcat($sp, 0x003C5CD8)` appended **14 full-width Shift-JIS spaces (`\x81@` × 14 = `28` bytes)** to EVERY ONE of the 6 displayed rows.
   - `6 rows × (10B prefix/icon + ~30B Arabic item name + 28B padding + 1B '\n') = 414 bytes`, plus `27 bytes` for `يمتلك موساشي %d.` = **`441 bytes > 384 bytes`**.
   - Overflowing `$s3 + 0xB54` by 30–60 bytes overwrote `$s3 + 0xCD4` (the right-hand price overlay!), causing `يمتلك موساشي` to render inside the price column on Row 1 / Row 3 directly on top of item names!
   - When the overflow boundary at byte `384` (`0xCD4[0]`) sliced a 2-byte Arabic glyph (`0x8A 0x58` = `ت`, `0x8A 0x57` / `0x8A 0x77` = `ش`) in half, the orphaned second byte rendered literally as **`X`** or **`W`**!
3. **64-Byte Stack Overflow (`$sp + 0x00` -> `$sp + 0x40`):**
   - `CCtdMan::_sprintf` wrote up to 48 bytes into `$sp + 0x00` (64-byte slot before price scratch `$sp + 0x40`), and `strcat($sp, 28B)` overflowed into `$sp + 0x40` on long Arabic item names.

## 3. Fixes Applied in UI Fix V3
1. **ELF Single-Xref Padding Reduction (`0x003C5CE4`, 2 bytes):**
   - Verified `0x003C5CD8` has **exactly one xref** in the entire ELF (`0x0021B4B4` inside `CShopNormal::setListWndText`).
   - Shortened `0x003C5CD8` from 14 full-width spaces (`28` bytes) to **6 full-width spaces (`12` bytes = `96px` guaranteed right-hand price clearance)** by null-terminating at `0x003C5CE4`.
   - Worst-case 6 longest Arabic items in `SY0001.CTD` (`220B`) + `6 × 10B` (`60B`) + `6 × 12B` (`72B`) + `12B` (`لديك: 99`) + `1B` NUL = **`365 bytes < 384 bytes`** (19+ bytes spare headroom in theoretical worst case, 80+ bytes in normal shops).
   - Stack line buffer: `10 + 39 + 12 = 61 bytes < 64 bytes` (**zero stack overflow**).
2. **Concise Arabic Ownership Label (`SY0001.CTD[832]` & `SY0900.CTD[14]`):**
   - `SY0001.CTD:ct00000.ctd[832]` (all regular shops: food, bakery, medicine, equipment, accessory): `يمتلك موساشي %d.` (27B) -> **`لديك: %d`** (`12B`, `b'%d :\x8a\x9c\x8a\xb5\x8aj\x8a\xa1'`).
   - `SY0900.CTD:ct100011.ctd[14]` (HoloCard shop, fanned out to all 3 disc copies): `يمتلك موساشي %x.` -> **`لديك: %x`** (`12B`).
   - Narrative/dialogue strings containing `يمتلك موساشي` were **not** modified.
