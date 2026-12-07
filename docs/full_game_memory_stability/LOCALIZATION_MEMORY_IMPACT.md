# Localization Memory Impact Audit (All 16,197 CRcf Records / 187 Scenes)

**Comparison:** `MUSASHI_SLUS-20983.iso` (`ORIG_EN`) vs `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso` (`UI_FIX_V2`)

---

## 1. Executive Summary

- **Total CRcf Archive Records Audited:** `16,197` (across all 21 disc groups, `G000` through `G107`, 187 scenes).
- **Graphics / Texture RAM Delta (`.VTM`, `.RTM`, TIM2, Loading Screen, Stage Titles, 24 Sword Skills, 6 Arcana):** **`+0 bytes`**. All 159 modified graphical archive records preserve exact decompressed dimensions and byte lengths.
- **Executable / Code Cave Dynamic Heap Delta:** **`+0 bytes`**. All Arabic font V2, proportional metrics, Modern Camera, Jump Cancel V1, Modern Sprint V1, Modern Respawn V1, and UI Fix V1/V2 patches reside inside the static `SLUS_209.83` ELF image (`PT[0]`), not in the dynamic `CMemMan` heap.
- **Text Archive (`.CTD`) RAM Delta:** Only **40 unique `.CTD` filenames** grew in decompressed `logical_size` between `ORIG_EN` and `UI_FIX_V2`.
- **Total Arabic RAM Delta in `Area 3 Scene 7` (`G103/m007`):** Only **`+15,472 bytes` (`+15.11 KiB`)** (`SY0001.CTD` `+11,440 B` + `SY1000.CTD` `+4,032 B`), which is **`0.058%`** of the `25.23 MiB` heap.

---

## 2. Largest Individual `.CTD` Decompressed Size Deltas

| Rank | Archive Name | Role | Decompressed RAM Delta (`UI_FIX_V2 - ORIG_EN`) |
|---|---|---|---|
| 1 | `SL60017.CTD` | Area 6 Dialogue | `+40,240 B` (`+39.30 KiB`) |
| 2 | `SL00117.CTD` | Hub / Story Dialogue | `+12,880 B` (`+12.58 KiB`) |
| 3 | `SY1400.CTD` | System / Area 4 UI | `+12,384 B` (`+12.09 KiB`) |
| 4 | `SY0001.CTD` | **Common Resident** (Menus / System) | `+11,440 B` (`+11.17 KiB`) |
| 5 | `SY1300.CTD` | System / Shop / Menu UI | `+10,848 B` (`+10.59 KiB`) |
| 6 | `SY1000.CTD` | Common UI / Save / Rescue / Arena | `+4,032 B` (`+3.94 KiB`) |
| 7–40 | Remaining 34 `.CTD` files | Scene-specific dialogue / tutorials | `< +4,000 B` each |

---

## 3. Why Arabic Localization Was NOT the Primary Cause of the Area 3 Freeze

1. `Area 3 Scene 7` (`G103/m007`) carries only **`+15,472 B` (`+15.1 KiB`)** of additional Arabic `.CTD` data (`SY0001.CTD` + `SY1000.CTD`).
2. At the freeze point (`SLUS-20983 (A8AC1401).01.p2s`), the shortfall to load `Area3DLL.rel` (`117,536 B`) was **`80,656 B`** (`117,536 - 36,880 B`), caused by **`8.6 MiB` of long-playtime heap fragmentation** (`m_nAllocatedSize = 17.6 MiB` vs `m_pMallocPtr = 0x01FB6FF0`).
3. Even with `+15.1 KiB` removed, `36,880 + 15,472 = 52,352 B` is still **`65,184 B` short** of `117,536 B` — proving the underlying vulnerability is **retail-engine fragmentation** exacerbated only marginally (`+15.1 KiB`) by localization, and comfortably absorbed by the **`+192 KiB`** (`196,608 B`) heap expansion (`12.7×` the Area 3 localization delta).

---

## 4. Top 20 Heaviest Scenes by Total Decompressed Archive Footprint (`G100–G107`)

| Rank | Group / Scene | Total Decompressed Payload | Arabic `.CTD` Delta (Scene-Local) | Notes |
|---|---|---|---|---|
| 1 | `G102/m002` (Area 2 Scene 2) | `12.03 MiB` | `+208 B` | Heaviest scene in entire game |
| 2 | `G107/m031` (Area 7 Scene 31) | `10.89 MiB` | `+0 B` | Endgame / Boss arena |
| 3 | `G104/m006` (Area 4 Scene 6) | `10.62 MiB` | `+12,384 B` | Heaviest localized scene |
| 4 | `G102/m014` (Area 2 Scene 14) | `10.57 MiB` | `+0 B` | Heavy Area 2 geometry |
| 5 | `G102/m005` (Area 2 Scene 5) | `9.97 MiB` | `+4,032 B` | Heavy Area 2 combat |
| 18 | `G103/m007` (Area 3 Scene 7) | `8.47 MiB` | `+4,032 B` (+ `11,440 B` resident) | User's freeze scene |

*(Add `+11,440 B` resident `SY0001.CTD` to any scene-local delta for total localized RAM overhead; worst-case combined overhead across the entire game is `< 52 KiB`, well under the `+192 KiB` heap expansion.)*
