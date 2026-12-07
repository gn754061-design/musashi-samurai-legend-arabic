# Heap Expansion Safety Audit (`0x01FC0000 -> 0x01FF0000`)

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**Patched Sites:** `0x00107048` (`CMemMan::_initHeap+0x10`) and `0x001084AC` (`CMemMan::freeAllSpadRam+0x34`)

---

## 1. Exact Binary Modification

| Address | Function | Original Instruction | Patched Instruction | Effect |
|---|---|---|---|---|
| `0x00107048` | `CMemMan::_initHeap+0x10` | `lui $v0, 0x01FC` (`0x3C0201FC`) | `lui $v0, 0x01FF` (`0x3C0201FF`) | Sets `CMemMan::m_pMallocEnd = 0x01FF0000` at boot |
| `0x001084AC` | `CMemMan::freeAllSpadRam+0x34` | `lui $a1, 0x01FC` (`0x3C0501FC`) | `lui $a1, 0x01FF` (`0x3C0501FF`) | Keeps `m_pMallocEnd = 0x01FF0000` on heap reset |

**Net Heap Gain:** `0x01FF0000 - 0x01FC0000` = **`+196,608 bytes` (`+192 KiB`)**.

---

## 2. Collision & Ownership Audit of `0x01FC0000–0x01FF0000`

To verify that expanding `CMemMan::m_pMallocEnd` into `0x01FC0000–0x01FEFFFF` cannot collide with any fixed buffer, DMA transfer, overlay, kernel structure, or thread stack:

1. **Main Executable (`SLUS_209.83`) Scan:** Every `lui` instruction with immediate `0x01F0..0x0200` was disassembled. **Only** `0x00107048` and `0x001084AC` reference `0x01FC0000`. Zero other routines hardcode addresses in `0x01FC0000..0x01FF0000`.
2. **Dynamic Overlays (All 22 `.rel` Files):** Every `.rel` overlay in `manifest.json` was decompressed and scanned for `lui 0x01F0..0x0200`. **Zero** hits in `0x01F0..0x01FF`. The only 2 hits (`Area4DLL.rel` `0x24E0`, `0x5930`) are `0x02000000` (`1 << 25`) entity bitmasks.
3. **EE Kernel / DMA / Scratchpad:**
   - EE Kernel resides in `0x00000000–0x000FFFFF` (low 1 MiB).
   - Scratchpad RAM (SPR) resides at `0x70000000–0x70003FFF` (16 KiB, separate address space).
   - DMA packet buffers are allocated dynamically from `CMemMan` or reside in static BSS (`0x003D0990–0x006B3A3B`). None are hardcoded above `0x01FC0000`.
4. **Live Memory Snapshot Evidence (`SLUS-20983 (A8AC1401).01.p2s`):**
   - Decompressed `eeMemory.bin` from the user's real deep-playthrough Area 3 save state (after hours of active gameplay and Arena/Area 1–3 progression).
   - Scanned the entire `256 KiB` region `0x01FC0000–0x02000000`:
     - **`0x01FC0000–0x01FFBF53` (`245,588 bytes` / `239.83 KiB`):** **100% zero-filled** (never touched by stack, DMA, or kernel).
     - **`0x01FFBF54–0x01FFFFFF` (`16,556 bytes` / `16.17 KiB`):** Active main thread stack (growing downward from `0x01FFFFF0`).

---

## 3. Stack Safety Margin Analysis

| Boundary | Address | Remaining Stack Margin | Safety Ratio vs Observed Peak (`16,556 B`) |
|---|---|---|---|
| Original Retail Heap End | `0x01FC0000` | `256 KiB` (`262,144 B`) | `15.8×` |
| **Patched `UI_FIX_V2` Heap End** | **`0x01FF0000`** | **`64 KiB` (`65,536 B`)** | **`3.96×` (`48,980 B` untouched headroom)** |
| Observed Stack High-Water Mark | `0x01FFBF54` | `16.17 KiB` (`16,556 B`) | `1.00×` |
| EE Physical RAM Top | `0x02000000` | `0 B` | — |

---

## 4. Verdict

- **Static & Snapshot Safety:** **SAFE.** `0x01FC0000–0x01FEFFFF` has zero conflicting references in `SLUS_209.83` or any of the 22 `.rel` overlays, and leaves a `64 KiB` stack guard (`~4×` observed deep-playthrough stack usage).
- **Recommendation:** Do **not** expand `m_pMallocEnd` beyond `0x01FF0000` (e.g., to `0x01FF8000` or `0x01FFC000`), as `64 KiB` is the minimum prudent stack guard for recursive boss/cutscene/save-menu call stacks on real PS2 hardware.
- **Physical PS2 Hardware Validation:** **PENDING** (must be verified on retail PS2 hardware per `PHYSICAL_PS2_TEST_PLAN.md`).
