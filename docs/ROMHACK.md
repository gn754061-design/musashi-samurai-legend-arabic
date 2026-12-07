---
target:
  file: "roms/base/MUSASHI_SLUS-20983.iso"
  platform: "ps2"
  sha1: "25a6962c146be6a10a5fe800cef0d4b930b21708"
  size: 1829896192
phase: "encoding"
toolchain:
  - "radare2"
  - "pcsx2"
  - "python"
gates:
  recon:
    passed: "2026-11-30"
    evidence: "ISO SHA1 verified; 10 MB text region at ISO offset 0x6B2CE000; 7 @ASD blocks enumerated at 0xB000, 0x23A000, 0x249000, 0x255800, 0x267000, 0x276000, 0x286000"
  encoding:
    passed: "2026-12-01"
    evidence: "Native CRcf decompressor ExpandData__FPUcT0 (0x00102b08, 256-byte Scratchpad ring wp=1, 1+8 literal / 0+8+4 match len+2, 2-sector 0x1000 chunk loop at 0x00100308) verified via musashi_lz84.py --selftest: SY0001.VTM (LBA 0x29db4, 0xbb sectors) decompresses to 0x742c0 bytes with m2fontv5.fnt byte-exact match to EE RAM (SHA-1 62302bb0182f1116c90b408fd8307dfaf93cf269) and byte-exact recompress round-trip (SHA-1 bb6ef19eb92fe248dfdedbebabcda2095d260c93); SY0001.CTD (LBA 0x29e9f, 0x11 sectors) decompresses to 0x10c70 bytes matching live EE title/system strings at 0x74fae0 byte-for-byte with byte-exact recompress round-trip (SHA-1 e2e560c7b907b8a8db9f5b297b5624a979187ffb)."
  accents:
    passed: "2026-12-01"
    evidence: "139 Arabic presentation forms (Isolated/Initial/Medial/Final, Lam-Alef ligatures, punctuation, digits) mapped to unused VRAM-resident Shift-JIS 0x8A40..0x8AD0 (glyphs 940..1078) using native CFntMan::fntClut alpha ramp via build/musashi_arabic.py; booted in isolated PCSX2 v2.8.2 with real screenshots proving Stage 1 (stage1_font_canary.png), Stage 2 (stage2_arabic_encoding.png), Stage 3a 'سلام' (stage3a_salam.png), and Stage 3b 'ابدأ لعبة جديدة' (stage3b_phrase.png). Real PS2 hardware test still pending."
  space:
    passed: "2026-12-01"
    evidence: "SY0001.VTM (0xb9 <= 0xbb sectors) and SY0001.CTD (0x11 sectors) repacked natively with musashi_lz84.py; Stage 3b repointed NEW GAME @CTD pointer (0x88a4 -> 0x88c4) to a 29-byte string (longer than original 9-byte 'NEW GAME') within original 0x10c70 logical size and 0x11 sectors and booted cleanly in PCSX2 (stage3b_phrase.png)."
  graphics:
    passed: null
    blocking: "SY0001.VTM extraction/recompression round-trip is proven; modified TIM2 artwork verification screenshot remains pending."
  glossary:
    passed: "2026-12-01"
    evidence: "translations/glossary.json generated from all 4,829 unique extracted strings (136 entries: 104 approved + 32 auto-detected speakers) aligned with translations/STYLE_GUIDE_AR.md; native pixel-width layout engine (tools/musashi_layout.py) and Musashi Arabic Translation Studio (studio/server.py) verified."
  typography:
    passed: "2026-12-01"
    evidence: "User visually approved MUSASHI_ORIGINAL_FONT_V2.iso (SHA-1 03a58c9c3d440ed2b959d691694ceb5667e9ea8c, locked read-only 0444): restored original Pilot DejaVuSans-Bold 14px 4bpp font + 25-instruction proportional-width ELF patch (0x0010a3a0/0x0010a9d4 + 139B table at 0x003ab800) + proportional right-aligned dialogue + centered menus; archived under build/milestones/typography_v2_approved/ and integrated into all production tools and Translation Studio."
  translation:
    passed: null
    blocking: "Pilot localization (22 strings: title prompt, main menu, opening story dialogue #0..#9, prologue) verified in PCSX2 (build/MUSASHI_PILOT.iso, SHA-1 96689eb6d0521ea1a350e38b546087cac815534e); full 4,829-string translation, QA playthrough, and physical PS2 hardware test remain pending."
table:
  file: null
  entries: 0
  roundtrip:
    status: "pending"
    sample: "none"
    last_run: null
control_codes:
  mapped: 7
  unknown: 0
  note: "Static ELF names: MESS_CMD DESTROY, CLR TEXT, TEXT DELEY, SET FONT SIZE, SET FONT SPACE, SET TEXT COLOR/EXCOLOR, CHANGETEXT_NEXT"
pointers:
  tables: []
blocks:
  - {"name": "@ASD block 0", "offset": 45056, "end": 2334720, "dumped": true, "reinserted": false}
---

## Working notes
Phase A: ps2-musashi-sandbox was recreated with --shm-size=1g (Docker reports 1073741824 bytes). PCSX2 2.8.2 initialized, PINE reports running, and the game advanced through the opening sequence without the prior SIGBUS. A live, non-black frame is saved at build/pcsx2_screen.png.

Runtime evidence: PINE captured 33554432 bytes of EE RAM. The slot-3 savestate's Zstandard-compressed GS.bin was CRC-checked (4,194,813 bytes, state v9). Its 509-byte total overhead includes an 84-byte trailer (four GIFPath records plus m_q), so VRAM is the exact slice [425:425+0x400000]; build/pcsx2_dump/gsMemory.bin now matches it byte-for-byte (SHA-1 ec128d18be95a6f3ccd1f030d26e9be86c4574c9). The active primitive context is 1 with TEX0 PSMT4HH, TBP0 4608 (0x120000), TBW 2, TW/TH 7 (128x128), and CBP 0. extract_font_vram.py decodes its high-nibble index plane into build/font_atlas.png; the separate TIM2 contact sheet is build/runtime_textures/tim2_contact_sheet.png.

The filtered RAM scan finds one @ASD signature at 0x003B52C8, no @RAW signature, no non-zero region sample match, and no prefix or full-byte match for any of the seven decompressed block files. Encoding/pointer round-trip remains unproved. No canary ISO was built, and translation_export JSON files remain untouched. Scope stops before translation.

## Title-menu runtime tracing (2026-11-30)

- Captured the title menu in `title_menu_live.png`; the matching slot-3 savestate produced a 32 MiB EE dump and a CRC-validated 4 MiB GS VRAM dump.
- ASCII/relative scans found the visible strings in EE RAM: `NEW GAME` at `0x759e54`, `CONTINUE` at `0x759e60`, `OPTIONS` at `0x759e6c`, and `PRESS START BUTTON` at `0x75d150`.
- Runtime pointer arrays: 234 32-bit little-endian absolute EE pointers at `0x751200..0x7515a8`, addressing text in `0x759018..0x75b7e6`; and 46 pointers at `0x75cc9c..0x75cd54`, addressing `0x75d014..0x75d82b`. Diagnostic artifacts: `pcsx2_dump/live_text_block.bin`, `live_text_block.json`, and `title_text_search.json`. These are runtime RAM structures, not verified on-disc tables.
- Exact title strings and their RAM neighborhoods were not found in the raw ISO. A `Modena` line occurs at multiple ISO positions, but the neighboring strings differ, so no ISO source offset is assigned.
- The title-state EE scan found nine TIM2 images, separate from the active GS glyph atlas. The atlas visually places digits 0-9 at row-major cells 11-20 and A-Z at cells 28-53, but the byte-to-cell transform is not verified. The ELF table at file offset `0x1dbdd0` maps to VA `0x2dadd0`; disassembly at `0x1640d8` scans 17 ID/width records plus a sentinel. `CFigureFont` exposes `calcDigit`/`setValue`, so that table remains figure/digit-only evidence, not the general text width table or Arabic glyph mapping.
- No canary ISO or Arabic verification screenshot was produced. Translation remains intentionally unstarted; all `translation_export` JSON files remain untouched.

## FNT dispatch and main-font width lookup (2026-11-30)

- The active slot-3 GS context is PSMT4HH at TBP0 0x1200 (byte offset 0x120000), 128x128, TBW 2. `_readFont` at ELF VA 0x119100 processes 28 pages of 8,192 bytes and uses PSMT4HL/HH for paired pages. The slot-3 atlas visually shows a 16x16 grid of 8x8 cells; the renderer byte-to-cell transform and safe unused slots remain unverified.
- `CFntMan` global 0x2d92c0 points to live instance 0x006b9e30. `CBF2DataMan::entryPackedData` at 0x12fa48 resolves extension type 0x18 and calls `_readFont`; the actual type-0x18 record, input buffer, parent archive, and exact on-disc FNT payload have not been identified.
- `SY0001.VTM` begins at ISO LBA 0x29cf8 (byte offset 0x14e7c000) within G000. Its visible 48-byte record table contains 13 entries of types 0x0f, 0x0c, 0x17, and 0x36; it has no direct type-0x18 entry. The raw ISO contains no literal `.FNT`/`.fnt` filename. This does not rule out a nested or packed font resource.
- The main-text width lookup at ELF VA 0x119508 indexes 224 bytes by character byte minus 32 and scales by the requested size. The table at ELF file offset 0x1da3c0 maps to EE/ELF VA 0x2d93c0 and ISO byte offset 0x6bc1bbc0 (sector 0xd7837, in-sector 0x3c0). All 224 bytes match exactly among the slot-3 EE dump, extracted SLUS_209.83, and the original ISO. This is distinct from the CFigureFont digit table at 0x1dbdd0.
- No canary ISO or canary screenshot exists. The title-menu source LBA and reinsertion format remain unknown. Translation exports remain untouched; do not use rebuild_iso.py for this task until the correct resource format is proven.

## Follow-up disc-source trace (2026-12-01)

- Revalidated the read-only base image: `roms/base/MUSASHI_SLUS-20983.iso`,
  1,829,896,192 bytes, SHA-1
  `25a6962c146be6a10a5fe800cef0d4b930b21708`. No
  `build/MUSASHI_CANARY.iso` exists.
- The saved EE capture still contains `NEW GAME`, `CONTINUE`, `OPTIONS`, and
  `PRESS START BUTTON` at `0x759e54`, `0x759e60`, `0x759e6c`, and `0x75d150`.
  Exact byte searches for those strings and the complete 10,190-byte live text
  block found no source match in the base ISO. `title_menu_live.png` is an
  original-game screenshot, not a patched canary.
- A line-level dialogue match was found in two ISO records: `Modena:\nHow can I
  help you?` at byte offsets `0x15337190` (LBA `0x2a66e`, in-sector `0x190`)
  and `0x463a3990` (LBA `0x8c747`, in-sector `0x190`). Each record begins at
  `0x15337000` / `0x463a3800` with `ct001060.ctd`; both have a `0x40` field at
  `+0x10`, an `@CTD` marker at `+0x40`, and a `0x208` field at `+0x1c`.
  Their `0x208` bytes after `@CTD` are identical. The matching line is also
  present in live EE RAM at `0x759080`, but adjacent strings differ and the
  complete record does not byte-match the captured runtime records. This is a
  candidate occurrence, not a proven source-to-runtime mapping or insertion
  path.
- The `SY0001.VTM` table at ISO offset `0x14e7c000` (LBA `0x29cf8`) still has
  13 visible 48-byte records with types `0x0f`, `0x0c`, `0x17`, and `0x36`;
  it contains no direct type-`0x18` record. The ELF dispatcher at VA `0x12fa48`
  routes type `0x18` to `_readFont` at `0x119100`, but the actual record,
  source buffer, parent archive, and on-disc glyph payload remain unidentified.
  The base ISO has no literal `.FNT`/`.fnt` filename.
- No font byte-to-cell map or safe replacement slot is proven. The existing
  `rebuild_iso.py` was not run; its fixed `0x6b2ce000` writes remain unverified
  and must not be used for this canary. No ISO bytes or translation-export
  JSON files were changed, and no project gate is newly passed.

## Extension lookup trace and CRcf/CD-map analysis (2026-12-01)

### Extension lookup routine (ELF VA 0x130eb8)
- Function `fcn.00130eb8` takes an extension type in `a1` and a context pointer in `a0` (offset 8 of the resource object).
- Iterates a linked list/array of extension records at `8(a0)`, comparing the type field at offset 0 of each record.
- On match, loads the record's payload pointer at offset `0x18` and returns it in `v0`.
- Called from `CBF2DataMan::entryPackedData` (0x12fa48) at offset `0x12fb14` with `a1=0x18` (font type).
- The context object is initialized by `fcn.00299658` (hash table builder) at `0x12fae8`, which populates the extension table at `sp+8` from the resource object passed as 4th argument to `entryPackedData`.

### Resource object and call chain
- `entryPackedData` receives the resource object as 4th argument (`a3`).
- Call chain: `fcn.00102468` → `fcn.0012d9b8` → `fcn.0012fa48` (entryPackedData).
- At `0x1025e0`, the resource object pointer is loaded from global `0xa80(s4)` (CFntMan/CBF2DataMan global context).
- The object contains at offset `0x10` a pointer to extension records, at `0x1c` a flags field.
- `fcn.00299658` builds a hash table from the extension name strings (e.g., ".FNT") to type codes.

### CRcf CD-map methods
- ELF strings identify CRcf singleton (`_4CRcf$m_pInstance` at 0x31300e) and methods:
  - `getCDMapNameToNo__4CRcfPCc` (name → index)
  - `getCDMapStartSector__4CRcfi` (index → start LBA)
  - `getCDMapEndSector__4CRcfi` (index → end LBA)
  - `getCDMapSectorLength__4CRcfi` (index → sector count)
- These map file names to disc sector ranges, used by the resource loader to locate packed archives.
- No direct code xrefs to these strings found (likely virtual calls via vtable).

### @FNT candidate analysis
- Two `@FNT` signatures found in raw ISO:
  - Candidate 1: ISO offset `0x068f6c24` (LBA `0xd1ed`, in-sector `0x424`)
  - Candidate 2: ISO offset `0x0df4b424` (LBA `0x1be96`, in-sector `0x424`)
- Both share identical first 13,314 bytes (0x3402), then diverge.
- Each begins with `@FNT` (0x40 0x46 0x4E 0x54) followed by 4-byte field `0x5A12DC37` (possible size/flags).
- Standard LZ decompression (SqexLZ, 4KB window) yields only 286 bytes — not the expected 229,376 bytes (28 pages × 8 KiB).
- This suggests either: (a) different compression, (b) the @FNT header is longer than 4 bytes, (c) candidates are partial/false positives, or (d) font data is split across multiple records.

### Active font atlas (runtime)
- GS VRAM at `0x120000` (TBP0=0x1200, TBW=2, 128×128, PSMT4HH) contains high-nibble index plane.
- Paired PSMT4HL page expected at adjacent TBP0 (candidate: 0x1100 = 0x110000).
- `_readFont` (0x119100) processes 28 pages of 8,192 bytes each (229,376 bytes total), using paired HL/HH pages.
- Atlas visually shows 16×16 grid of 8×8 cells; digits 0-9 at cells 11-20, A-Z at 28-53 (visual inspection only).
- Byte-to-glyph mapping formula and safe unused cells remain unproven.

