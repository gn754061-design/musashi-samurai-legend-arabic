# Heap Expansion Necessity Report (`0x01FC0000` vs `0x01FF0000`)

**Diagnostic Candidate (`0x01FC0000`):** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso` (`SHA-1: 0544b8b2b0252d4f01712b9eb11dd35aecca677e`)
**Expanded Candidate (`0x01FF0000`, Preserved Untouched):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA_HEAP_FIX.iso` (`SHA-1: 2593f91968405c20026e8100c88b388730ce2520`)
**Side-by-Side CSV:** `ORIGINAL_LIMIT_VS_EXPANDED_HEAP_COMPARISON.csv`

---

## 1. Verdict: The `+192 KiB` Heap Expansion Is NOT Necessary

1. **Forensic Proof on the Original Frozen Save State (`SLUS-20983 (A8AC1401).01.p2s`, `m_pMallocEnd = 0x01FC0000`):**
   - Although `m_pMallocPrev` (`0x01FA56F0`, `71,920 B`) was LIVE (preventing bump-pointer retraction), auditing all `14,784` valid free blocks across `bin[0..63]` proved that **5 separate physically adjacent free runs (`438,416 B`, `239,136 B`, `139,232 B`, `122,864 B`, `118,480 B`)** were still uncoalesced inside `0x01FC0000`.
   - Any one of those 5 coalesced runs fits `Area3DLL.rel` (`117,536 B`) — up to **`3.73×`** the required size — **without expanding `m_pMallocEnd` past `0x01FC0000`**.
2. **Localization RAM Overhead Is Negligible (`< 0.2%` of Heap):**
   - All 159 modified graphical archives have `+0 B` RAM delta; Arabic `.CTD` overhead is only `+15.1 KiB` in `Area 3 Scene 7` (`<= +51 KiB` worst-case across all 187 scenes).
3. **Top 5 Heaviest Scenes Pass Easily Under `0x01FC0000`:**
   - `#1 Area 2 Scene 2` (`12.03 MiB`): **`3.03 MiB` free** (`ok=True, valid=True, errs=0`)
   - `#2 Area 7 Scene 31` (`10.89 MiB`): **`4.82 MiB` free** (`ok=True, valid=True, errs=0`)
   - `#3 Area 4 Scene 6` (`10.62 MiB`): **`5.05 MiB` free** (`ok=True, valid=True, errs=0`)
   - `#4 Area 2 Scene 14` (`10.57 MiB`): **`4.62 MiB` free** (`ok=True, valid=True, errs=0`)
   - `#5 Area 2 Scene 5` (`9.97 MiB`): **`4.90 MiB` free** (`ok=True, valid=True, errs=0`)
4. **Full `256 KiB` Retail Stack Guard Preserved:**
   - Restoring `0x01FC0000` restores the original **`256 KiB` (`15.8×` observed peak)** PS2 EE main-thread stack guard (`0x01FC0000..0x02000000`) instead of shrinking it to `64 KiB` (`3.96×`), eliminating unnecessary hardware risk on real PS2 consoles.
