# Checkpoint Reached Graphic Localization (`SLUS-20983`)

## 1. Root Cause of Lingering English `Checkpoint Reached` (`media_1796616907415_aeeaa24f.jpg`)
Although RC6 localized `EF2230.RTM:check01.tm2` across all 12 `EF2230.RTM` disc copies, a full 1.8 GB raw binary signature scan of `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso` discovered **12 additional embedded copies** of the original English `check01.tm2` (`128×64`, 4bpp, `4,224` bytes) stored directly at **`+0x8E0` inside `EF2230.EVT`**!
- At runtime, the checkpoint crystal event (`EF2230.EVT`) uploaded its embedded `check01.tm2` (`+0x8E0`), causing English `Checkpoint Reached` to still appear in Area 3 and every other checkpoint crystal scene.

## 2. Localization & 24-Copy Disc Fan-Out
- **Localized Graphic:** Crisp pure-white Arabic **`نقطة الحفظ`** rendered on `128×64` 4bpp TIM2 with layered royal-purple/violet neon glow (`RGB(95, 55, 255)` outer halo + `RGB(140, 110, 255)` inner glow) matching the original particle & alpha aesthetic.
- **Exact Byte-Size Preservation:** `4,224` bytes (`16B` TIM2 header + `4,208B` picture/CLUT), 100% round-trip verified (`checkpoint_v3_arabic_roundtrip.png`).
- **Disc Coverage (24/24 Copies):**
  - **12 `EF2230.EVT` copies (`+0x8E0`):** `G003 m2230`, `G101 m16`, `G102 m4/m11/m16`, `G103 m7/m8`, `G104 m3/m9/m15`, `G105 m33`, `G106 m10`.
  - **12 `EF2230.RTM` copies (`check01.tm2`):** synchronized identically to the same `4,224`-byte TIM2.
- **Full-ISO Signature Verification:** Rescanning the entire `1,829,896,192`-byte `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso` for the original English `check01.tm2` pixel signature returned **`0` remaining occurrences**.
