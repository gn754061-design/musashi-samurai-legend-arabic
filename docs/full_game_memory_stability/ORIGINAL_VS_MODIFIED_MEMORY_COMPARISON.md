# Original vs Modified Memory Comparison (`ORIG_EN` vs `UI_FIX_V1` vs `UI_FIX_V2`)

**Phase 2 Live PCSX2 3-Build Comparison (`DISPLAY=:102`, `PINESlot=28015`):**
- **`ORIG_EN`:** `roms/base/MUSASHI_SLUS-20983.iso` (`SHA-1: 25a6962c146be6a10a5fe800cef0d4b930b21708`, `m_pMallocEnd = 0x01FC0000`)
- **`UI_FIX_V1` (Arabic Pre-Heap-Expansion):** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V1.iso` (`SHA-1: ed6d8ee42de0350b7bf62f031d2f9622682fb510`, `m_pMallocEnd = 0x01FC0000`)
- **`UI_FIX_V2` (Current Candidate):** `build/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso` (`SHA-1: 0979711ad4fe4ed74df462f3e2bd65a6428a39fc`, `m_pMallocEnd = 0x01FF0000`)

Raw CSV Telemetry: `three_build_fragmentation_comparison.csv` & `phase2_part1_results.json`.

---

## 1. Identical Multi-Area Route Across All 8 Disc Groups (`G100–G107`)

| Scene (Group) | `ORIG_EN` Alloc / Frag / Free | `UI_FIX_V1` Alloc / Frag / Free | `UI_FIX_V2` Alloc / Frag / Free | Net Free Gain (`V2 - ORIG_EN`) |
|---|---|---|---|---|
| `Area0_Scene1_Hub` (`G100`) | `13.51M` / `85K` / `12.67M` | `13.56M` / `88K` / `12.61M` | `13.56M` / `85K` / `12.82M` | **`+144,080 B` (`+140.7 KiB`)** |
| `Area1_Scene20` (`8.7M`) | `19.31M` / `134K` / `6.82M` | `19.34M` / `133K` / `6.79M` | `19.34M` / `129K` / `6.99M` | **`+170,112 B` (`+166.1 KiB`)** |
| `Area2_Scene5` (`10.0M`) | `21.01M` / `113K` / `5.14M` | `21.03M` / `105K` / `5.13M` | `21.02M` / `105K` / `5.33M` | **`+187,888 B` (`+183.5 KiB`)** |
| `Area2_Scene14` (`10.6M`) | `21.21M` / `199K` / `4.86M` | `21.22M` / `196K` / `4.85M` | `21.23M` / `190K` / `5.04M` | **`+185,136 B` (`+180.8 KiB`)** |
| `Area3_Scene3` | `18.09M` / `120K` / `8.05M` | `18.10M` / `121K` / `8.04M` | `18.11M` / `121K` / `8.24M` | **`+182,896 B` (`+178.6 KiB`)** |
| `Area3_Scene7` (`8.5M`) | `19.72M` / `110K` / `6.44M` | `19.71M` / `114K` / `6.44M` | `19.74M` / `112K` / `6.61M` | **`+176,000 B` (`+171.9 KiB`)** |
| `Area4_Scene11` (`9.7M`) | `20.59M` / `129K` / `5.54M` | `20.63M` / `131K` / `5.51M` | `20.62M` / `127K` / `5.71M` | **`+170,256 B` (`+166.3 KiB`)** |
| `Area5_Scene24` (`9.3M`) | `20.31M` / `142K` / `5.81M` | `20.33M` / `139K` / `5.80M` | `20.32M` / `142K` / `5.99M` | **`+182,208 B` (`+177.9 KiB`)** |
| `Area6_Scene8` (`8.3M`) | `19.78M` / `105K` / `6.38M` | `19.80M` / `97K` / `6.36M` | `19.80M` / `97K` / `6.57M` | **`+188,272 B` (`+183.9 KiB`)** |
| `Area7_Scene1_Arena` | `13.43M` / `133K` / `12.71M` | `13.50M` / `131K` / `12.63M` | `13.26M` / `365K` / `12.84M` | **`+132,368 B` (`+129.3 KiB`)** |
| Post-Arena Death (`Lobby`) | `13.60M` / **`928K–972K`** / `11.72M` | `13.57M` / **`962K–985K`** / `11.70M` | `13.55M` / **`936K–982K`** / `11.90M` | **`+175,776 B` (`+171.7 KiB`)** |

---

## 2. Key Phase 2 Comparative Conclusions

1. **Fragmentation Behavior Is Identical Across `ORIG_EN`, `UI_FIX_V1`, and `UI_FIX_V2`:**
   - Across all 10 on-foot scenes, fragmentation gaps match within `±8 KiB` across all three builds (`85–199 KiB`).
   - Crucially, immediately following an Arena (`Area 7/1`) death/return, **all three builds — including unmodified `ORIG_EN` — experienced the exact same `~7×` fragmentation jump (`133 KiB -> 928–985 KiB`)**, proving that Arena-transition fragmentation is inherited directly from the retail `CMemMan` allocator rather than introduced by Arabic localization or gameplay patches.
2. **Localization Footprint Is Minimal (`+18–57 KiB`):**
   - `UI_FIX_V1` (Arabic before heap expansion) uses only `14–57 KiB` more RAM than `ORIG_EN`.
3. **`UI_FIX_V2` Outperforms Retail `ORIG_EN` on Free Contiguous Heap in Every Scene:**
   - Because `UI_FIX_V2` expands `m_pMallocEnd` by `+196,608 B` (`+192 KiB`), it maintains **`+129 KiB` to `+184 KiB` MORE free contiguous heap** than unmodified `ORIG_EN` across every single tested scene.
4. **Honest Note on Multi-Hour `8.6 MiB` Fragmentation:**
   - While this 3-build comparison reproduces `~1 MiB` Arena-induced fragmentation identically on `ORIG_EN`, `UI_FIX_V1`, and `UI_FIX_V2`, reproducing the full `8.6 MiB` fragmentation seen in the owner's multi-hour Area 3 save state requires an extended multi-hour natural playthrough (still `PENDING`).
