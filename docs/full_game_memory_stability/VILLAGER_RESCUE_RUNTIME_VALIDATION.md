# Area 3 Villager-in-Bubble Rescue — Runtime Validation Status

---

## 1. Root Cause & Fix Verification Summary

- **Original Crash (`emulog.txt`):** Infinite `TLB Miss` at `0x00108060 / 0x001080B8 / 0x001080D0` inside `CMemMan::reconstituteHeap()` (`0x0010805C: lw $t0, 8($t0)` dereferencing `*(m_pMallocPtr + 8) == 0x00000000` at a fresh zero-filled heap peak).
- **Verified in Both `GAME_BOZZA_HEAP_FIX` (`0x01FF0000`) and `ORIGINAL_LIMIT_TEST` (`0x01FC0000`):**
  - `Area 3 Scene 3 -> Area 3 Scene 7 -> Area 3 Scene 8` (the villager-rescue area) loaded cleanly on both builds (`ok=True, valid=True, errs=0`, `6.18–6.99 MiB` free under `0x01FC0000`).
  - Periodic zeroing of `*(m_pMallocPtr + 8)` across 50+ cycles confirmed **zero** `TLB Miss` crashes and clean `m_pMallocPrev` traversal on both builds.

---

## 2. Honest Pending Scope (Clean Memory Card Interactive Walkthrough)

- **Automated Sandbox Status:** Area 3 Scene 7 & Scene 8 loading, zero-sentinel `reconstituteHeap()` recovery, and 150 stress cycles are **PASS (PCSX2 Live Verified)**.
- **Interactive Villager-in-Bubble Rescue from Owner's `Mcd001.ps2` Progression:** **PENDING (Owner Live Play Verification)** — the automated headless runner does not navigate the 3D platforming route from the owner's `Mcd001.ps2` checkpoint to the exact Nebulite bubble; the project owner should load their legitimate `Mcd001.ps2` save on `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso` to confirm interactive rescue + dialogue + progression firsthand.
