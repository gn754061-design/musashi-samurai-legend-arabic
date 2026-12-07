# EE RAM Memory Map — *Musashi: Samurai Legend* (`SLUS-20983`)

**Audit Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**SHA-1:** `0979711ad4fe4ed74df462f3e2bd65a6428a39fc`
**SHA-256:** `71aa6cb15d37bd78e22bf1f71982c79f7fad375847a1a0a999e05676b7c24f47`
**Target Hardware:** PlayStation 2 Emotion Engine (R5900 MIPS), 32 MiB physical EE main RAM (`0x00000000–0x01FFFFFF`).

---

## 1. Complete 32 MiB EE Physical RAM Layout

| Region | Start Address | End Address | Size | Owner / Purpose |
|---|---|---|---|---|
| **EE Kernel / BIOS** | `0x00000000` | `0x000FFFFF` | `1,024 KiB` (`1.00 MiB`) | PS2 EE kernel, interrupt/exception vectors, thread/semaphore control blocks |
| **Static ELF Code & Rodata (`PT[0]` file image)** | `0x00100000` | `0x003D098F` | `2,882.4 KiB` (`2.81 MiB`) | `SLUS_209.83` (`filesz = 0x2D0990`, entry `0x00100008`), including `.text`, `.rodata`, `.data`, and our Arabic/gameplay code caves in `0x003A9xxx–0x003ACxxx` |
| **Static ELF BSS (`PT[0]` zero-init)** | `0x003D0990` | `0x006B3A3B` | `2,956.2 KiB` (`2.89 MiB`) | Zero-initialized engine globals (`CGame`, `CMemMan`, `CRcf`, `CFnt`, `CSound`, etc.), `memsz = 0x5B3A3C` |
| **Static Alignment / Low-Heap Base** | `0x006B3A3C` | `0x006B3FFF` | `1,476 B` | Alignment padding before `CMemMan` heap start (`m_pMallocTop`) |
| **Main Dynamic Heap (`CMemMan`) — Original** | `0x006B4000` | `0x01FBFFFF` | `25,648 KiB` (`25.05 MiB`) | Original retail bump + free-list heap (`m_pMallocEnd = 0x01FC0000`) |
| **Heap Expansion Region (`UI_FIX_V2` Patch)** | `0x01FC0000` | `0x01FEFFFF` | `192 KiB` (`0.19 MiB`) | Reclaimed unused high-RAM slack (`m_pMallocEnd` raised to `0x01FF0000` at `0x00107048` and `0x001084AC`) |
| **Main Thread Stack Guard + Active Stack** | `0x01FF0000` | `0x01FFFFFF` | `64 KiB` (`0.06 MiB`) | Main EE thread stack growing downward from `0x01FFFFF0` (observed high-water mark: `0x01FFBF54`, `16,556 B` used) |

> **Total Managed Heap (`UI_FIX_V2`):** `0x006B4000–0x01FF0000` = **`25,840 KiB` (`25.23 MiB`)**, an increase of **`+192 KiB` (`+196,608 B`)** over the original retail `0x01FC0000` ceiling.

---

## 2. Engine Subsystem Globals & Key Addresses

| Symbol / Structure | EE Virtual Address | Size / Notes |
|---|---|---|
| `SLUS_209.83` ELF Entry | `0x00100008` | Standard PS2 EE startup (`crt0`) |
| `CRcf::_readRCFProc` OOM Retry Hook | `0x00101EF4` | Patched to `jal 0x00107F80` (`CMemMan::reconstituteHeap()`) |
| `CMemMan::_initHeap` | `0x00107038` | `0x00107048`: `lui $v0, 0x01FF` (`m_pMallocEnd = 0x01FF0000`) |
| `CMemMan::getHeapRatio` | `0x001070C0` | Uses `0x02000000` (32 MiB) denominator |
| `CMemMan::alloc` | `0x001074B4` | Primary heap allocator; calls `reconstituteHeap()` on failure |
| `CMemMan::allocAligned` | `0x00107B2C` | Aligned heap allocator; calls `reconstituteHeap()` on failure |
| `CMemMan::reconstituteHeap` | `0x00107F80` | Semaphore-protected free-list coalescer & bump-pointer shrinker |
| `CMemMan::freeAllSpadRam` | `0x00108478` | `0x001084AC`: `lui $a1, 0x01FF` (`m_pMallocEnd = 0x01FF0000`) |
| `CFnt::getSize` Arabic/Timer Hook | `0x0010A9CC` | `j 0x003AB964` (non-proportional ASCII timer + Arabic metrics) |
| `CGame` Singleton | `0x0041C900` | Global scene/area state (`area_id`, `scene_id`, respawn state) |
| `CMemMan` Singleton | `0x0043B340` | `m_pMallocTop`, `m_pMallocEnd`, `m_pMallocPtr`, `m_nAllocatedSize`, `bin[0]` free-list |
| `CRcf` Loader State | `0x0043B100` | Active disc stream / RCF loading thread state |
| Custom Patch Code Caves | `0x003A9000–0x003ACFFF` | Located inside static `PT[0]` ELF image (0 bytes taken from dynamic heap) |

---

## 3. High-RAM Address Reference Scan (`0x01F00000–0x02000000`)

A full static disassembly scan of `SLUS_209.83` (`filesz = 2,983,364 B`) and **all 22 unique `.rel` dynamic overlays** in `manifest.json` was performed for every MIPS `lui` instruction loading an immediate in `0x01F0..0x0200`:

1. **`SLUS_209.83` Main Executable:**
   - `0x00107048` (`CMemMan::_initHeap+0x10`): `lui $v0, 0x01FC` -> **Patched to `0x01FF`**
   - `0x001084AC` (`CMemMan::freeAllSpadRam+0x34`): `lui $a1, 0x01FC` -> **Patched to `0x01FF`**
   - `0x001070D4` (`CMemMan::getHeapRatio`): `lui` `0x0200` (32 MiB physical RAM denominator — unaffected)
   - `0x0011F734` (`CPackMan::_setupSysContext`): `0x01FF` bitmask — not an address
   - All other `lui 0x0200` hits in `SLUS_209.83`: bitmask `0x02000000` (`1 << 25`) — not addresses
2. **All 22 Unique `.rel` Dynamic Overlays:**
   - **Zero** `lui 0x01F0..0x01FF` instructions anywhere across all 22 overlays.
   - Only 2 `lui 0x0200` instructions (`Area4DLL.rel` at `0x24E0` and `0x5930`): disassembled and confirmed as entity-flag bitmask operations (`and $v0, $v0, 0x02000000` and `or $v0, $v0, 0x02000000` on `0x3a0($s0/$s1)`).
3. **IOP Modules (`MODULES/*.IRX`):**
   - IOP runs on its own 2 MiB address space (`0x00000000–0x001FFFFF`); `lui 0x0200` in IOP IRX files are IOP hardware/flag constants and never touch EE `0x01FC0000..0x01FF0000`.

---

## 4. Verification Status

- **Static ELF + 22 `.rel` Overlay Scan:** **PASS** (100% of executable code audited).
- **Hardware 32 MiB Compliance:** **PASS (Static)** — all addresses remain strictly below `0x02000000`; zero 64 MiB/PCSX2-only RAM assumptions exist. Physical PS2 hardware verification remains **PENDING**.
