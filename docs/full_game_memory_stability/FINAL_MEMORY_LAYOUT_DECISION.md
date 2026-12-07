# Final Memory Layout Decision Report — *Musashi: Samurai Legend* (`SLUS-20983`)

**Date:** 2026-12-06

---

## 1. Direct Answers to All Five Engineering Questions

| # | Question | Evidence-Based Answer |
|---|---|---|
| **1** | **Was the original `+192 KiB` heap expansion (`0x01FC0000 -> 0x01FF0000`) necessary?** | **NO.** Forensic analysis of `A8AC1401.01.p2s` proved `438,416 B` of uncoalesced contiguous free space already existed inside `0x01FC0000` (`3.73×` `Area3DLL.rel`), and expanding into zero-filled `0x01FC0000..0x01FF0000` actually exposed the retail `0x0010805C` NULL-deref bug. |
| **2** | **Can the corrected allocator resolve the original freeze without expansion?** | **YES** for recoverable uncoalesced fragmentation like `A8AC1401.01.p2s` (`reconstituteHeap()` coalesces `438,416 B` inside `0x01FC0000`). *(Caveat: non-compacting coalescing cannot resolve strictly non-adjacent pinned fragmentation.)* |
| **3** | **Does the original `0x01FC0000` memory limit support all modified gameplay systems?** | **YES.** Verified live across **Top 5 heaviest scenes** (`3.03–5.05 MiB` free), **`50/50` Modern Respawn cycles**, and **`100/100` scene transitions** (`min free = 4.62 MiB`, `max stack = 9,840 B`). |
| **4** | **Which memory layout is safer based on verified evidence?** | **Original retail `0x01FC0000` heap limit + `0x00101EF4` (`jal reconstituteHeap`) + 48-byte `0x0010805C -> 0x003AB9A0` NULL-deref fix.** Preserves the full retail **`256 KiB` (`15.8×` peak) stack guard** and avoids untested high-RAM boundaries on real PS2 hardware. |
| **5** | **Which ISO should the project owner continue playing?** | **`MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso`** (`SHA-1: 0544b8b2b0252d4f01712b9eb11dd35aecca677e`, `SHA-256: a8fcf68e73f1a61b87c1c4d8701cab2630a2e985768359119587a879a9e6b2f5`), loaded from **legitimate Memory Card (`Mcd001.ps2`)**. Retain `GAME_BOZZA_HEAP_FIX.iso` (`0x01FF0000`) untouched as backup. |

---

## 2. Preserved Features & Honest Pending Scope

- **100% Preserved in `ORIGINAL_LIMIT_TEST.iso`:** Arabic V2 connected font & proportional metrics, all 159 localized graphic assets, `تعريب GAME-BOZZA` title screen credit, Modern Camera, Jump Cancel V1, Modern Sprint V1 + audio sync, Modern Respawn V1, UI Fix V1/V2, `0x00101EF4` recovery call, `0x0010805C -> 0x003AB9A0` 48-byte NULL-deref fix, and retail `0x01FC0000` heap boundary (`256 KiB` stack guard).
- **Pending Verification (Explicitly Not Claimed PASS):** Interactive Area 3 villager-in-bubble rescue from owner's `Mcd001.ps2`, 60-minute single-session continuous soak, and **Physical PS2 Fat/Slim console testing (`HW-01..HW-08`)**.
