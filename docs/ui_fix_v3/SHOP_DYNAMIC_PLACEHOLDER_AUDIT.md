# Shop Dynamic Placeholder & Format Specifier Audit (`SLUS-20983`)

## 1. Global Scan Across All Translation Files
All translation JSON files under `build/translations/` were scanned for C/CTD format specifiers (`%[#+\-0-9.]*[a-zA-Z]`):
- **Total placeholder count/type mismatches between EN and AR:** `0`.
- **Total entries containing `%#` (`%#a`) in the entire game:** **2 entries** (both in `G000_SY0001_CTD:ct00000.ctd`):
  1. `ct00000.ctd[0836]`: `EN='\n%#a \nfor [0xF2F4]%d?'`
  2. `ct00000.ctd[1103]`: `EN='\n%#a costs [0xF2F4]%d.\nIt gives strength %+d, defense %+d,\nfocus %+d, and luck %+d.'`

## 2. Root Cause of `a#` Corruption (`media_1796616907405_c19dd015.jpg`)
In `build/tools/musashi_arabic.py` line 169:
```python
return (0x30 <= o <= 0x39) or (0x41 <= o <= 0x5A) or (0x61 <= o <= 0x7A) or c in "+%_"
```
- The `#` character was omitted from the LTR format-token character set (`"+%_"`).
- When `ct00000.ctd[1103]` (`سعر %#a هو [0xF2F4]%d`) passed through the RTL BiDi reorderer, `%#a` was split around `#` and reversed into **`a#%`** (`61 23 25`).
- At runtime, `CCtdMan::_sprintf` (`0x00128920`) never saw `%#a` (item name substitution); instead `safe_sprintf6` saw `% ` (percent-space) and printed a space, leaving literal **`a#`** on screen (`سعر a# هو 20000`).

## 3. Root Cause of `W` and `X` Artifacts (`media_1796616907384`, `379`)
- Not malformed placeholders: caused by `CShopNormal::setListWndText` overflowing the 384-byte `$s3 + 0xB54` buffer into `$s3 + 0xCD4`, slicing 2-byte Shift-JIS Arabic glyphs (`0x8A 0x58` -> `'X'`, `0x8A 0x57`/`0x77` -> `'W'`) mid-character. Fixed by shortening `0x003C5CD8` (`28B -> 12B`) and shortening `يمتلك موساشي %d.` -> `لديك: %d`.

## 4. Fix & Byte-Level Verification
- Updated `build/tools/musashi_arabic.py` line 169: `c in "+%_#"`, making `%#a` an atomic LTR token permanently.
- Re-encoded and verified in `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso`:
  - `ct00000.ctd[0832]` (`12B`): `b'%d :\x8a\x9c\x8a\xb5\x8aj\x8a\xa1'`
  - `ct00000.ctd[0836]` (`22B`): `b'\n%#a\n\x8a\xc1%d\xf2\xf4 \x8a\xa0\x8aQ\x8aN\x8a\x9a\x8a\xa5'` (`b'%#a'` intact, `b'a#'` absent)
  - `ct00000.ctd[1103]` (`69B`): `b'\n%d\xf2\xf4 :%#a \x8an\x8a\x8d\x8as\n%+d \x8a\x8a\x8aN\x8a\x95\x8ai \x8a\xbf%+d \x8aS\x8a\xb0\x8a\x99\n%+d \x8a\x87\x8ac \x8a\xbf%+d \x8ap\x8a\xb6\x8a\x9d\x8an\x8aW'` (`b'%#a'` intact, `b'a#'` absent, `69B` template << `128B` buffer)