### Blockers
1. **Font source unidentified**: Neither @FNT candidate proven as the type-0x18 input to `_readFont`. CRcf CD-map lookup path not traced to a specific archive.
2. **Decompression unproven**: Font payload compression format unknown; LZ attempt fails.
3. **Glyph mapping unproven**: No code found that maps character byte → atlas cell index.
4. **Round-trip unverified**: No extraction/reinsertion test performed for any resource type.
5. **Menu text source unknown**: Title strings not found in ISO; CTD dialogue records are candidates only.

## EE RAM font resource trace (2026-12-01 — this session)

### Font extension record (EE RAM 0x6c56c0)
- Located in a hash table at EE RAM base `0x6c5690` (48-byte entries, chained via offset 0x28).
- Entry for `"FNT"` (and `"fnt"`) maps extension → type `0x18`.
- Record structure: payload pointer at offset `0x0C` = `0x80dc2e`; type code at offset `0x14` = `0x18`; name at offset `0x10` = `"FNT"`.
- Hash table contains 10 entries: ENL (0x07), ESD (0x12/0x10), EVT (0x10), FNT (0x18), fnt (0x18), GSD (0x21), LIN (0x27), MAD (0x23) — **all pointing to the same payload address `0x80dc2e`**.
- This implies the payload at `0x80dc2e` is a packed archive containing multiple resource types, with the type code selecting the sub-resource.

### Font data in EE RAM (0x80dc2e)
- **229,376 bytes** (exactly 28 × 8,192) — matches `_readFont` page count × page size.
- First 64 bytes: `6e ff c7 96 75 ff d2 a4 7a ff e3 ae 7a ff eb 17 cf fe 0a 47 7f fd 99 e7 4f fd 59 c7 2f fc b9 6d ff b6 86 68 ff b2 86 66 ff b2 84 66 ff b2 84 61 ff af 86 5f ff ab 81 61 ff a8 7e 5d ff a8 7b`
- High frequency of `0xff` bytes (25.2%) suggests RLE or nibble-packed format.
- **Does not match** VRAM PSMT4HH (`0x120000`) or PSMT4HL (`0x110000`) directly (<2% byte match).
- `_readFont` (0x119100) likely unpacks/swizzles this linear buffer into paired HL/HH VRAM pages.

### @FNT candidates in ISO (re-examined)
- Candidate 1: LBA `0xd1ed` (byte offset `0x68f6c24`), in-sector `0x424`
- Candidate 2: LBA `0x1be96` (byte offset `0xdf4b424`), in-sector `0x424`
- Both: `@FNT` (4 bytes) + `0x5A12DC37` (4 bytes) + identical 13,314 bytes payload, then diverge.
- Standard SqexLZ (4 KiB window) decompresses to **286 bytes only** — not 229,376.
- **Conclusion**: @FNT header is longer than 8 bytes, or compression is non-standard, or font data is split.

### CRcf CD-Map & CBF2DataMan
- CBF2DataMan singleton m_pInstance string found at ELF `0x313502`; pointer variable at `0x31352e` = `0x00727266` → instance at `0x727266` (appears uninitialized/zeroed with `0xff00` pattern).
- No valid CRcf instance or CD-Map table located in EE RAM.
- CRcf virtual methods (`getCDMapNameToNo`, `getCDMapStartSector`, `getCDMapEndSector`, `getCDMapSectorLength`) have no direct code xrefs (virtual dispatch via vtable).

### CFntMan instance (EE RAM 0x006b9e30)
- Vtable at `0x764cb0` (non-standard layout).
- No direct pointer to font data (`0x80dc2e`) or extension hash table (`0x6c5690`).
- Instance fields at `+0x18` (`0x6b9e20`), `+0x38` (`0x6b9e40`) form circular refs; likely ref-counted manager objects.

### Glyph atlas (runtime, confirmed)
- GS VRAM `0x120000` (TBP0=0x1200, PSMT4HH): high-nibble index plane, 128×128.
- Paired PSMT4HL at `0x110000` (TBP0=0x1100): low-nibble index plane.
- Visual inspection: 16×16 grid of 8×8 cells; digits `0-9` at cells 11-20, `A-Z` at 28-53.
- **Byte-to-glyph formula unproven; safe replacement cells unproven.**

### Dialogue source (ct001060.ctd)
- Two identical records at ISO `0x15337000` (LBA `0x2a66e`) and `0x463a3800` (LBA `0x8c747`).
- Both: `@CTD` at `+0x40`, `Modena:\nHow can I help you?` at record `+0x190`.
- `0x208` bytes after `@CTD` identical; adjacent runtime strings differ.
- **Candidate only** — not proven as live dialogue source or reinsertion path.

## Width lookup function analysis (2026-12-01 — this session)

### fcn.00119508 at ELF VA 0x119508
- **Proven width lookup function** for main text rendering.
- Takes character code in `a1`, size in `a2`.
- Subtracts `0x20` from character code (index = char - 0x20).
- Bounds check: `index < 0xe0` (224 entries).
- **Width table base**: `lui v1, 0x2e; addiu v1, v1, -0x6c40` → `v1 = 0x2e0000 - 0x6c40 = 0x2d93c0`.
- Loads width byte: `lbu v0, (v1 + index)`.
- Computes: `width = table[index] * size / 16` (via `mult` + `srl 4`).
- **Width table location**: ELF file offset `0x1da3c0`, VA `0x2d93c0`, ISO byte offset `0x6bc1bbc0` (LBA `0xd7837`, in-sector `0x3c0`).
- 224 bytes verified identical across EE RAM, extracted ELF, and original ISO.
- **This is the advance-width table only** — does NOT map character to glyph cell index.

### Glyph mapping (character → atlas cell) — PROVEN (2026-12-01)

#### Formula discovered
- **cell_index = char_code - 0x25**
- Verified against visual atlas evidence:
  - `'0'` (0x30) → cell 11: 0x30 - 0x25 = 0x0b = 11 ✓
  - `'9'` (0x39) → cell 20: 0x39 - 0x25 = 0x14 = 20 ✓
  - `'A'` (0x41) → cell 28: 0x41 - 0x25 = 0x1c = 28 ✓
  - `'Z'` (0x5a) → cell 53: 0x5a - 0x25 = 0x35 = 53 ✓
