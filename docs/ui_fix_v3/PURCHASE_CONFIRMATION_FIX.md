# Equipment Purchase Confirmation Fix (`SLUS-20983`)

## 1. Reported Defects (`media_1796616907405_c19dd015.jpg`)
1. Broken dynamic item name: `سعر a# هو 20000` (reversed `%#a` -> `a#%`).
2. Detached period between price and Munny icon (`20000. Ŧ`).
3. **Hidden Stat-Swap Defect Discovered During Disassembly:** Because `safe_sprintf6` substitutes `%+d` arguments strictly left-to-right in memory, placing `دفاع` to the left of `قوة` (RTL) caused `strength` (`Arg 2`) to populate `دفاع` and `defense` (`Arg 3`) to populate `قوة` (and likewise swapped `focus` <-> `luck` on Line 3!).
4. Buffer pressure: previous 101-byte Arabic template + ~30-byte equipment name = `131 bytes > 128-byte` stack buffer (`0x80` bytes at `0x0021B90C` and `$sp + 0x90..0x10F`).

## 2. Surgical Fixes Implemented
### A. `SY0001.CTD:ct00000.ctd[1103]` (69 bytes << 128-byte limit)
- **New Arabic Template:**
  ```
  \nسعر %#a: [0xF2F4]%d\nقوة %+d، دفاع %+d\nتركيز %+d، حظ %+d
  ```
- **Verified Raw Bytes (`69B`):** `b'\n%d\xf2\xf4 :%#a \x8an\x8a\x8d\x8as\n%+d \x8a\x8a\x8aN\x8a\x95\x8ai \x8a\xbf%+d \x8aS\x8a\xb0\x8a\x99\n%+d \x8a\x87\x8ac \x8a\xbf%+d \x8ap\x8a\xb6\x8a\x9d\x8an\x8aW'`
- Atomic `%#a` preserved (`b"%#a"` present, `b"a#"` absent); worst-case expanded length `69 + 32 + 12 = 113 bytes < 128 bytes`.
- `ct00000.ctd[1104]` (`شراء` / `إلغاء`) preserved cleanly below the 3 stat/price lines.

### B. `CShopNormal::setConfirmWndText` (`0x0021B940..0x0021B94C`, 4 halfword offsets)
Swapped the 2 stat pairs loaded from `CItemParam* ($v0)` so `safe_sprintf6` fills the RTL lines with 100% accurate values:

| VA | Original Instruction | UI Fix V3 Instruction | Effect |
|---|---|---|---|
| `0x0021B940` | `lh $t2, 0x0e($v0)` (luck -> Arg5) | `lh $t2, 0x0c($v0)` (focus -> Arg5) | Rightmost Line 3 (`تركيز`) = Focus |
| `0x0021B944` | `lh $a3, 0x08($v0)` (str -> Arg2) | `lh $a3, 0x0a($v0)` (def -> Arg2) | Leftmost Line 2 (`دفاع`) = Defense |
| `0x0021B948` | `lh $t0, 0x0a($v0)` (def -> Arg3) | `lh $t0, 0x08($v0)` (str -> Arg3) | Rightmost Line 2 (`قوة`) = Strength |
| `0x0021B94C` | `lh $t1, 0x0c($v0)` (foc -> Arg4) | `lh $t1, 0x0e($v0)` (luck -> Arg4) | Leftmost Line 3 (`حظ`) = Luck |
