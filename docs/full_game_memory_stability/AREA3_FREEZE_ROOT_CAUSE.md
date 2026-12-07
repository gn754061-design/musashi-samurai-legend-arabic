# Area 3 Loading Freeze — Root Cause Analysis

**Incident Source:** User save state `C:\Users\reva4\Documents\PCSX2\sstates\SLUS-20983 (A8AC1401).01.p2s` (infinite *"جارٍ التحميل..."* loading screen entering **Area 3 Scene 7**).
**Target Build Analyzed:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`

---

## 1. Exact Forensic State Extracted from `eeMemory.bin`

Decompressing `eeMemory.bin` (Zstandard, 32 MiB EE main RAM) from the frozen save state revealed the exact state of `CMemMan` (`0x0043B340`) and `CRcf` (`0x0043B100`):

| Metric | Observed Value at Freeze | Meaning |
|---|---|---|
| Active Allocation Request | `Area3DLL.rel` (`117,536 B` / `114.78 KiB`) | Area 3 dynamic overlay module loaded by `CRcf::_readRCFProc` |
| `CMemMan::m_pMallocTop` | `0x006B4000` | Heap start |
| `CMemMan::m_pMallocEnd` (Pre-Patch) | `0x01FC0000` | Original retail 25.05 MiB heap ceiling |
| `CMemMan::m_pMallocPtr` | `0x01FB6FF0` | Current bump-allocator top pointer |
| **Contiguous Bump Headroom** | **`36,880 B` (`36.02 KiB`)** | **`80,656 B` short** of `Area3DLL.rel` (`117,536 B`) |
| `CMemMan::m_nAllocatedSize` | `~17.6 MiB` | Live allocated bytes across all active objects |
| Total Spanned Heap (`Ptr - Top`) | `~25.01 MiB` | `m_pMallocPtr - m_pMallocTop` |
| **Fragmented Free Holes** | **`~8.6 MiB` total** | Scattered free blocks below `m_pMallocPtr` |
| **Largest Contiguous `bin[0]` Free Block** | **`67,056 B` (`65.48 KiB`)** | **`50,480 B` short** of `Area3DLL.rel` (`117,536 B`) |

---

## 2. Root Cause Classification

1. **Primary Cause — Retail Engine Bump-Pointer Exhaustion + Long-Playtime Fragmentation:**
   - Musashi's `CMemMan` uses a hybrid free-list + bump allocator (`m_pMallocPtr` growing toward `m_pMallocEnd`).
   - Over hours of continuous play across Hub, Arena, Area 1, Area 2, and Area 3, long-lived small allocations pin the upper end of the heap, leaving `~8.6 MiB` of free memory broken into non-contiguous holes (`max = 67,056 B`).
   - When `CRcf::_readRCFProc` requested `117,536 B` for `Area3DLL.rel`, neither `bin[0]` (`67,056 B`) nor the remaining bump tail (`36,880 B`) could satisfy the request, causing `CRcf::_readRCFProc` to loop indefinitely on *"جارٍ التحميل..."*.
2. **Secondary Factor — Minimal Localization Delta (`+15.1 KiB`):**
   - Arabic `.CTD` archives resident in `Area 3 Scene 7` (`SY0001.CTD` `+11,440 B` + `SY1000.CTD` `+4,032 B`) added only **`+15,472 B`**.
   - Even without localization (`36,880 + 15,472 = 52,352 B`), `Area3DLL.rel` (`117,536 B`) would **still** have failed to allocate by `65,184 B` in that fragmented state.
3. **Not a Missed `reconstituteHeap()` Call:**
   - `CMemMan::alloc()` (`0x001074B4`) already invokes `CMemMan::reconstituteHeap()` (`0x00107F80`) before returning `NULL`. The heap was genuinely out of contiguous space under `0x01FC0000`.

---

## 3. Resolution Applied in `UI_FIX_V2`

1. **Heap Ceiling Raised (`0x01FC0000 -> 0x01FF0000`, `+192 KiB`):**
   - `0x00107048` (`CMemMan::_initHeap+0x10`) and `0x001084AC` (`CMemMan::freeAllSpadRam+0x34`) patched from `0x01FC` to `0x01FF`.
   - Raises contiguous bump headroom at the exact freeze point from `36,880 B` to **`233,488 B`**, fitting `Area3DLL.rel` (`117,536 B`) with **`115,952 B` (`113.2 KiB`)** to spare.
2. **OOM Retry Coalesce Hook (`0x00101EF4`):**
   - `CRcf::_readRCFProc` OOM retry path calls `jal 0x00107F80` (`CMemMan::reconstituteHeap()`), verified thread-safe (same `CRcf` thread as native caller `0x001025C4`, semaphore-protected via `m_nAllocSema`).