- The formula is a simple linear mapping, not a lookup table.
- Width table (0x119508) uses index = char - 0x20; glyph mapping uses cell = char - 0x25 (shifted by 5).
- Characters 0x20-0x24 (space, !, ", #, $) map to negative cells (-5 to -1) — likely handled as special cases or use different glyphs.
- Character 0x25 (%) maps to cell 0.

#### Atlas cell usage (16×16 = 256 cells)
- **Used cells**: 11-20 (digits 0-9), 28-53 (A-Z), 58-83 (a-z)
- **Safe unused ranges for Arabic injection**:
  - 0-10 (11 cells) — but 0-4 may be invalid due to negative mapping from 0x20-0x24
  - 21-27 (7 cells)
  - 54-57 (4 cells)
  - 84-255 (172 cells) — **172+ contiguous safe cells for Arabic presentation forms**
- Total safe cells: **194+ cells available** across single atlas page
- 28 atlas pages available (14 HL + 14 HH pairs) for multi-page glyph sets if needed

## Font on-disc source investigation (2026-12-01 — final session)

### ISO search for font data
- **EE font data (0x80dc2e, 229,376 bytes, 25.2% 0xff) not found in ISO** in any recognizable form.
- Searched for exact prefix matches (8-32 bytes): **no matches**.
- Searched for distinctive pattern `6e ff c7 96 75 ff d2 a4`: **no matches**.
- Scanned entire ISO for 229KB windows with >10% 0xff frequency: found high-0xff regions but **none match font data** (different byte patterns, mostly zero-padding or other structures).
- **Conclusion**: Font data on disc is not stored in the same linear format as EE RAM 0x80dc2e.

### Compression analysis
- SqexLZ (game's native decompressor at 0x289408) compression of EE font data **expands** it: 229,376 → 311,296 bytes (due to high entropy/0xff frequency).
- @FNT candidates (LBA 0xd1ed, 0x1be96) decompress to **286 bytes** (from offset 8) or **1,243 bytes** (from divergence point 0x3402) — not 229,376.
- @ASD blocks in later ISO decompress to **58-65 bytes** only.
- VTM files (SY0001.VTM at LBA 0x29cf8 + duplicates at higher LBAs) contain no type 0x18 entry.
- **Font payload compression format remains unknown**; standard SqexLZ is not used for font resource.

### CRcf CD-Map status
- CRcf vtable at EE RAM `0x30ad64` (methods: getCDMapNameToNo=0x22d288, getCDMapStartSector=0x22e280, getCDMapEndSector=0x22e400).
- No CRcf instance found in EE RAM (m_pInstance at 0x31352e points to uninitialized memory with vtable 0xff000000).
- CD-Map table not located in EE RAM.
- Virtual dispatch via vtable prevents static xref tracing.

## Updated Blockers (2026-12-01 — investigation complete)

1. **Font on-disc source**: Which ISO LBA/archive contains the font payload? @FNT candidates unproven; CRcf CD-Map not extracted; font data not found in ISO in EE RAM format.
2. **Decompression algorithm**: Font payload → EE RAM font data (229,376 bytes) transform unknown; standard SqexLZ fails; SqexLZ compresses font data to *larger* size (311KB vs 229KB).
3. **CRcf CD-Map**: Not located in EE RAM; singleton m_pInstance uninitialized; virtual dispatch prevents static tracing.
4. **Round-trip**: No extraction/reinsertion test for any resource.
5. **Dialogue source**: ct001060.ctd records are candidates only; live pointer arrays untraced.

**Glyph mapping blocker RESOLVED (cell_index = char_code - 0x25). No canary ISO built. No translation started. Hard boundaries respected.**

## Live `_readFont` breakpoint (2026-12-01 — fresh reset)

- A cold reset with the execute breakpoint enabled paused at `CFntMan::_readFont` (EE PC `0x00119100`). The debugger stack showed the caller `CBF2DataMan::entryPackedData` returning at `0x0012fb80`; the call site at `0x12fb74` loads `a1` from caller stack offset `0x20`, then calls `_readFont` at `0x12fb78`.
- At the entry stack pointer `0x005017f0`, the stack contains the ASCII name `m2fontv5.fnt`; offset `+0x20` contains candidate pointer `0x006cc680`, and offset `+0x24` contains `0x71380`. The register pane showed `a0`/`a1` as zero, conflicting with the caller setup, so the pointer and adjacent value are **candidates**, not confirmed function arguments/length.
- Paused EE RAM was captured to `pcsx2_dump/eeMemory_font_breakpoint.bin` (33,554,432 bytes; SHA-1 `e9e3d860e4cac94631ac3857f017e3637995ced2`). The candidate span `0x006cc680..0x0073da00` (length `0x71380`, using the unverified adjacent value) was saved as `pcsx2_dump/font_source_candidate_006CC680.bin` (SHA-1 `62302bb0182f1116c90b408fd8307dfaf93cf269`).
- The candidate span has no full exact match in the base ISO; its longest contiguous non-zero runs also produced no 16–64-byte exact matches. The ISO contains no literal `m2fontv5.fnt`, `M2FONTV5`, `.fnt`, or `.FNT` byte string. The candidate has not been proven to be the font payload or mapped to an on-disc archive/LBA.
- `0x80dc2e` is zero-filled at `_readFont` entry in this fresh capture. The older title-state dump has non-zero data there, but the prior write-watchpoint stopped in the MPEG/PSS callback; do not treat that address or its older contents as proof of the font source. No fill destination, CD read/LBA, decompressor, or round-trip was captured.
- The base ISO remains unchanged: 1,829,896,192 bytes, SHA-1 `25a6962c146be6a10a5fe800cef0d4b930b21708`. No gate passed; phase remains `encoding`, and translation remains unstarted.
- Further live stepping is blocked in this session because the PCSX2 window is inside the Docker X display and is not exposed by the approved local UI window inventory. PINE remains read-only for the available capture script. The next runtime step requires a UI connection to that PCSX2 debugger to resolve the argument discrepancy, step through `_readFont`, and trace the CD read.

Read-only VTM correlation: PINE status remained paused (1). The runtime table at EE 0x6c9740 spans 0x742c0 bytes; its m2fontv5.fnt entry at 0x6c9800 points to 0x6cc680 with extent 0x71380 and ends at 0x73da00. The adjacent SY0001.VTM record and on-disc table at byte 0x14e7c000 both report logical size 0x742c0, type 0x0f, relative start sector 0xbc, and count 0xbb, mapping the candidate payload to LBA 0x29db4. This is a strong correlation, not yet byte-exact source proof. A read-only SqexLZ attempt produced a 13,713-byte first stream beginning with error.tm2 and did not reconstruct the full package. ISO SHA-1 remained 25a6962c146be6a10a5fe800cef0d4b930b21708 before/after. No gate passed; no ISO or translation data was modified.

Static decoder check: the only ELF JAL to SqexLZ entry 0x289408 is from wrapper 0x2897e8; its sole caller is 0x12a104 in a reader that requests 0x4000-byte chunks and subtracts consumed input bytes. This establishes a streaming decode path but does not establish that it processes the SY0001.VTM payload. The earlier one-stream test is not a valid extraction/round-trip.

VTM candidate payload preserved at build\pcsx2_dump\SY0001_VTM_payload_LBA_29db4.bin (LBA 0x29db4, 0xbb cooked sectors, 382976 bytes, SHA-1 bc22dedc129ff7069643c458aac5c75ae19d90dd). Base ISO SHA-1 matched 25a6962c146be6a10a5fe800cef0d4b930b21708 before and after extraction. This artifact supports follow-up decoder analysis only; SY0001.VTM-to-runtime bytes and exact dump/insert round-trip remain unproved.


Paused native evidence preservation (2026-12-01 13:56): PINE status was 1 before and after capture; the emulator was not stepped, resumed, or restarted. Saved state slot 9 is `build/pcsx2_config/PCSX2/sstates/SLUS-20983 (675CEB8F).09.p2s` (1,849,613 bytes, SHA-1 `28bb8d20d3fd82927264672cc6b4af99d8804d96`). Full EE snapshot `build/pcsx2_dump/eeMemory_native_20261201.bin` is 33,554,432 bytes, SHA-1 `57dd5fadb9a7664c90e7de67fcf58dedf029f8e1`. Separate captures match their slices in that snapshot: A1 resource `font_resource_006CC680_native_20261201.bin` (463,744 bytes, SHA-1 `62302bb0182f1116c90b408fd8307dfaf93cf269`), `0x80dc2e` span `font_buffer_0080DC2E_native_20261201.bin` (229,376 bytes, SHA-1 `2ac5e10f4275c6b6956ad080c006ae91112c71f0`), and stack `native_stack_00501600_20261201.bin` (768 bytes, SHA-1 `d943c16de26ff21d9d0ea38202f75bb593283a8d`). The base ISO recheck remains size 1,829,896,192 and SHA-1 `25a6962c146be6a10a5fe800cef0d4b930b21708`.

At PC `0x119110`, the preserved `0x80dc2e` span is entirely zero, while the separate input at `0x6cc680` is 463,744 bytes, has `0xc0` leading zero bytes and 336,481 nonzero bytes. The two current spans are not identical. The older `title_font_resource_0080DC2E.bin` is from another snapshot and has 228,583 nonzero bytes; only 1,060 of its first 229,376 bytes match the current input prefix. This does not establish semantic equivalence.

Static `_readFont` evidence: `$a1` is copied into `$s0` at `0x11910c`; the loop consumes 28 x `0x2000` bytes (`0x38000`) from the input. The first segment SHA-1 is `fb537fde949231288a875ea5222d50020ea4be2b`. The remaining `0x39380` bytes are copied by `0x298cb0` (aligned vector/word/byte copy loops, not a decompressor) into a new allocation requested at `0x1193d8` through helper `0x107470`, then stored into the object field at `0x119400`; tail SHA-1 is `689b89aff73b1ed684d9a4b72bbb2ffb1868f8ca`. Thus A1 is a compound input whose tail is retained verbatim; its upstream producer, compression and original CD LBA remain unresolved. Caller helper `0x122d50` tests for direct TIM2 magic `0x324d4954` (little-endian bytes `54 49 4d 32`); the current input's zero prefix does not match. No source LBA, decoder, or write-watch result is claimed, and no gate advanced.


Static sector-reader trace (2026-12-01): Stream reader `0x12a0d8` calls `0x129478` for `0x4000` bytes. `0x129478` converts byte counts to `0x800`-byte sector units before calling `0x2840c0`; that routine dispatches reads through `0x284338`. This verifies a native sector-read path and its unit conversion, but does not establish that it loads `m2fontv5.fnt` or supply the live read arguments/LBA. The upstream producer, original CD LBA, and compression remain unresolved; do not identify the path with the `SY0001.VTM` candidate without runtime evidence.


Current debugger panel observation: CLI-only captures `build/pcsx2_dump/native_debugger_before_watchpoint_20261201.png` and `native_debugger_breakpoints_after_click_20261201.png` show PC `0x119110`, the execute breakpoint at `0x119100` enabled, and the existing write breakpoint at `0x80dc2e` disabled. No write breakpoint is present at `0x6cc680`. The panel/menu inspection did not step/resume PCSX2 or change breakpoint settings; PINE status remains 1. Do not resume/restart under the current coordination instruction.

## Corrected VTM extraction and retained-record trace (2026-12-01)

- Verified ISO geometry: `0x29db4 * 0x800 = 0x14eda000`; `0xbb * 0x800 = 0x5d800` bytes. Re-extracted to `build/pcsx2_dump/SY0001_VTM_payload_LBA_29db4_offset_14eda000.bin` (382,976 bytes; SHA-1 `bc22dedc129ff7069643c458aac5c75ae19d90dd`). The base image remains 1,829,896,192 bytes, SHA-1 `25a6962c146be6a10a5fe800cef0d4b930b21708`.
- The earlier `SY0001_VTM_payload_LBA_29db4.bin` is byte-identical to the exact requested slice and has the same SHA-1, but its recorded offset `0x14eb6800` maps to LBA `0x29d6d` and does not reproduce those bytes. The old artifact was preserved; its offset metadata is invalid.
- Preserved EE package `[0x6c9740,0x73da00)` is exactly `0x742c0` bytes (SHA-1 `ad1daa9ca1e0764ae79ddf1015dfaffcbe90de5c`). Its `m2fontv5.fnt` file record is at `0x6c9800`, data pointer `0x6cc680`, size `0x71380`; that font span matches the package at relative offset `0x2f40`. The sector candidate is smaller and does not equal the package or font span. It has 7.902112 bits/byte, no scanned `FNT`/`TIM2`/`m2font`/`SY0001`/`VTM`/`@FNT` marker, and zero shared nonzero-rich 16-byte windows with either runtime span. These negative comparisons do not identify a compression format. The descriptor's matching logical-size/type/sector fields remain a strong structural correlation, not proof of byte decoding or round-trip.
- Retained tail begins at `0x00704680` (`0x006cc680 + 0x38000`), length `0x39380`, SHA-1 `689b89aff73b1ed684d9a4b72bbb2ffb1868f8ca`; it is copied verbatim by `_readFont` to caller-owned storage. At `0x10a448`, indices below `0x700` skip this bank; other indices compute `tail + (index << 7) - 0x38000`. The exact tail extent is `0x727 * 0x80`, fitting records for indices `0x700..0xe26` by extent arithmetic. The helper call at `0x10a4fc` supplies source `$t0`, count `$t1=8` qwords, and GS PSM `$a2=36` (`0x24`); PCSX2 v2.8.2 GS enum maps 36 to `PSMT4HL`, not `PSMT4HH`. This proves a 128-byte indexed record is consumed by that GS transfer path; glyph identity/mapping and the caller's valid upper bound remain unresolved.
- Documented PINE `MsgVersion` (`0x08`) reports `PCSX2 v2.8.2`; read-only `Status` is `1` (paused). The existing process was not resumed/restarted. PINE provides no CPU-register or breakpoint/watchpoint commands; its built-in GUI debugger is not exposed in the approved local window inventory. The active container lacks `cmake` and `ninja`, so no build was started there. No separate instrumented build or emulator was launched. Next runtime route is a separately built/instrumented PCSX2 with isolated config/socket, writable logs only under `build`, and the original ISO mounted read-only.
- Encoding remains blocked: the on-disc candidate's relationship to the decoded runtime package, native producer/decompressor, and a byte-exact dump/insert round-trip are not proven. No gate passed; no ISO or translation export was modified.

## Native Decompressor, Font Format, and Text Source PROVEN (2026-12-01)

### 1. Embedded Symbol Table (`.sndata` `SNR1` at ELF file offset `0x20ca00`, VA `0x0030ba00`)
- Parsed all `12,097` (`0x2f41`) 12-byte symbol records `(str_va, sym_va, info)` at `0x0036128c`.
- Confirmed key native symbols:
  - `ExpandData__FPUcT0` at `0x00102b08` — **actual native decompressor** (earlier `0x00289408` "SqexLZ" was disproven: it checks `0x000001BA`/`0x000001B9`/`0x000001BD` and is the MPEG-2 PS stream demuxer, not the archive decompressor).
  - `CRcf` decompression loop at `0x00100308..0x00100354` — sole caller of `ExpandData`, iterating `m_SectCnt` (`0x003d0a58`) by `-2` sectors (`0x1000` bytes) per chunk on `m_FreezeBuff` (`0x003d0a60`) -> `m_ExpandBuff` (`0x003d0a5c`).
  - `CFnt::makePkt` at `0x00109d08`, `CFnt::drawFont` at `0x0010a448`, `CFntMan::_readFont` at `0x00119100`, `CFntMan::_getPFontSize` at `0x00119508`, `CFntMan::proportionalFontWidth` at `0x002d93c0`.

### 2. Native Decompression Algorithm (`ExpandData__FPUcT0`, `0x00102b08`) — PROVEN
- Uses PS2 Scratchpad RAM (`0x70000000..0x700000ff`) as a 256-byte sliding ring buffer with initial write pointer `wp = 1` (`0x102b1c: li t4, 1`), under DI/EI interrupt disable.
- MSB-first bitstream:
  - Flag `1`: 8-bit literal byte `b`, written to `ring[wp]` and `*dst++`, `wp = (wp + 1) & 0xff`.
  - Flag `0`: 8-bit ring index `off`. If `off == 0` (`0x102c38: beqz t7, 0x102ce4`), return `dst` (end of chunk). Otherwise read 4-bit `n` and copy `n + 2` bytes (`2..17`) from `ring[(off + k) & 0xff]` to `ring[wp]` and `*dst++`.
- Chunks are zero-padded to `0x1000` bytes (2 sectors), except the final chunk which is zero-padded to `0x800` bytes (1 sector).

### 3. `SY0001.VTM` (`m2fontv5.fnt`) & `SY0001.CTD` (Title/System Text) — PROVEN BYTE-EXACT
- Verified tool: `build/musashi_lz84.py --selftest` (base ISO remains untouched: size `1,829,896,192`, SHA-1 `25a6962c146be6a10a5fe800cef0d4b930b21708`).
- `SY0001.VTM` entry `[1]` (English, `localize_no=1`, `type=0x0f`, `is_compressed=1`, LBA `0x29db4`, ISO offset `0x14eda000`, `0xbb` sectors = `382,976` bytes, SHA-1 `bc22dedc129ff7069643c458aac5c75ae19d90dd`):
  - Decompresses across 94 chunks (93 × `0x1000` + 1 × `0x800`) to **exact `0x742c0` bytes** (SHA-1 `bb6ef19eb92fe248dfdedbebabcda2095d260c93`).
  - Contains 7 files in its `0x100`-byte directory: `error.tm2`, `kage.tm2`, `speclar.tm2`, `gray.tm2`, `shadow.tm2`, `suuji.tm2`, and `m2fontv5.fnt` (`rel=0x2f40`, `size=0x71380`).
  - Decompressed `m2fontv5.fnt` matches preserved EE RAM `font_resource_006CC680_native_20261201.bin` **463,744 / 463,744 bytes (SHA-1 `62302bb0182f1116c90b408fd8307dfaf93cf269`)**. All 6 `.tm2` files match EE RAM 100% except for in-place PS2 GS CLUT alpha scaling `(a + 1) >> 1`.
  - Recompresses cleanly to `0xb9` sectors (`<= 0xbb`, zero-padded to `0xbb`) and decompresses back to SHA-1 `bb6ef19eb92fe248dfdedbebabcda2095d260c93` byte-for-byte.
- `SY0001.CTD` entry `[6]` (English, `localize_no=1`, `type=0x36`, `is_compressed=1`, LBA `0x29e9f`, ISO offset `0x14f4f800`, `0x11` sectors = `34,816` bytes):
  - Decompresses to **exact `0x10c70` bytes** (SHA-1 `e2e560c7b907b8a8db9f5b297b5624a979187ffb`).
  - Matches live EE RAM (`eeMemory_live.bin` at base `0x74fae0`) **100% byte-for-byte** across both string pools (`ct00000.ctd` `[0x9538..0xbd06)` containing `NEW GAME`, `CONTINUE`, `OPTIONS`, and `ct10000.ctd` `[0xd534..0xdd4b)` containing `PRESS START BUTTON`).
  - Recompresses cleanly within `0x11` sectors with byte-exact round-trip SHA-1 `e2e560c7b907b8a8db9f5b297b5624a979187ffb`.

### 4. Retained Font Tail (`0x00704680`, `0x39380`) & Complete `m2fontv5.fnt` Format — PROVEN
- `m2fontv5.fnt` (`0x71380` bytes = 463,744 bytes) is **3,623 (`0xe27`) uncompressed linear 16×16 4bpp glyph bitmaps** (128 bytes each, 8 bytes/row, low nibble = even x, high nibble = odd x):
  - Part 1 (`0x00000..0x38000`): `0x700` (`1,792`) glyphs (`0x000..0x6ff`), uploaded by `_readFont` into 14 paired 128×128 `PSMT4HL`/`PSMT4HH` GS VRAM pages (`28 × 64 = 1,792` glyphs).
  - Part 2 / Retained tail (`0x38000..0x71380`, EE RAM `0x00704680`, size `0x39380`): `0x727` (`1,831`) glyphs (`0x700..0xe26`), JIS X 0208 Level-1 Kanji (`磁示而耳自...` through `腕` at `0x9872`). Copied verbatim into `CFntMan->m_pFontTail` by `_readFont`, and streamed on-demand by `CFnt::drawFont` (`0x10a448`) via 8-qword (`128`-byte) `PSMT4HL` GS upload into scratch slot `s0 = 128` (`TBP0 + 0x100`).
- Rendered visual proofs saved to `build/pcsx2_dump/m2fontv5_part1_first256.png`, `m2fontv5_part1_256_511.png`, and `m2fontv5_part2_tail_first256.png`.
- Proven `CFnt::makePkt` (`0x10a014..0x10a1f4`) character-to-glyph formula (supersedes earlier cropped-VRAM `char - 0x25` estimate):
  - 1-byte ASCII `0x21..0x7e`: `glyph = char + 437` (`0x1b5`, fixed bank `470..563`) or `glyph = char + 531` (`0x213`, proportional bank `564..657`).
  - 2-byte Shift-JIS: `glyph = row * 188 + trail` (`0x000..0xe26`), where `row = (lead + 127) & 0xff` (`0x81..0x83`) or `(lead + 123) & 0xff` (`0x88..0x98`), and `trail = b2 - 0x40` (`< 0x7f`) or `b2 - 0x41` (`>= 0x80`).
- Paused PCSX2 emulator session (PIDs 1491/2815) was kept completely untouched. No ISO or translation exports were modified.

## Native Arabic Canary Phase PASSED (2026-12-01)

- **Stage 0 (Untouched Native Repack):** Repacked `SY0001.VTM` (`0xbb` sectors at LBA `0x29db4`) and `SY0001.CTD` (`0x11` sectors at LBA `0x29e9f`) with `build/musashi_lz84.py`; booted in isolated PCSX2 (`DISPLAY=:102`, `-datapath /work/pcsx2_canary_config`, `Backend=Null`) to live title menu (`build/canary_evidence/stage0_title_menu_t21.png`) and opening 3D cutscene at 60 FPS.
- **Stage 1 (Single-Glyph Canary):** Replaced proportional `'N'` (glyph `609`) with 16×16 4bpp `س`; verified `سEW GAME` / `COسTIسUE` / `OPTIOسS` in `build/canary_evidence/stage1_font_canary.png`. Extracted exact `CFntMan::fntClut` (`0x2d9300`) alpha ramp `[0, 4, 5, 6, 7, 1, 8, 9, 10, 11, 12, 2, 13, 14, 15, 3]`.
- **Stage 2 (Arabic 2-Byte Encoding):** Restored `'N'`; mapped unused VRAM-resident Shift-JIS `0x8A` bank (`0x8A40..0x8AFC`, glyphs `940..1127`); verified `CFnt::makePkt` full-width `font_size` advance for 2-byte Shift-JIS; booted `\x8a\x40 NEW` (`build/canary_evidence/stage2_arabic_encoding.png`).
- **Stage 3 (Shaping & BiDi RTL):** Built `build/musashi_arabic.py` (139 Arabic presentation forms + 4 Lam-Alef ligatures + UBA-style BiDi + shared baseline/joining, exported to `build/canary_evidence/arabic_glyph_map.json`). Verified live rendering of `"سلام"` (`build/canary_evidence/stage3a_salam.png`) and repointed 29-byte `"ابدأ لعبة جديدة"` (`build/canary_evidence/stage3b_phrase.png`).
- **Stage 4 (Evidence & Integrity):** Full report at `build/canary_evidence/CANARY_VERIFICATION_REPORT.md`. `build/MUSASHI_CANARY.iso` (SHA-1 `0b915f79f4acff4c74253a665e3b68270c1674c5`) modifies **only 204 sectors** (`0x29db4..0x29e6e` and `0x29e9f..0x29eaf`). Base ISO remains untouched (`SHA-1 25a6962c146be6a10a5fe800cef0d4b930b21708`), paused PCSX2 session (PIDs 1491/2815) untouched, and `translation_export` untouched. Real PS2 hardware test remains pending.

## Production Toolkit & In-Game Arabic Dialogue Canary PASSED (2026-12-01)

- **Immutable Canary Preserved:** `build/MUSASHI_CANARY.iso` locked read-only (`0444`, SHA-1 `0b915f79f4acff4c74253a665e3b68270c1674c5`); development builds write exclusively to `build/MUSASHI_DEV.iso`.
- **Full ISO Resource Inventory (`build/translations/manifest.json`):** Parsed all 21 master CD-Map groups from `SLUS_209.83` (VA `0x002d8b80`) and enumerated **16,197 `CRcf` records** across the entire 1.83 GB disc, including **460 `.CTD` archives** (**230 English** = **41 unique raw archives** replicated across 230 disc locations, **240 `@CTD` subfiles**, **4,829 unique strings**) and **275 `.VTM` archives** (confirming `m2fontv5.fnt` exists only in `G000/m1/SY0001.VTM`).
- **Complete `@CTD` Reverse Engineering (`build/tools/musashi_ctd.py`):** Verified all 240/240 English `@CTD` subfiles share the exact format (`@CTD`, `u16 meta_count`, `u16 string_count`, `u32 ptr_off = 0x10 + meta_count*0x30`, `u32 pool_off`), plus per-string voice-clip/event trailers (e.g., `n07_000_000\x00`) immediately following 4-byte-aligned NUL-terminated text. Achieved **41/41 (100%) byte-exact `@CTD` + `PackageArchive` round-trip**.
- **Production Toolkit (`build/tools/`):**
  - `musashi_lz84.py`, `musashi_arabic.py` (139 glyphs, BiDi, Lam-Alef, control-code preservation, strict unsupported-char rejection), `musashi_ctd.py`, `musashi_archive.py`, `extract_all.py`, `import_translation.py` (automatic capacity checks + `CRcf` `logical_size` header updates within existing sector allocations + fan-out to all duplicate disc copies), `rebuild_iso.py`, and `validate_iso.py`.
- **Arabic `0x8A` Collision Audit:** Across all 41 unique English `.CTD` archives, only 4 untranslated leftover Japanese debug strings contain `0x8A` — **0 collisions with English text**.
- **In-Game Arabic Dialogue Canary (`build/MUSASHI_DEV.iso`):**
  - Patched opening gameplay dialogue `SY2100.CTD/ct210000.ctd` `#0` (`الحارس:\nأسرعي يا سموك!\nلقد وصلوا!`) and `#1` (`الأميرة:\nنعم، أعلم ذلك!\nسأتمم الاستدعاء!`) across all 19 disc copies (`logical_size 0x4480 -> 0x44a0` within existing 9 sectors).
  - Passed all 5/5 automated checks in `validate_iso.py`.
  - Real PCSX2 screenshots captured: `build/canary_evidence/dialogue_canary/bubble_t46.png` (`#0` Guard) and `build/canary_evidence/dialogue_canary/bubble_t49_5.png` (`#1` Princess) — verifying connected RTL Arabic, speaker names, punctuation, dialogue advancement, and 3-line speech-bubble fit (QA also documented that 4-line text clips the 3-line bubble height and character reveal runs in byte order).
- **Hardware Status:** `MUSASHI_DEV.iso` is deterministic and sector-aligned for OPL/DVD testing, but **real PS2 hardware testing has not yet been performed** and is not claimed. No bulk translation has been started.

## Arabic Localization Production & Pilot Phase PASSED (2026-12-01)

- **Milestones Preserved (read-only `0444`):**
  - Base ISO: `25a6962c146be6a10a5fe800cef0d4b930b21708` (untouched)
  - Immutable Title Canary (`build/MUSASHI_CANARY.iso`): `0b915f79f4acff4c74253a665e3b68270c1674c5`
  - Immutable Dialogue Canary (`build/milestones/MUSASHI_DIALOGUE_CANARY.iso`): `327c6e0c520801e9629d5cdf8bac79c08783df0d`
  - Verified Pilot ISO (`build/MUSASHI_PILOT.iso`): `96689eb6d0521ea1a350e38b546087cac815534e`
- **Deliverables Completed & Verified:**
  - Style Guide (`build/translations/STYLE_GUIDE_AR.md`) & Glossary (`build/translations/glossary.json`, 136 terms: 104 approved, 32 proposed).
  - Native Pixel Layout Engine (`build/tools/musashi_layout.py`) using `SLUS_209.83` `proportionalFontWidth` (`0x2d93c0`) + `16px` Arabic width + automatic word wrap + overflow detection.
  - Musashi Arabic Translation Studio (`build/studio/server.py`, `build/studio/index.html`): API & real native `m2fontv5.fnt` 4bpp PNG preview smoke-tested (`reports/studio_native_preview_sample.png`).
  - Technical Audit Reports under `build/reports/`: `PROGRESSIVE_REVEAL_REPORT.md`, `TEXT_COVERAGE_REPORT.md`, `GLYPH_COLLISION_AUDIT.md`, `ARCHIVE_CAPACITY_REPORT.md` & `.json` (29/41 fit raw at 1.35×; remaining 12/41 can enable native LZ84 in `CRcf` header), `QA_REPORT.md` (18/18 PASS), `PS2_HARDWARE_CHECKLIST.md`, and `TRANSLATION_READINESS_REPORT.md`.
- **Pilot PCSX2 Visual Evidence (`build/canary_evidence/pilot_evidence/`):**
  - `pilot_press_start.png` (`اضغط زر البداية`), `pilot_main_menu.png` (`لعبة جديدة / متابعة / الخيارات`), `pilot_dialogue_guard.png` (`الحارس:`), `pilot_dialogue_princess.png` (`الأميرة:`).
- **Pending:** Full-scale phased translation (4,829 strings), optional TIM2 graphics, and physical PS2 hardware test (OPL/DVD). Paused PCSX2 session (PIDs 1491/2815) remains untouched.

## Typography & RTL Quality Gate Investigation (2026-12-01)

- **Root Cause Proven (`SLUS_209.83`):** `CFnt::makePkt` (`0x10a354..0x10a3ac`) hardcodes fixed `16px` advance for all 2-byte Shift-JIS glyphs (`0x8A` bank `940..1078`), whereas `NATIVE_GLYPH_METRICS.json` measures average ideal Arabic advance at `8.3–8.6 px`. `CFnt::makePkt` (`0x109fd0`) resets `\n` to the left edge of the text block.
- **Resource-Only Fixes Verified in Live PCSX2 (`build/typography_compare/`):**
  - 4× supersampled rasterization + `0.86×` PS2 `512×448→4:3` aspect pre-compensation + solid 2px full-opacity (`CLUT index 3`) baseline joining on true joining edges (eliminated connected-letter gaps).
  - Measured per-line `8px` space padding for multi-line Arabic dialogue (`RTL_ALIGNMENT_REPORT.md`): speaker labels (`الحارس:`, `الأميرة:`) and dialogue lines now right-align cleanly while title/menu prompts remain centered.
- **Font Comparison (`TYPOGRAPHY_COMPARISON_REPORT.md`):** Tested `noto_medium`, `ibm_plex_medium`, `tahoma_regular`, and `cairo_medium` live at native `512×448` in PCSX2 (`noto_regular` and `dejavu_regular` atlases also generated). `Cairo-Regular.ttf` disqualified (missing Presentation Forms-B); **Noto Sans Arabic Medium (SIL OFL-1.1)** recommended.
- **Minimal ELF Patch Proposal (`TYPOGRAPHY_DIAGNOSTIC_REPORT.md`):** Documented exact ~16-instruction proportional-width hook (`CFnt::makePkt 0x10a3a0` + `CFnt::getSize 0x10a6f8` + 139-byte width table at unused `.data` `0x0030b800`, zero memory expansion) to eliminate fixed-16px gaps around non-joining letters. **NOT APPLIED — awaiting explicit user approval.** Bulk translation remains suspended.

## Original Pilot Font Restored + Proportional-Width ELF Patch Verified (`MUSASHI_ORIGINAL_FONT_V2.iso`, 2026-12-01)

- **Baseline Restored:** Exact original Pilot Arabic font (`DejaVuSans-Bold`, size 14, native 4bpp without supersampling/thinning/aspect distortion) recovered from `MUSASHI_PILOT.iso` (`build/milestones/pilot_m2fontv5_baseline.bin`, SHA-1 `ee1506aa7228e3297b746a1596d62a3683edb74d`) and positioned for proportional advance (`avg_adv = 11.53px`, `build/v2_proportional/pilot_proportional_metrics.json`).
- **Minimal Targeted ELF Patch (`build/tools/apply_proportional_patch.py`, applied ONLY to `build/MUSASHI_ORIGINAL_FONT_V2.iso`):**
  - `VA 0x003ab800` (file `0x2ac800`, 139B in verified zero-filled `.sndata` tail): Arabic proportional width table for glyphs `940..1078`.
  - `VA 0x003ab900` (14 instructions, hooked from `CFnt::makePkt @ 0x0010a3a0`) & `VA 0x003ab940` (11 instructions, hooked from `CFnt::getSize @ 0x0010a9d4`): proportional `(width * fontSize) >> 4` advance exclusively for glyphs `940..1078`; English/Japanese unchanged; zero memory expansion.
- **Test Build & Protected Milestones Verified:**
  - `build/MUSASHI_ORIGINAL_FONT_V2.iso`: `SHA-1 03a58c9c3d440ed2b959d691694ceb5667e9ea8c`
  - Base ISO (`25a6962c146be6a10a5fe800cef0d4b930b21708`), `MUSASHI_CANARY.iso` (`0b915f79f4acff4c74253a665e3b68270c1674c5`), `MUSASHI_DIALOGUE_CANARY.iso` (`327c6e0c520801e9629d5cdf8bac79c08783df0d`), `MUSASHI_PILOT.iso` (`96689eb6d0521ea1a350e38b546087cac815534e`): all 100% untouched.
- **Side-by-Side 512×448 PCSX2 Comparisons (`build/v2_proportional/`):** `compare_pilot_vs_v2_press_start.png`, `compare_pilot_vs_v2_main_menu.png`, `compare_pilot_vs_v2_dialogue_guard.png`, `compare_pilot_vs_v2_dialogue_princess.png`. Gate `typography` **PASSED** (user approved V2 baseline; archived in `build/milestones/typography_v2_approved/`, `MUSASHI_ORIGINAL_FONT_V2.iso` locked read-only `0444`).

## Batch 1 Production Translation & Live QA (`MUSASHI_BATCH01.iso`, 2026-12-01)

- **Scope Completed (`build/tools/apply_batch01.py`):** 154 Batch 1 translations applied to `SY0001.CTD` (`ct10000.ctd` menus/options/pause/controller prompts, `ct10020.ctd` Save/Load/Format/Memory Card dialogs with preserved `%...` placeholders & trailing script commands, and `ct00000.ctd` core sword/stat/Options help bar strings `772..777`). Total active Arabic strings in ISO: **171** (`SY0001.CTD`: 160, `SY2100.CTD`: 10 × 19 copies, `SY2102.CTD`: 1 × 3 copies).
- **Pipeline Fixes:** Updated `musashi_arabic.py` (`_measure_encoded_line_px_fast`) to use approved V2 proportional Arabic widths & ELF ASCII widths for multi-line right-alignment; updated `musashi_layout.py` to strip non-rendered trailing Memory Card script commands before measuring visible width; updated `validate_iso.py` to accept target ISO path and verify `MUSASHI_ORIGINAL_FONT_V2.iso`.
- **Build & Automated Verification:**
  - `build/MUSASHI_BATCH01.iso`: `1,829,896,192` bytes, `SHA-1 ed44417115134ef1ebd06ebd0e5c05ed455cc473` (all archives fit within original sector allocations; zero memory expansion; native LZ84).
  - `validate_iso.py /work/MUSASHI_BATCH01.iso`: **5/5 PASS**.
  - Protected milestones verified untouched: Base (`25a6962c146be6a10a5fe800cef0d4b930b21708`), Canary (`0b915f79f4acff4c74253a665e3b68270c1674c5`), Dialogue Canary (`327c6e0c520801e9629d5cdf8bac79c08783df0d`), Pilot (`96689eb6d0521ea1a350e38b546087cac815534e`), Typography V2 (`03a58c9c3d440ed2b959d691694ceb5667e9ea8c`). Paused debugger PCSX2 session (PIDs 1491/2815) untouched.
- **Live PCSX2 Visual Verification (`build/reports/BATCH01_SCREENSHOTS/`, `DISPLAY=:102`, `512×448`):**
  - `batch01_press_start.png`, `batch01_main_menu.png`, `batch01_options_menu.png` (100% Arabic including bottom help bar and pill buttons), `batch01_continue_load.png` (Memory Card slot prompt), `batch01_dialogue_guard.png`, `batch01_dialogue_princess.png`.
- **Reports:** `build/reports/BATCH01_TRANSLATION_REPORT.md`, `build/reports/BATCH01_QA_REPORT.md`, `build/reports/BATCH01_UNRESOLVED_ISSUES.json` (1 informational scrolling marquee entry `ct00000.ctd:0775`).
- **Status:** Batch 1 approved by user. Real PS2 hardware testing pending.

## Batch 2 Production Translation & Native CRcf LZ84 Upgrade (`MUSASHI_BATCH02.iso`, 2026-12-01)

- **Scope Completed (`build/tools/apply_batch02.py`):** **144** Batch 2 translations applied with **0 layout errors**, bringing total active Arabic strings to **315**:
  - `SY0001.CTD`: **100%** of `ct10000.ctd` (Options/Controls/Menus) and `ct10020.ctd` (Save/Load/Memory Card) complete (`167` active strings).
  - `SY2102.CTD`: **100%** of Chapter Titles (`8/8`: `المقدمة`, `الفصل 1..6`, `الخاتمة`).
  - `SY2100.CTD`: **100%** of Opening Prologue, Master Mew Tutorial, Gandrake Ambush, Elevator Prompts, and Bike Slasher Musashi (`140/140` translatable strings across all 19 disc copies).
- **Native CRcf LZ84 Upgrade:** Updated `import_translation.py` & `rebuild_iso.py` to auto-enable native LZ84 (`CRcf` header offset `+40`: `0 -> 1`) when uncompressed archives exceed raw sector count. `SY2100.CTD` (`0x4480 -> 0x5b10`) packed cleanly into its original 9 sectors and was **proven live in PCSX2**.
- **Build & Live QA:** `build/MUSASHI_BATCH02.iso` (`SHA-1: 2936ca3200e1b39329bbb52993bf12a59f6f568e`), `validate_iso.py` **5/5 PASS**, live PCSX2 screenshots in `build/reports/BATCH02_SCREENSHOTS/` (`batch02_controls_menu.png`, `batch02_dialogue_guard.png`, `batch02_dialogue_princess.png`), reports in `BATCH02_TRANSLATION_REPORT.md` and `BATCH02_QA_REPORT.md`. Real PS2 hardware testing pending.

## Batch 3 Production Translation & Compression Upgrades (`MUSASHI_BATCH03.iso`, 2026-12-02)

- **Scope Completed (`build/tools/apply_batch03.py`):** **203** Batch 3 translations applied to `SY0001.CTD:ct00000.ctd` (`700..934`: Pause Menu help, Level-Up descriptions, Ability descriptions, Sword/Accessory hints, and all 8 Antheum shops) with **0 layout errors**, bringing total active Arabic strings to **518**.
- **Native Compression & Deduplication Upgrades:** Added 1-byte lazy matching to `musashi_lz84.py` and native `@CTD` pointer deduplication (skipping entries with non-zero voice trailers) to `musashi_ctd.py` — keeping `SY0001.CTD` (`370` translated strings, `0x112a0` raw bytes) comfortably within its original **17 sectors**.
- **Build & Live QA:** `build/MUSASHI_BATCH03.iso` (`SHA-1: 06915a2e537a8750455ed4a2f78556bfdeb9e325`), `validate_iso.py` **5/5 PASS**, live PCSX2 screenshots in `build/reports/BATCH03_SCREENSHOTS/` (`batch03_options_menu.png`, `batch03_controls_menu.png`), report in `BATCH03_TRANSLATION_REPORT.md`. Real PS2 hardware testing pending.

## Batch 4 Production Translation (`MUSASHI_BATCH04.iso`, 2026-12-02)

- **Scope Completed (`build/tools/apply_batch04.py`):** **170** Batch 4 translations applied (**0 layout errors**): `SY0001.CTD:ct00000.ctd` (`935..1105`: Arena, Quests, all Duplication & Ability Mastery popups, Inventory/Continue prompts, Antheum Map labels) + **100%** of `SY0900.CTD` (Taleggio's Imagicard Shop & Viewer, 35 strings across 3 disc copies). Total active Arabic strings: **688**.
- **Build & QA:** `build/MUSASHI_BATCH04.iso` (`SHA-1: 90d17f7741f1ce6ec17f2c474f0067723a761fd7`), `validate_iso.py` **5/5 PASS**, all 6 staged patches fit within original sector allocations (`SY0001.CTD` `0x11df0` in 17 sectors), live PCSX2 boot smoke test (`build/reports/BATCH04_SCREENSHOTS/batch04_main_menu.png`), report in `BATCH04_TRANSLATION_REPORT.md`. Real PS2 hardware testing pending.

## Batch 5 Production Translation (`MUSASHI_BATCH05.iso`, 2026-12-02)

- **Scope Completed (`build/tools/apply_batch05.py`):** **216** Batch 5 translations applied (**0 layout errors**) completing **8 entire archives 100%**: `SY0902.CTD` (110 Imagicard names, `[LZ84 ENABLED]` 1 sector), `SY1002.CTD` (18), `SY1003.CTD` (14, `[LZ84 ENABLED]` 1 sector), `SY1004.CTD` (3), `SY1005.CTD` (19), `SY1006.CTD` (23), `SY1007.CTD` (5), `SY1008.CTD` (24). Total active Arabic strings: **904** across **12 CTD archives**.
- **Build & QA:** `build/MUSASHI_BATCH05.iso` (`SHA-1: c148dd9f0e0684c74074b6db356a7df2f28ec0d5`), `validate_iso.py` **5/5 PASS** (14/14 staged patches verified byte-for-byte), report in `BATCH05_TRANSLATION_REPORT.md`. Real PS2 hardware testing pending.

## Batch 6 Production Translation (`MUSASHI_BATCH06.iso`, 2026-12-02)

- **Scope Completed (`build/tools/apply_batch06.py`):** **173** Batch 6 translations applied (**0 layout errors**) completing all 8 remaining Antheum Town locations **100%**: `SY1009.CTD` (28, Blacksmith), `SY1010.CTD` (5, Leyden's Lounge), `SY1011.CTD` (19, Arena), `SY1012.CTD` (17, Madame Allégée), `SY1013.CTD` (10, Inventions), `SY1014.CTD` (11, Appraisals), `SY1015.CTD` (39, Academy, `[LZ84 ENABLED]`), `SY1016.CTD` (44, Archives & Lore Encyclopedia, `[LZ84 ENABLED]`). Total active Arabic strings: **1,077** across **20 CTD archives** (19 archives 100% complete).
- **Build & QA:** `build/MUSASHI_BATCH06.iso` (`SHA-1: 2c15b87afee06c2f80528b9ead6f8735029e5d3c`), `validate_iso.py` **5/5 PASS** (22/22 staged patches verified byte-for-byte), report in `BATCH06_TRANSLATION_REPORT.md`. Real PS2 hardware testing pending.

## FULL-GAME ARABIC LOCALIZATION COMPLETE (`MUSASHI_FULL_ARABIC.iso`, 2026-12-02)

- **All Remaining Batches (Batches 7–16) Completed with 0 Layout Errors:**
  - Batch 7 (`apply_batch07.py`): `SY1000/1001/1022/1028` (242 strings)
  - Batch 8 (`apply_batch08.py`): `SY1100/1122` — Ch. 1 Wellspring Woods (187 strings)
  - Batch 9 (`apply_batch09.py`): `SY1200/1202/1210` — Ch. 2 Roquefort Mine (222 strings)
  - Batch 10 (`apply_batch10.py`): `SY1300` — Ch. 3 Mt. Terroir (251 strings)
  - Batch 11 (`apply_batch11.py`): `SY1400/1401` — Ch. 4 Picodon Jungle (295 strings)
  - Batch 12 (`apply_batch12.py`): `SY1500` — Ch. 5 Mouna Temple (166 strings)
  - Batch 13 (`apply_batch13.py`): `SY1600/1611/1616/1700` — Ch. 6 & Finale (252 strings)
  - Batch 14 (`apply_batch14.py`): `G100_SL00117/125` — Story Cutscenes (292 strings)
  - Batch 15 (`apply_batch15.py`): `SY0001.CTD:ct00000.ctd` `0..699` — Items, Weapons, Profiles (610 strings)
  - Batch 16 (`apply_batch16.py`): `G106_SL60017` — Archive Ch. 1–4 Dialogue (886 strings)
- **Final Coverage:** **4,480 / 4,480 translatable English strings (100.0%)** across all 41 unique English CTD archives (230 disc copies).
- **Final ISO & Verification:** `build/MUSASHI_FULL_ARABIC.iso` (`1,829,896,192` bytes, `SHA-1: 8db9ac2ece0ca5bb425886f0e75ce59e4ee36fc5`, `3,244 payload sectors + 227 CRcf header updates`), `validate_iso.py` **5/5 PASS** across all 42 staged patches (`SY1400`, `G100_SL00117`, `G106_SL60017` cleanly relocated into verified zero-filled tail zone `0xd7b00..0xd7b35`). Live PCSX2 visual QA verified in `build/reports/FINAL_FULL_ARABIC_SCREENSHOTS/` (6/6 PASS). Final report: `build/reports/FINAL_LOCALIZATION_REPORT.md`. All 5 protected milestone ISOs & paused PCSX2 (`:101`) untouched. Physical PS2 hardware test pending.

## RELEASE CANDIDATE 1 & DISTRIBUTION PACKAGE COMPLETE (`MUSASHI_RC1.iso`, 2026-12-02)

- **Frozen Milestone:** `build/MUSASHI_FULL_ARABIC.iso` locked read-only (`0444`, `SHA-1: 8db9ac2ece0ca5bb425886f0e75ce59e4ee36fc5`) and added to `rebuild_iso.py` protected list.
- **Release Candidate 1 (`build/MUSASHI_RC1.iso`, `SHA-1: f24e83bac353d5c8bb09fb64252ece080d092003`):**
  - Phase 2 Audit: All 4,480 translated strings + 349 untranslated entries verified (`FINAL_TRANSLATION_AUDIT.md`); restored repeated `○` icon in `ct00000:1056–1058` and tightened `ct00000:0775` -> **0 layout warnings across all 4,480 strings**.
  - Phase 3 Technical & Relocation Audit: Full ISO 9660 + Master CD-Map + 232-byte ELF diff audit (`ARCHIVE_RELOCATION_VERIFICATION.md`); **live PCSX2 runtime proof** of `CRcf` tail relocation (`LBA 0xd7b50` with original sectors zeroed, `RC1_QA_SCREENSHOTS/rc1_reloc_proof_guard.png`).
  - Phase 6 Read-Only TIM2 Artwork Inventory: 43 unique `SY*` UI TIM2 textures cataloged (`TIM2_ARTWORK_COVERAGE_REPORT.md`, zero graphics modified).
  - Phase 8 Distribution Patch (`build/release_rc1/`): `MUSASHI_SLUS-20983_AR_RC1.xdelta` (`704 KB`, `SHA-1: e23f19ebe1bd4fb406709fd1962c0e9121c08b47`) round-trip verified **100% byte-identical** to `MUSASHI_RC1.iso`, packaged with `README_AR.md`, `README_EN.md`, `CHANGELOG.md`, `KNOWN_ISSUES.md`, and `DEJAVU_FONT_LICENSE.txt` (zero copyrighted ISO files included).
  - Physical PS2 Hardware Testing: **PENDING** (`PS2_HARDWARE_TEST_CHECKLIST.md`).

## RELEASE CANDIDATE 2 — COMPLETE BACKUP, NATIVE TIM2 ARTWORK & RTL COLOR-SPAN FIX (`MUSASHI_RC2.iso`, 2026-12-02)

- **Phase 0 Verified Backup:** `D:\Musashi_Backups\PRE_RC2_20261202_051300\` (locked read-only, 3,777 files, 29,973,314,822 bytes, full `BACKUP_SHA256SUMS.txt` + `BACKUP_MANIFEST.json`, 8/8 milestone SHA-1s matched, `PROJECT_BACKUP_REPORT.md` & `RESTORE_INSTRUCTIONS.md`).
- **Phase 1 Freeze:** `MUSASHI_RC1.iso` (`f24e83bac353d5c8bb09fb64252ece080d092003`) locked `0444` and protected in `rebuild_iso.py`.
- **Phases 2–4 Native TIM2 Artwork (`musashi_tim2.py`, `localize_tim2_artwork.py`):** 43/43 `SY*` UI TIM2 textures + `jyouchuu.RTM:levelup.tm2` passed lossless round-trip & visual contact-sheet audit. Localized all 6 confirmed retail English TIM2 textures (`SY0001.RTM:loading.tm2`, `menu00.tm2`; `SY5000.RTM:anim_001..003.tm2`; `jyouchuu.RTM:levelup.tm2`) within original disc sectors; verified live animated `جارٍ التحميل` in PCSX2 (`RC2_QA_SCREENSHOTS/rc2_loading_screen.png`).
- **Phase 5–8 Audits & Fixes:** Fixed inline `[0xF95X]..[0xF941]` color/icon span BiDi ordering across 132 Arabic strings (`musashi_arabic.py`), verified 0 player-facing UI strings in `SLUS_209.83` ELF `.rodata`, and individually verified LZ84 + `@CTD` round-trip for `SY1400.CTD`, `G100_SL00117`, and `G106_SL60017`.
- **RC2 Build & Distribution (`build/release_rc2/`):** `MUSASHI_RC2.iso` (`SHA-1: 07b5cd57dd9761a6f446e31c421d58e185bcc48e`, 45 staged patches, `validate_iso.py` **5/5 PASS**), `MUSASHI_SLUS-20983_AR_RC2.xdelta` (`759 KB`, `SHA-1: 8caae53e1be7e43c18833213f4d325bd5e693a81`) round-trip verified **100% byte-identical** to `MUSASHI_RC2.iso`. Physical PS2 hardware test remains **PENDING**.


---

## Milestone RC3 — Final Linguistic Polish, TIM2 Artwork Refinement & Full Release Package (2026-12-02)

- **Target ISO:** `build/MUSASHI_RC3.iso` (`chmod 0444`, protected in `rebuild_iso.py`)
  - **Size:** `1,829,896,192` bytes (zero enlargement)
  - **SHA-1:** `348c2c58825858b7250988508a815d19254f6b3b`
  - **SHA-256:** `8ccbdcb35a01482be748d7f69141c053069a855f2aae053e888a28af80dfa065`
- **Distribution Package:** `build/release_rc3/` (zero copyrighted ISO files)
  - `MUSASHI_SLUS-20983_AR_RC3.xdelta` (`758 KB`, `SHA-1: 99b058e40eee663a48a846039dba6d56b3b604c1`, `SHA-256: e213c48044e17602eea00f55948be3aee8a610f91a0e4a0cadc93732d18d88c0`) — 100% byte-for-byte round-trip verified.
- **Key RC3 Upgrades:**
  - **Phase 1 (Linguistic Polish):** 898 updates across 14 files (`apply_rc3_linguistic_polish.py`: 9 surgical gender/terminology/artwork-alignment fixes + 889 cross-archive duplicate unifications; 0 layout/token errors).
  - **Phase 2 (Typography/RTL/Reveal):** Frozen V2 `DejaVuSans-Bold` 14px & 232-byte ELF patch 100% unchanged; progressive reveal safely preserved.
  - **Phase 3 (TIM2 Polish):** Refined all 6 retail TIM2 textures (`جارٍ التحميل...`, jagged crimson `تم!`, golden `مستوى جديد!`); statically confirmed E3/TGS `SY4000..SY4903` mission textures have 0 ELF hits.
  - **Phases 4–9 (Audits & Live PCSX2 QA):** 5/5 validator gates PASS; live PCSX2 (`512×448`, `DISPLAY=:102`) verified Boot, Title, Main Menu, Options, Controls, Memory Card UI, Refined Loading Screen, Prologue Dialogue, and Save/Load; 3-way visual comparison sheets generated in `build/reports/RC3_BEFORE_AFTER_COMPARISONS/`.
  - **Phase 10 (Physical PS2 Hardware):** **PENDING** (`RC3_PS2_HARDWARE_TEST_CHECKLIST.md`).
- **Final Report:** `build/reports/RC3_FINAL_LOCALIZATION_REPORT.md`


---

## Milestone RC4 — Exhaustive Per-Window Overflow Fix & Surgical Hamza Clarity Pass (2026-12-02)

- **Target ISO:** `build/MUSASHI_RC4.iso` (`chmod 0444`, protected in `rebuild_iso.py`)
  - **Size:** `1,829,896,192` bytes (0 enlargement)
  - **SHA-1:** `e886f77b6861045683dedda058faf0f7007105ff`
  - **SHA-256:** `842bf11dd2a803007e4c2fb741907480d482c26f365f815ca3abb534c49714be`
- **Distribution Package:** `build/release_rc4/` (zero copyrighted ISO files)
  - `MUSASHI_SLUS-20983_AR_RC4.xdelta` (`756 KB`, `SHA-1: 979f8f46076fd79bdcce4fe50bfc5ed5ece07281`, `SHA-256: e432732592ab92fc1af7aba0d4e5f500ef1da769cf8e686cedf81783510d24a4`) — 100% byte-for-byte round-trip verified.
- **Root Causes Fixed Systemically:**
  - Extracted exact per-entry `@CTD` 48-byte window dimensions (`w, h, font_size`) for all 4,870 entries (`RC4_WINDOW_DIMENSIONS_INVENTORY.json`).
  - Resolved all horizontal & vertical overflows across all 4,480 strings (244 natural word-boundary reflows + 99 faithful concise rewrites → **0 remaining overflows**).
  - Surgically sharpened ONLY the 4 hamza-alef glyphs (`943 أ`, `944 ـأ`, `947 إ`, `948 ـإ`) in `SY0001.VTM` with a clean 1px transparent gap so hamzas never blur at `font_size=14` (135/139 V2 glyphs & 232-byte ELF patch 100% unchanged).
  - Live PCSX2 (`512×448`) verified sharpened hamzas (`تأكيد`, `إلغاء`, `إيقاف`, `أحادي`) and 3-line vertical-clip fix (`prologue_burst/p_17.png`).
  - Physical PS2 hardware testing remains **PENDING**; full manual Chapters 1–5 playthrough remains **NOT TESTED**.
- **Final Report:** `build/reports/RC4_FINAL_LOCALIZATION_REPORT.md`


---

## Optional Native Modern Camera Controls (2026-12-02)

- **Variant A (Original Camera):** `build/MUSASHI_AR_ORIGINAL_CAMERA.iso` (= `MUSASHI_RC4.iso`, `SHA-1: e886f77b6861045683dedda058faf0f7007105ff`)
- **Variant B (Modern Camera):** `build/MUSASHI_AR_MODERN_CAMERA.iso` (`SHA-1: ce6cf02ce6addf66dee794634dc15a4ecefd5e88`, `SHA-256: ab8b557dabd23ef23fccbe9a350a64728f225fa100cd7bd9b9936f700a9e9bdb`, locked `0444`)
- **Exact Native MIPS Patch (`apply_modern_camera_patch.py`, 2 bytes total, 0 code caves):**
  - `CPlayer::exeCamRStick` @ `VA 0x001CDCC4` (`ELF 0x000CECC4`, `ISO 0x6BB104C4`): `mov.s $f21, $f0` (`0x46000546`) → `neg.s $f21, $f0` (`0x46000547`)
  - `CPlayer::exeCamRStick` @ `VA 0x001CDCD4` (`ELF 0x000CECD4`, `ISO 0x6BB104D4`): `mov.s $f20, $f0` (`0x46000506`) → `neg.s $f20, $f0` (`0x46000507`)
- **Distribution Patches (`build/release_camera/`, 100% byte-for-byte round-trip verified):**
  - `MUSASHI_SLUS-20983_AR_ORIGINAL_CAMERA.xdelta` (`756 KB`, `SHA-1: 979f8f46076fd79bdcce4fe50bfc5ed5ece07281`)
  - `MUSASHI_SLUS-20983_AR_MODERN_CAMERA.xdelta` (`756 KB`, `SHA-1: 5ee80daa72087e22f8c5606e4dd45654c75bc7ae`)
  - `MUSASHI_AR_MODERN_CAMERA_ADDON.xdelta` (`6.3 KB`, `SHA-1: 6da2a06155edf6b401ae1567581d061814c7465c`)
- **Final Report:** `build/reports/CAMERA_FINAL_IMPLEMENTATION_REPORT.md` (Physical PS2 hardware: **PENDING**).


---

## Milestone RC5 — Global Dialogue Vertical-Clip Regression Fix & Complete Remaining Retail TIM2 Artwork (2026-12-02)

- **Target ISOs (locked `0444`, protected in `rebuild_iso.py`, `1,829,896,192` bytes each):**
  - **Original Camera (`build/MUSASHI_RC5.iso`):** `SHA-1: f8c06575ca4f8fd9ffe0095603fae28a25f617bd` | `SHA-256: 8cf4603cfac8a624613f460ad0607211eb29950581261b9a2345157064561d48`
  - **Modern Camera (`build/MUSASHI_RC5_MODERN_CAMERA.iso`):** `SHA-1: b4da73c27109dece6a47333c018bc44db905a0aa` | `SHA-256: 0cf168a535b04a28f7eae359cf87960f72c974e44d6494d75145c61ec455f034`
- **Distribution Package (`build/release_rc5/`, zero copyrighted ISO files, 3/3 round-trip verified 100% byte-identical):**
  - `MUSASHI_SLUS-20983_AR_RC5_ORIGINAL_CAMERA.xdelta` (`1.4 MB`, `SHA-1: 3270856325f834b14ac0e93ff858f42c978c2bf3`)
  - `MUSASHI_SLUS-20983_AR_RC5_MODERN_CAMERA.xdelta` (`1.4 MB`, `SHA-1: 97ed6a5ccc9b5cf18efd331f599899850bce8fb4`)
  - `MUSASHI_RC5_MODERN_CAMERA_ADDON.xdelta` (`6.3 KB`, `SHA-1: c6e1fdfbac3f0106e662cd2fa04f9d2cace9f8ad`)
- **Key RC5 Fixes:**
  - **Global Speech-Bubble Regression Fix (`fix_rc5_bubble_vertical.py`):** Identified true PS2 `CTextWnd` vertical capacity (`h <= 58 → 2 lines`, `59..74 → 3 lines`, `>= 75 → 4 lines`). Rewrote all **53** unique `h=58` strings (**80** copies across 15 files, including all 4 reported screenshots `SY2100.CTD:0013`, `0016`, `0048`, `0120`) → **0 remaining horizontal or vertical overflows across all 4,480 strings**.
  - **Remaining Retail TIM2 Artwork Localized (`localize_rc5_extra_artwork.py`, +31 textures → 37 total across 34 `.RTM` archives):**
    - `G003 EF2230.RTM (rec 1):check01.tm2` (`Checkpoint Reached` → **`نقطة حفظ`**, royal-blue neon glow, 4bpp `128×64`).
    - All **30** `G001 PL0xxx.RTM (rec 1)` skill & arcana mastery banners (`PL0103.RTM:renzoku.tm2` `Chain Attack` → **`الهجوم المتسلسل`**, plus all 6 Arcana `PL0006, PL0011..PL0015` & 23 other techniques `PL0101..PL0147`, 8bpp `128×512` rotated 90° CW, 100% matched to `SY0001.CTD`).
  - **Validation:** `validate_iso.py` **5 / 5 PASS** (76/76 staged patches, 3,830 payload sectors, 227 `CRcf` updates); paused PCSX2 debugger (`:101`) untouched.
  - **Pending:** Live interactive 3D gameplay verification of `Checkpoint Reached` / `Chain Attack` banners and physical PS2 hardware testing.
- **Final Report:** `build/reports/RC5_REGRESSION_AND_ARTWORK_REPORT.md`


---

## Milestone RC6 — True-ID `CTextWnd` Layout Audit & Complete Location, Boss, Game Over & Arena Artwork (2026-12-03)

- **Target ISOs (locked `0444`, protected in `rebuild_iso.py`, `1,829,896,192` bytes each):**
  - **Original Camera (`build/MUSASHI_RC6.iso`):** `SHA-1: fea77937f1dad84a81bfa75ae1211ac50df1ec20` | `SHA-256: 8a23359d963cd48effdfa3c72b4219f0a5156ea131f206d921b10b4b3748d1f7`
  - **Modern Camera (`build/MUSASHI_RC6_MODERN_CAMERA.iso`):** `SHA-1: f64c55df2253ffc25649ae9d181f2a4a95d1155c` | `SHA-256: d5cc6ab2916ec0a40b5731e8f9008f0f6f5d55fde6b5bca825e484bee5c010f8`
- **Distribution Package (`build/release_rc6/`, zero copyrighted ISO files, 3/3 round-trip verified 100% byte-identical):**
  - `MUSASHI_SLUS-20983_AR_RC6_ORIGINAL_CAMERA.xdelta` (`4.6 MB`, `SHA-1: 677ddf20839fc1f98156e0313d29a66b688eca0e`)
  - `MUSASHI_SLUS-20983_AR_RC6_MODERN_CAMERA.xdelta` (`4.6 MB`, `SHA-1: 1f7553c66729c5daabbf5631866db59bc4ee58fb`)
  - `MUSASHI_RC6_MODERN_CAMERA_ADDON.xdelta` (`6.3 KB`, `SHA-1: 1310f95cd43ad45d5c8e110dd317919bbf025b36`)
- **Key RC6 Fixes:**
  - **True-ID `CTextWnd` Layout Audit (`fix_rc6_true_ctd_layout.py`):** Fixed `@CTD +0x10 string_id` mapping (`1,485` shifted records) and enforced exact native vertical formula `text_offset_y (+0x2A) + (N-1)*(font_size + font_space_y) + font_size <= h` and `ar_w <= w - 4` across all 4,480 strings (fixed 5 unique vertical overflows / 8 copies + 46 unique horizontal overflows / 88 copies + Balo `SY1000.CTD:0037` → **0 remaining overflows**).
  - **Complete Remaining Gameplay Artwork (`localize_rc6_artwork.py`, +25 new TIM2 textures → 61 total across 51 `.RTM` archives):**
    - `ME1000.RTM:gameover.tm2` (`GAME OVER` → **`انتهت اللعبة`**)
    - `ME6000.RTM` (`FIGHT!` → **`قاتل!`**, `YOU WIN!` → **`انتصرت!`**, `YOU LOSE!` → **`خسرت!`**, all 6 copies)
    - `ME5010.RTM:end.tm2` (`The End` → **`النهاية`**, transparent alpha CLUT, all 2 copies)
    - `PL0019.RTM:levelup.tm2` (`Level Up!!` → **`مستوى جديد!`**, all 2 copies) + `EF2230.RTM:check01.tm2` (`نقطة حفظ`) fanned out to **all 12 disc copies**.
    - All **18** `64×384` Location, Character & Boss Intro Titles (`Nebulium Tower` → **`برج نيبوليوم`**, `The Vaporbot` → **`الروبوت البخاري`**, `Gandrake Headquarters`, `Gorpus`, `Drill Golem`, `Scarlet Kraken`, `Moltan`, `Crimson Gorger`, `Arachnolia`, `Ashura`, `President Gandrake`, `Gandrake Nebulized`, `Rothschild`, `Glogg`, `Malbec`, `Riesling`, `Shiraz`, `Clochette`) across all 69 English disc copies.
  - **Validation:** `validate_iso.py` **5 / 5 PASS** (**93 / 93** staged patches, `8,608` payload sectors, `227` `CRcf` updates); paused PCSX2 debugger (`:101`) untouched.
  - **Pending / NOT TESTED:** Live interactive 3D gameplay verification of `Nebulium Tower`, `The Vaporbot`, `GAME OVER`, Balo dialogue in-town, and physical PS2 hardware testing (OPL / DVD).
- **Final Report:** `build/reports/RC6_GAMEPLAY_LOCALIZATION_REPORT.md`


---

## Milestone RC7 — Arabic Glyph Joining Polish, Queen Name Fix, Sword Guardians Terminology & Mixed-Direction UI (2026-12-03)

- **Target ISOs (locked `0444`, protected in `rebuild_iso.py`, `1,829,896,192` bytes each):**
  - **Original Camera (`build/MUSASHI_RC7.iso`):** `SHA-1: 4663178665c5212f85c751a5123462c9c110f0a8` | `SHA-256: 0f7bf70731790019036d39c8f8d0b1c1c26dd6123bbfe84202a7738c48a0c73c`
  - **Modern Camera (`build/MUSASHI_RC7_MODERN_CAMERA.iso`):** `SHA-1: 59a548a46646ce93dc3d21e8e9ce6bd4e11b0833` | `SHA-256: ffd1abb92d4728104bc6ee2d8a68b7c5e342f0c0445a776f122691bda35d3c68`
- **Distribution Package (`build/release_rc7/`, zero copyrighted ISO files, 3/3 round-trip verified 100% byte-identical):**
  - `MUSASHI_SLUS-20983_AR_RC7_ORIGINAL_CAMERA.xdelta` (`4.6 MB`, `SHA-1: 49e09fa14ba1be9b55386e0c0ab0ef432228d9f3`)
  - `MUSASHI_SLUS-20983_AR_RC7_MODERN_CAMERA.xdelta` (`4.6 MB`, `SHA-1: 85913fda74cf904f15fc30e5c2f2976cc74e8571`)
  - `MUSASHI_RC7_MODERN_CAMERA_ADDON.xdelta` (`6.3 KB`, `SHA-1: 975636d32aca940b53f962e0930028d6797c274d`)
- **Key RC7 Fixes:**
  - **Character Name Fix (`apply_rc7_polish.py`):** Stripped all 4 French diacritic-overlay macros (`[0xF940][0xF943][0xF2F7]...`) from all **57** `Fermière` (`فيرميير`) and `Allégée` (`أليجي`) entries → **0 remaining malformed speaker labels**.
  - **Terminology & Literary Polish (`apply_rc7_polish.py`, `glossary.json`):** Unified all **81** `Guardian Maidens` / `Maiden of X` occurrences to **`حارسات السيوف`** / **`حارسة الأرض/الماء/النار/الريح/الفراغ`** and refined Queen Fermière's & Mew's dialogue (**10** literary overrides; **0** true-ID vertical or horizontal overflows across all 4,480 strings).
  - **Arabic Glyph Joining Refinement (`refine_rc7_arabic_typography.py` → `rc7_vtm_comp.bin`):** Surgically aligned vertical baselines (`y=11..12`) and joining-edge opacity across **80 / 139** joining glyphs while preserving approved `DejaVuSans-Bold` 14px weight, RC4 sharpened hamzas, and 232-byte ELF patch (**0** remaining weak/misaligned edges; verified on 25-word test suite & 139-glyph baseline atlas).
  - **Mixed-Direction Dynamic UI Fix (`musashi_arabic.py` `_bidi_segment`):** Fixed colon handling so `:` stays anchored to Arabic labels (`المستوى: 3   الوقت: 1:24`, `المال: 3490 ƒ`) while preserving `%p3h:%p2m` intact.
  - **Validation:** `validate_iso.py` **5 / 5 PASS** (**93 / 93** staged patches, `8,608` payload sectors, `227` `CRcf` updates); paused PCSX2 debugger (`:101`) untouched.


---

## Experimental Combat Patch — Attack-to-Jump Cancel V1 (2026-12-04)

- **Status:** **`IMPLEMENTED AND RUNTIME VERIFIED`** (PCSX2 isolated `:102` verified; boss combat & physical PS2/OPL hardware pending).
- **Base ISO:** `MUSASHI_RC7_MODERN_CAMERA.iso` (`SHA-1: 59a548a46646ce93dc3d21e8e9ce6bd4e11b0833`, untouched).
- **Experimental ISO:** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso` (`1,829,896,192` bytes, `SHA-1: eabec5f383bc3cc4066aadd6eb4ab32e108e4478`, `SHA-256: 74661051ce5b07b211a3e4625b6bc40ab5b6b53ca3327cf4976a565b82313b19`).
- **Patch Script:** `build/apply_jump_cancel_v1.py` (`144` differing bytes vs `RC7_MODERN_CAMERA` across `204` patched bytes).
  - **Hook (`CPlayer::exeAtk`):** `VA 0x001DFEA8` (`ISO 0x6BB226A8`, 8 bytes) → `jal 0x003AB700; nop`.
  - **Code Cave (`.sndata`):** `VA 0x003AB700..0x003AB7C4` (`ISO 0x6BCEDF00`, 196 bytes) — checks `air == 0` (`+0x70c`), `noJump == 0` (`+0x450 & 0x800`), `CPlayerPad::isTrgJump` (`0x001EE6C8`), runs `CSword::setFix()` (`0x001F7948`) on left/right swords + `0x001E07E0(s0, 0)` + clears `+0x6b4/+0x6b8/+0x734`, then calls `CPlayer::initJumpKaihi(s0)` (`0x001D9A60`) and exits via `0x001E0204`.
- **Reports:** `build/reports/JUMP_CANCEL_V1_IMPLEMENTATION_REPORT.md`, `JUMP_CANCEL_V1_PATCH_MAP.md`, `JUMP_CANCEL_V1_RUNTIME_QA.md`, `JUMP_CANCEL_V1_REGRESSION_REPORT.md`, `JUMP_CANCEL_V1_KNOWN_ISSUES.md`, `JUMP_CANCEL_V1_HARDWARE_TEST_CHECKLIST.md`.
  - **Pending / NOT TESTED:** Live interactive PCSX2 captures of Queen Fermière's cutscene, Mew's Sword Guardians dialogue, Pause Menu status panel, and physical PS2 hardware testing (OPL / DVD).
- **Reports:** `ARABIC_GLYPH_JOINING_AUDIT.md`, `GLYPH_METRICS_CORRECTIONS.md`, `CHARACTER_NAME_RENDERING_REPORT.md`, `ARABIC_TERMINOLOGY_REVIEW.md`, `MIXED_DIRECTION_UI_REPORT.md`, `LINGUISTIC_POLISH_REPORT.md`, `TYPOGRAPHY_REGRESSION_REPORT.md`


---

## Remaining Graphic Localization & Loading Screen Quality Fix (2026-12-04)

- **Status:** **`IMPLEMENTED, VERIFIED, AND RUNTIME TESTED`** (`1x` Software PCSX2 `:102` verified on Loading Screen, Menus, Modern Camera, and Jump Cancel V1; save-gated late-chapter banners verified via LZ84/TIM2 comparison sheets; physical PS2/OPL hardware pending).
- **Base ISO (Untouched):** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso` (`SHA-1: eabec5f383bc3cc4066aadd6eb4ab32e108e4478`).
- **Output ISO:** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso` (`1,829,896,192` bytes, `SHA-1: 05ea4feaa804b586869490e487c8ec106f9b96d3`, `SHA-256: 102e748da9f78409d802efe0bccb5176e9ef39881906e63fa41effa1e5f0f69d`).
- **Toolkit & Verifier:** `build/tools/localize_v1_graphics_fix.py`, `build/tools/verify_v1_graphics_fix.py`.
- **Key Fixes (`159` record writes, `3,566` sectors, `0` overlaps, `0` overflows, `165` target archive records / `205` texture checks passed):**
  - **Loading Screen Quality (`SY5000.RTM:anim_001..003` [9 frames], `SY0001.RTM:loading.tm2` `rec=2 & rec=3`):** Eliminated thin jagged `14px` text & blurry black-shadow-on-white-CLUT halo; rendered `4x` supersampled `IBMPlexSansArabic-Medium` **`جارٍ التحميل...`** with explicitly separated kasratan (`ٍ`), `grad[3->1]` on `SY5000`, and crisp `[0..8]` white alpha antialiasing on `SY0001` without altering Musashi silhouettes or palettes.
  - **Stage Intro Titles (`st1..st6`, `128x256` 4bpp rot90, all `10` disc copies):** `MP10001` (`Wellspring Woods -> غابة الينبوع`), `MP20001` (`Roquefort Mine -> منجم روكفور`, royal/icy blue CLUT preserved), `MP30001` (`Mount Terroir -> جبل تيروار`), `MP40001` (`Picodon Jungle -> أدغال بيكودون`), `MP50001` (`Mouna Temple -> معبد مونا`), `MP60001` & `MP60024` (`Rampart Isle -> جزيرة الحصن`).
  - **All 6 Great Arcana + All 24 Sword Skills (`128x512` 8bpp rot90):** Localized all `6` EN copies of `PL0006.RTM` (`Maelstrom -> الدوامة`, restoring `rec=1` JP cleanly), fanned out `PL0011..PL0015` (`Tremor Thrust -> الطعنة الزلزالية`, `Hydro Blast`, `Pyro Blast`, `Hurlwind`, `Shadow Warrior`) across all `12` disc copies each, and fixed all `11` filename mismatches + missing `rec=0` EN copies across `PL0101..PL0147` (`47` EN copies; `PL0107 rec=0` JP untouched), aligned 1:1 with `SY0001.CTD:0607..0632`.
  - **Arena, Boss Duplicate, UI & Teaser Overlays:** Fixed `MP70001.RTM` (`11` copies) & rebuilt `ME6000.RTM` (`6` copies) cleanly without rectangular halo blocks (`قاتل!`, `انتصرت!`, `خسرت!`); fixed `MP20013.RTM:kraken.tm2` (`2` copies -> `الكراكن القرمزي`), `ME2000.RTM` (`2` copies) & `SY0001.RTM rec=2` `menu00.tm2` (`تم!` / `مستوى جديد!`), and `soon.tm2` across `MP40001/40002/40004/40008/40011` + `SY4900/4901` (`13` copies -> `قريباً!!`).
- **Preserved:** `DejaVuSans-Bold 14px V2` dialogue font, all `41` `.CTD` archives, `Modern Camera`, and `Attack-to-Jump Cancel V1` (`15.5 ms` live `State 4 -> 6` verified via PINE `0x002DC380`).
- **Deliverables:** `build/reports/GRAPHIC_LOCALIZATION_AUDIT.md`, `SWORD_SKILL_GRAPHICS_INVENTORY.csv`, `LOCATION_TITLE_GRAPHICS_INVENTORY.csv`, `LOADING_SCREEN_QUALITY_REPORT.md`, `GRAPHIC_LOCALIZATION_QA.md`, `GRAPHICS_FIX_COMPARE/`, `GRAPHICS_FIX_EVIDENCE/`.


---

## Experimental Locomotion Patch — Modern Sprint V1 (2026-12-04)

- **Status:** **`IMPLEMENTED — PARTIAL RUNTIME VERIFICATION`** (PCSX2 isolated `:102` runtime-verified on Free Sprint `1.50x`, L3 edge-trigger, hold non-retoggle, mid-run toggle OFF, neutral disengagement with `0.00000` drift, diagonal + Modern Camera, wall collision, Sword Attack `Hook 3`, Jump Cancel V1 `4 -> 6`, Guard `state 3`, Pause while holding stick `Hook 4`, Arabic UI/dialogue lock, and R1 Lock-On target acquisition; synchronized Lock-On-while-Sprinting and late-game Boss battle QA await interactive playtesting using hardware checklist).
- **Base ISO (Untouched):** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso` (`SHA-1: 05ea4feaa804b586869490e487c8ec106f9b96d3`).
- **Output ISO:** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso` (`1,829,896,192` bytes, `SHA-1: f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`, `SHA-256: 6d44bedf441a2dc36f8dba90f2aa14b49664d3f14cfd0355b714d98cdfecb47f`).
- **Patcher & QA Harness:** `build/tools/apply_modern_sprint_v1.py` (`--multiplier {1.25,1.40,1.50,1.60,1.75}`, default `1.50`), `build/tools/qa_modern_sprint_v1.py`, `build/tools/qa_sprint_portal_combat.py`.
- **Architecture (`SLUS_209.83` at ISO `0x6BA41800`):**
  - **Hook 1 (`0x001DDC88` `CPlayer::exeStandUp`):** `jal 0x003AB380` (`sprint_locomotion_hook`) wrapping `0x001E0218`; enforces neutral/block/event-lock (`*(0x002DC830)`) guards, polls single-frame `L3` (`0x0200`) edge via `CPlayerPad::isButtonTrg` (`0x001EE238`), scales `*(player+0x120)` (`48.00 -> 72.00`) and `*(player+0x1e0)` (`1.00 -> 1.50` / `75` anim ticks/frame), preserves Lock-On strafe (`state 1`) when `0x70c != 0`, and keeps normal Run (`state 2`) when unlocked.
  - **Hook 2 (`0x001CE0EC` `CPlayer::setPlayerState`):** `j 0x003AB500` (`sprint_state_cleanup`) resetting `g_sprint_active = 0` and `0x1e0 = 1.0f` on any transition to `state >= 3`.
  - **Hook 3 (`0x001DFB1C` `CPlayer::initAtk`):** `j 0x003AB530` (`sprint_atk_cleanup`) resetting `g_sprint_active = 0` and `0x1e0 = 1.0f` immediately when Sword Attack sets `state = 4` directly.
  - **Hook 4 (`0x002725EC` gameplay `Start` poll):** `jal 0x003AB560` (`sprint_pause_cleanup`) clearing `g_sprint_active = 0` on Pause Menu activation even while holding Left Analog stick continuously.
  - **Cave & State (`.sndata` `0x003AB380..0x003AB600`):** Completely clear of Jump Cancel V1 (`0x003AB700..`) and Arabic V2 (`0x003AB800..`).
- **Reports & Evidence:** `build/research/modern_sprint/` (`MODERN_SPRINT_RESEARCH.md`, `L3_INPUT_TRACE.md`, `PLAYER_LOCOMOTION_ANALYSIS.md`, `MOVEMENT_SPEED_ANALYSIS.md`, `SPRINT_ANIMATION_ANALYSIS.md`, `SPRINT_IMPLEMENTATION_PLAN.md`, `MODERN_SPRINT_V1_IMPLEMENTATION_REPORT.md`, `MODERN_SPRINT_V1_PATCH_MAP.md`, `MODERN_SPRINT_V1_RUNTIME_QA.md`, `MODERN_SPRINT_V1_REGRESSION_REPORT.md`, `MODERN_SPRINT_V1_KNOWN_ISSUES.md`, `MODERN_SPRINT_V1_HARDWARE_TEST_CHECKLIST.md`, `screenshots/`).


## Modern Respawn V1 (Smart Area-Entry Checkpoint & Native Respawn)
- **Date:** 2026-12-05
- **Base ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso` (`SHA-1: f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`, untouched)
- **Output ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `66513b883e95ea2613f8db6d266a4236a343551e`
  - `SHA-256`: `6937a828b7cdc40407fb0c2a4376742f56c17e897f5b1826a6f3636f8eed6388`
- **Patcher:** `/work/tools/apply_modern_respawn_v1.py` (`180` bytes total: Hook 1 @ `0x0024EF3C` -> `0x003AB000`, Hook 2 @ `0x0024E798` -> `0x003AB080`)
- **Preserved Features:** Arabic V2 connected font & proportional metrics, all 159 localized graphic records & loading screen, Modern Camera, Jump Cancel V1, Modern Sprint V1, zero audio changes, untouched Memory Card save format.
- **Verification Status:**
  - Static MIPS / Capstone Disassembly & Patch Preservation: **PASSED**
  - PCSX2 Isolated Runtime QA (`DISPLAY=:102`, 5 consecutive death/respawn cycles, Sprint-reset-on-death, `prev_scene` preservation, post-respawn Sprint + Jump Cancel regression): **PASSED**
  - Physical PS2 Hardware Testing: **NOT YET TESTED** (checklist in `build/research/modern_respawn/MODERN_RESPAWN_V1_HARDWARE_TEST_CHECKLIST.md`)

## Arabic UI Layout & Dynamic HUD Fix V1
- **Date:** 2026-12-05
- **Base ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso` (`SHA-1: 873b9d382eae1664a4d40f7ee1fae273bd69a442`, untouched)
- **Output ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V1.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `ed6d8ee42de0350b7bf62f031d2f9622682fb510`
  - `SHA-256`: `2615f85c541c08b9a47fd2477201e13047b1544c3c47ea6a0ee68b9d5726f3ac`
- **Patcher:** `build/tools/apply_arabic_ui_layout_hud_fix_v1.py`
  - `SLUS_209.83` @ `0x0010A9CC` (4 bytes): `b 0x10a9d8 -> j 0x003AB964` (fixes `CFnt::getSize` non-proportional ASCII width = 0 bug that clipped Arena countdown timer `%s:%s.%s`).
  - `22` CTD entries across `62` disc archive locations (`SY0001`, `SY1000`, `SY1002`, `SY1008`, `SY1500`): Arena `الجائزة:` right-column alignment, 9 placeholder-only punctuation/icon fixes (rewards + Geldbrenner + Shiranzo), and 10 Onigiri -> `كرات الأرز` terminology unifications.
- **Verification Status:**
  - Static MIPS / Capstone & 62/62 Disc Archive Readback: **PASSED**
  - Live PCSX2 Arena Runtime QA: **PENDING** (Docker Desktop daemon offline during build)
  - Physical PS2 Hardware: **NOT YET TESTED**

## Arabic UI Layout & Dynamic HUD Fix V2 (Rendering Stability & Regression Repair)
- **Date:** 2026-12-06
- **Base ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V1.iso` (`SHA-1: ed6d8ee42de0350b7bf62f031d2f9622682fb510`, untouched)
- **Output ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `4661dc8ec902a4a6f48f8f5d53bc0e55992fefa1`
  - `SHA-256`: `5e9413bd36a612b82a73141cd57c704f0c18dd73cdae131c0d4e1a7b989bb6df`
- **Patcher:** `build/tools/apply_arabic_ui_layout_hud_fix_v2.py`
  - `SLUS_209.83` @ `0x002060D0`: `0x30 -> 0x40` (fixes Arena cleared cup title 48-byte stack overflow causing `;3+×××△?` / `بلا حد زمني` scrolling corruption).
  - `SLUS_209.83` @ `0x00206134` & `0x00206150`: swaps `0x80($sp)` <-> `0x84($sp)` (fixes Arena B&W icon-CLUT corruption on reward names like `غولم الصخر 2` / `سوار فونتينا`).
  - `SY1700.CTD` (`ct070000.ctd`, 10 disc copies): widens `meta[1..2]` scissor bounds `X=290, W=200 -> X=160, W=330` (right=490 unchanged) so `عدد المهزومين: 21..100` is never clipped.
  - `SY0001.CTD` (`ct10020[18..21, 25]`, `ct00000[1060..1063]`), `SY1008.CTD`, `SY1500.CTD`: fixes Memory Card Port 1/2 alignment, Save/Load slot layout, and restores native icon/item positional arg order in reward popups.
- **Verification Status:**
  - Live PCSX2 Arena Battle HUD (`Area 7 Scene 1`: `1:53.70 -> 1:50.80` countdown + `عدد المهزومين: 0`) & Pause Menu (`مستوى 1`): **LIVE RUNTIME VERIFIED (PCSX2)**
  - Arena Menu Scrolling (50-cycle), Reward Names, Memory Card & Save/Load: **IMPLEMENTED / STATIC VERIFIED** (pending owner's late-game Arena save)
  - Physical PS2 Hardware: **NOT YET TESTED**

## Full-Game Memory Stability, Regression Testing & Hardware Safety Audit V1
- **Date:** 2026-12-06
- **Audited ISO (Preserved Untouched):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `0979711ad4fe4ed74df462f3e2bd65a6428a39fc`
  - `SHA-256`: `71aa6cb15d37bd78e22bf1f71982c79f7fad375847a1a0a999e05676b7c24f47`
- **Root Cause & Safety Audit Findings:**
  - Area 3 Scene 7 freeze (`SLUS-20983 (A8AC1401).01.p2s`) was caused by retail multi-hour heap fragmentation (`~8.6 MiB` scattered holes, `m_pMallocPtr = 0x01FB6FF0`, `36,880 B` left, largest `bin[0]` hole `67,056 B`) failing to allocate `Area3DLL.rel` (`117,536 B`); Arabic `.CTD` delta in Area 3/7 is only `+15.1 KiB` (`+0 B` across all 159 modified `.VTM`/TIM2 graphic records).
  - Full `lui 0x01F0..0x0200` scan of `SLUS_209.83` + all **22 unique `.rel` overlays** confirmed **zero** conflicting references in `0x01FC0000–0x01FF0000`; observed deep-playthrough stack high-water mark is `0x01FFBF54` (`16,556 B` used), leaving a `64 KiB` (`3.96×`) stack guard above `0x01FF0000`.
  - `CMemMan::reconstituteHeap()` (`0x00107F80`, hooked at `0x00101EF4`) is semaphore-protected (`m_nAllocSema`), never relocates live pointers, and natively runs on the same `CRcf` loading thread (`0x001025C4`).
- **Live PCSX2 Verification (`DISPLAY=:102`, `PINESlot=28015`):**
  - `ORIG_EN` vs `UI_FIX_V2` (`Area 1/11 -> Area 3/3 -> Area 3/7`): `UI_FIX_V2` uses only `+18,976 B` (`+18.53 KiB`) more live RAM in Area 3/7 while delivering **`+178,160 B` (`+173.98 KiB`) MORE free heap** (`6.31 MiB` vs `6.14 MiB`) and identical `2.52 s` load time.
  - **20/20 consecutive Modern Respawn V1 cycles:** `<= 0 B/cycle` leak (`15,229,216 B -> 15,203,328 B`, `heap_ptr` flat at `0x015586E0`).
  - **Heaviest scenes in entire game:** `Area 2 Scene 2` (`12.03 MiB`, #1) and `Area 4 Scene 6` (`10.62 MiB`, #3) rendered live at `59 FPS` with `3.03 MiB` and `2.49 MiB` free heap; returning to `Area 3 Scene 7` cleanly reclaimed `3.52 MiB` (`6.66 MiB` free).
- **Permanent Tooling & 18 Reports:**
  - Read-only monitor: `build/tools/musashi_memory_monitor.py`
  - Regression suite: `build/qa/regression/run_regression_suite.py`
  - All 18 reports + live screenshots: `build/research/full_game_memory_stability/` (`FINAL_STABILITY_REPORT.md`, `PHYSICAL_PS2_TEST_PLAN.md`, etc.)
- **Verification Status:**
  - Static ELF/Overlay/Localization Audit & Live PCSX2 Multi-Build/Respawn/Peak-Scene QA: **PASSED**
  - Extended 30m–8h Active Soak & Physical PS2 Hardware (`HW-01..HW-08`): **NOT YET TESTED (PENDING)**

## Stability Audit Phase 2: Extended Runtime Validation
- **Date:** 2026-12-06
- **Candidate ISO (Retained Unmodified — Zero Defects Found):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso` (`SHA-1: 0979711ad4fe4ed74df462f3e2bd65a6428a39fc`)
- **New Phase 2 Harnesses:** `build/qa/regression/run_phase2_part1_compare_oom_ui.py`, `run_phase2_part2_soak_100trans_50respawn.py`, `run_phase2_part3_100trans_and_ui.py`; upgraded `build/tools/musashi_memory_monitor.py` with live read-only Stack HWM scanning (`measure_stack_hwm`).
- **Verified Phase 2 Results (`DISPLAY=:102`, `PINESlot=28015`):**
  - **3-Build Comparison (`ORIG_EN` vs `UI_FIX_V1` vs `UI_FIX_V2`, 12-scene route across `G100–G107`):** `UI_FIX_V2` retained `+129–184 KiB` MORE free heap than `ORIG_EN` in every scene; Arena (`Area 7/1`) death produced an identical `~930–985 KiB` fragmentation jump across all 3 builds (`three_build_fragmentation_comparison.csv`).
  - **50/50 Modern Respawn V1 Stress Cycles:** 25x `Area 1/11` + 15x `Area 3/7` + 10x `Area 2/14` (`10.6 MB`) — `<= 0 B/cycle` leak, `stack <= 9,840 B` (`respawn_50_cycles_memory.csv`).
  - **101/101 Scene Transitions (`G100–G107` incl. `#2` heaviest `Area 7/31` `10.89 MB` Boss Arena):** Byte-identical `heap_ptr` after 70 transitions, `min free = 4.81 MiB`, `max stack = 9,840 B` (`scene_transitions_101_verified.csv`).
  - **Live OOM Recovery (`0x00101EF4`):** Confirmed clean stall under genuine OOM, **`-3.16 MiB`** `reconstituteHeap()` retraction (`0x01496680 -> 0x01193140`), and immediate mid-load recovery to 60 FPS on headroom restoration (`phase2_oom_recovered_area3_s7.png`).
  - **Stack HWM (`0x01FF0000–0x02000000`):** Max live observed `12,908 B` (`Area 4/6`), `16,556 B` (multi-hour Area 3 save state) -> `>= 48.98 KiB` untouched stack guard.
- **Honest Pending Scope:** Single-session 1h–8h continuous soak, natural portal playthrough of remaining `169/187` scenes, late-game cleared-cup Arena/MC live save UI tests, and Physical PS2 Hardware (`HW-01..HW-08`).

## Title Screen / Main Menu Credit (`تعريب GAME-BOZZA`)
- **Date:** 2026-12-06
- **Base ISO (Untouched):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso` (`SHA-1: 0979711ad4fe4ed74df462f3e2bd65a6428a39fc`)
- **Output ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `bdc4437088ebac03a4111c023f39316387ea61cf`
  - `SHA-256`: `67bc2928bca5bdc0bc61cbea03383e32f71fc2549417c3deddce5f9fa11920f0`
- **Tool & Modification:** `build/tools/add_game_bozza_title_credit.py` — updated `SY0101.VTM / logo.tm2` (`G000/m101`, `loc=1`, `LBA 173040`, `512x448` RGBA32, compressed `381 <= 386` sectors, `+0 B` RAM impact).
- **Verification:** Live PCSX2 Main Menu verified at 60 FPS (`build/research/game_bozza_live_press_start.png`). All prior Arabic, graphics, camera, jump-cancel, sprint, respawn, UI fix, and memory stability patches preserved 100%.

## `CMemMan::reconstituteHeap()` NULL-Dereference Crash Fix (`HEAP_FIX`)
- **Date:** 2026-12-06
- **Root Cause (Forensic Proof from `C:\Users\reva4\Documents\PCSX2\logs\emulog.txt`):**
  - Infinite `TLB Miss` crash loop at `PC 0x00108060` (`addr=0xC, 0x0`), `0x001080B8` (`addr=0x4` load/store), and `0x001080D0` (`addr=0x8`) inside native `CMemMan::reconstituteHeap()` (`0x00107F80`).
  - When consecutive free blocks at the top of the heap reach a fresh zero-filled `m_pMallocPtr` high-water mark (such as in the expanded `0x01FC0000..0x01FF0000` region), `0x0010805C` blindly executed `lw $t0, 8($t0)` on `m_pMallocPtr` itself (reading `0x00000000`) instead of loading `m_pLastAlloc` (`0x002D915C`).
- **Base ISO (Untouched):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA.iso` (`SHA-1: bdc4437088ebac03a4111c023f39316387ea61cf`)
- **Output ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA_HEAP_FIX.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `2593f91968405c20026e8100c88b388730ce2520`
  - `SHA-256`: `4a88e5c89ea73092844d0fd58062a9e6632ed26e9d8fe3e7f798b10d6da651f9`
- **Patcher:** `build/tools/apply_reconstitute_heap_null_fix.py` — hooks `0x0010805C` (`j 0x003AB9A0`, 48-byte cave): when `$t0 == m_pMallocPtr (-0x6EA8($s2))`, loads `$t0 = m_pLastAlloc (-0x6EA4($s2))`, plus explicit `beqz $t0, 0x001080DC` NULL guard. Capstone-verified.
- **Heap Allocator Contract & Live Validation (2026-12-06):**
  - Full disassembly of `CMemMan::_initHeap`, `__alloc`, `__allocAligned`, and `release` proved `CMemMan` has **no** sentinel at `m_pMallocPtr` (maintains `m_pMallocPrev` at `0x002D915C` instead), confirming the 48-byte patch is the exact minimal architectural fix.
  - Added read-only `validate_heap_bytes()` and `validate_heap_integrity_live()` to `build/tools/musashi_memory_monitor.py` (offline verified `56,164` physical blocks & `64/64` free chains on `A8A2C8A1.01.p2s` with zero structural errors).
  - Live PCSX2 validation (`run_heap_fix_validation.py`, `DISPLAY=:102`, `PINESlot=28015`): 4-build comparison (`ORIG_EN` / `UI_FIX_V1` / `UI_FIX_V2` / `HEAP_FIX`) empirically proved `*(m_pMallocPtr+8) == 0` occurs naturally on fresh peaks across `V1`, `V2`, and `HEAP_FIX`; live zero-sentinel edge test passed (`valid=True, errs=0`); **`50/50` consecutive multi-scene + zero-sentinel cycles passed** with `0` heap errors, byte-identical `ptr=0x019AC7B0` across Cycles #10–#50, and `max stack = 9,840 B`.
  - Reports created: `HEAP_NULL_CRASH_ROOT_CAUSE.md`, `ALLOCATOR_INVARIANTS_AUDIT.md`, `HEAP_INTEGRITY_VALIDATOR_REPORT.md`, `HEAP_FIX_RUNTIME_REGRESSION.md`.
  - **Release Decision:** Retain `GAME_BOZZA_HEAP_FIX.iso` unmodified. Clean Memory Card manual villager-rescue progression, 60-min MTVU A/B soak, and Physical PS2 hardware testing remain **PENDING**.

## Heap Expansion Necessity & Native `0x01FC0000` Memory Layout Validation
- **Date:** 2026-12-06
- **Diagnostic Build (Recommended Play Candidate):** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso`
  - Size: `1,829,896,192` bytes | `SHA-1`: `0544b8b2b0252d4f01712b9eb11dd35aecca677e` | `SHA-256`: `a8fcf68e73f1a61b87c1c4d8701cab2630a2e985768359119587a879a9e6b2f5`
  - Diff vs `GAME_BOZZA_HEAP_FIX.iso`: ONLY 2 instructions (`0x00107048` & `0x001084AC`) restored from `0x01FF` -> `0x01FC` (restoring the full `256 KiB` retail stack guard); retains `0x00101EF4` (`jal reconstituteHeap`), 48-byte `0x0010805C -> 0x003AB9A0` NULL fix, and all localization/gameplay patches.
- **Forensic & Live Evidence (`run_original_limit_validation.py`, `DISPLAY=:102`, `PINESlot=28015`):**
  - Forensic audit of frozen `A8AC1401.01.p2s` proved `5` uncoalesced adjacent free runs (`438,416 B` max, `3.73×` `Area3DLL.rel`) already existed inside `0x01FC0000`.
  - Side-by-side comparison (`ORIGINAL_LIMIT_VS_EXPANDED_HEAP_COMPARISON.csv`): all **Top 5 heaviest scenes** (`Area 2/2` 12.03M `3.03 MiB` free, `Area 7/31` 10.89M `4.82 MiB` free, `Area 4/6` 10.62M `5.05 MiB` free, `Area 2/14` 10.57M `4.62 MiB` free, `Area 2/5` 9.97M `4.90 MiB` free) passed `valid=True, errs=0` under `0x01FC0000`.
  - Regression (`28.95` min continuous): **`50/50` Modern Respawn cycles** + **`100/100` scene transitions** passed (`min free = 4.62 MiB`, `max stack = 9,840 B`, zero freezes, zero TLB Misses).
- **Decision:** `+192 KiB` heap expansion is **not necessary**; native `0x01FC0000` + `0x00101EF4` + 48-byte `0x0010805C` fix is safer (`256 KiB` stack guard). Reports: `HEAP_EXPANSION_NECESSITY_REPORT.md`, `ORIGINAL_LIMIT_VS_EXPANDED_HEAP_COMPARISON.csv`, `AUTONOMOUS_RECOVERY_VALIDATION.md`, `VILLAGER_RESCUE_RUNTIME_VALIDATION.md`, `FINAL_MEMORY_LAYOUT_DECISION.md`. Interactive MC villager rescue, 60-min soak, and Physical PS2 hardware remain **PENDING**.


## UI Fix V3 + Musashi's Room Camera Guard (`MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso`, 2026-12-07)

- **Output ISO:** `build/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso` (`1,829,896,192` bytes, `SHA-1: 2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2`, `SHA-256: ccd5e74d7d0889b9b057edc67f119570b18f699e8de55a99fea0b0147d890a51`).
- **Base Preserved Untouched:** Built strictly from `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso` (`SHA-1: 0544b8b2b0252d4f01712b9eb11dd35aecca677e`); all 13 prior patches verified intact including original retail heap boundary `0x01FC0000` (`0x00107048`, `0x001084AC` — no `+192 KiB` expansion), `0x00101EF4` (`jal 0x00107F80`), `0x0010805C` (`j 0x003AB9A0`), Modern Camera, Jump Cancel V1, Modern Sprint V1, Modern Respawn V1, UI Fix V1/V2, and `تعريب GAME-BOZZA`.
- **P0 — Musashi's Room Blue Screen (`Area 0 Scene 103`, `MP00103`):**
  - Forensic analysis of owner's save state `SLUS-20983 (B4A466E1).02.p2s` proved a **retail PS2 engine defect** (0 TLB misses, 11.2 MiB free heap, 0 heap errors): `CPathDataCamera` (`0x014AE430`) evaluated `eye == target == (10.0, 20.0, -35.0)`, causing `CCamera::lookAt` (`0x00115880`) -> VU0 `vec_normalize` (`0x00117450`) `vrsqrt(0)` to explode `CWorldEnv` view matrix (`0x006B3AC0`) to `±2^64` (`0x5F7FFFFE`), clipping all 3D geometry while leaving the skybox & 2D HUD visible.
  - **Fix (`SLUS_209.83` `0x00115914 -> 0x003AB100`, 92 bytes):** Ordered `1e-6f <= len_sq` guard before `vec_normalize`; substitutes unit forward `(0, 0, 1)` on zero-length/NaN vectors while preserving bit-identical retail math for all valid cameras.
  - **Live PCSX2 Verification (`DISPLAY=:102`, `PINESlot=28015`):** **20/20** `A0S1 <-> A0S103` entry/exit cycles passed (`alloc = 14,112,992 -> 14,111,552 B`, zero cumulative leak, `CWorldEnv` view matrix finite on every cycle, `0` structural heap errors, Stack HWM `8,120 B`).
- **P1 — Shop UI Overlap, `W`/`X` Corruption, Ownership Label & Purchase Confirmation:**
  - Disassembly of `CShopNormal::setListWndText` (`0x0021B2F0`) proved `$s3+0xB54` (`384B`) overflowed into `$s3+0xCD4` (price column) due to `28B` of `\x81@` padding per row (`0x003C5CD8`), slicing 2-byte Shift-JIS Arabic glyphs mid-character into `W`/`X`.
  - **Fixes:** Shortened single-xref `0x003C5CD8` (`28B -> 12B` at `0x003C5CE4`), shortened shop ownership label to `لديك: %d` (`SY0001.CTD[832]`) and `لديك: %x` (`SY0900.CTD[14]`, 3 disc copies), fixed `musashi_arabic.py:L169` (`#` added to LTR format chars so `%#a` is never reversed to `a#%`), re-encoded `SY0001.CTD[836, 1103]` (`69B << 128B`), and swapped 4 halfword stat offsets in `CShopNormal::setConfirmWndText` (`0x0021B940..0x0021B94C`) for exact RTL stat alignment (`قوة/دفاع/تركيز/حظ`).
  - **Live PCSX2 Verification:** Tunnbrod's Bakery (`A0S105`) Buy menu verified cleanly on screen (`07_bakery_buy_list.png`, `08_bakery_scrolled.png`: crisp icons, Arabic names, aligned prices, `لديك: 0`, zero overlap, zero `W`/`X`, `0` heap errors).
- **P2 — Elgie Dialogue, Hosomaki Audit & `Checkpoint Reached` Graphic:**
  - Replaced all 5 Elgie rescue-count entries in `SY1012.CTD[7..11]` (2 EN disc copies) with count-independent `عدد المحتجزين في\n[الموقع]: [0xF950]%x[0xF941]`.
  - Audited Hosomaki (`SY1000.CTD[83]`) — spotless, left untouched.
  - Discovered 12 additional embedded English `check01.tm2` copies at `+0x8E0` inside `EF2230.EVT`; localized `نقطة الحفظ` (royal-purple neon glow, `4,224B` 4bpp TIM2) across **all 24 disc copies** (12 `EF2230.EVT` + 12 `EF2230.RTM`), verified **`0` remaining English `Checkpoint Reached` signatures** across the entire 1.8 GB ISO.
- **Reports (`build/research/ui_fix_v3/`):** All 10 QA/forensic reports written (`MUSASHI_ROOM_CRASH_ROOT_CAUSE.md` through `FINAL_UI_FIX_V3_REPORT.md`).
- **Physical PS2 Hardware Validation:** **PENDING**.
