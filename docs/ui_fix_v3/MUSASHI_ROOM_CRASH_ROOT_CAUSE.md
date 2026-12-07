# Musashi's Room Blue Screen — Root Cause Analysis (`SLUS-20983`)

## 1. Executive Summary
- **Reported Symptom:** Solid sky-blue gameplay background (`media_1796616907316_e802012c.png`), missing 3D room environment and missing Musashi model, while the 2D HP/BP HUD remains visible and active.
- **Root Cause Classification:** **Retail PS2 Engine Defect** (`CCamera::lookAt` + VU0 `vrsqrt(0)` degeneracy when `CPathDataCamera` evaluates `eye == target`). **Zero involvement** of the Arabic localization, original `0x01FC0000` heap limit, `CMemMan::reconstituteHeap()` fix, Modern Camera, Jump Cancel V1, Modern Sprint V1, or Modern Respawn V1.
- **Fix Implemented:** 23-instruction (`92`-byte) zero-length & `NaN` lookAt guard in `SLUS_209.83` (`0x00115914 -> 0x003AB100`) that preserves bit-identical retail math for all valid cameras (`len_sq >= 1e-6f`) and substitutes unit forward `(0.0, 0.0, 1.0)` when `|target - eye|^2 < 1e-6f` or `NaN`.

## 2. Forensic Evidence from Owner's Save State (`SLUS-20983 (B4A466E1).02.p2s`)
Inspection of the owner's exact PCSX2 2.8.2 save state (`12/7/2026 7:06:53 AM`, `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso`, CRC `B4A466E1`) and `emulog.txt` confirmed:

| Subsystem | Observed State in `B4A466E1.02.p2s` | Verdict |
|---|---|---|
| PCSX2 `emulog.txt` | **0 TLB Misses, 0 EE exceptions, 0 hangs** across entire session | Not a crash or hang |
| `CGame` (`0x006D1C90`) | `cur = 0x00000067` (Area 0 Scene 103, Musashi's Room), `state = 0x00020003` (Playable) | Scene running normally |
| `CSceneChanger::m_PrevAreaScene` | `0x00000001` (Area 0 Scene 1, Antheum) | Entered from Antheum |
| `CMemMan` Heap | `m_pMallocPtr = 0x01515DC0`, `m_pMallocEnd = 0x01FC0000` (`11.2 MiB` free), `0` structural heap errors | Healthy heap |
| Loaded Assets | `MP00103.RTM`, `MP00103.VTM`, `MP00103.MCD`, `MP00103.EVT` all resident in RAM | Room assets loaded |
| `CPlayer` (`0x00ED0700`) | `state = 0` (standing), `pos = (15.970, 0.050, 4.651)` | Valid player position |
| `CPathDataCamera` (`0x014AE430`) | `eye (+0x160) = (10.0, 20.0, -35.0)`, **`target (+0x170) = (10.0, 20.0, -35.0)`** | **Degenerate `eye == target`!** |
| Active `CCamera` (`0x00E786F0`) | `Up = (0, +1.844674e19, 0)` (`0x5F7FFFFD`), `Fwd = (+1.844674e19, 0, 0)` (`0x5F7FFFFE`) | **Matrix exploded to `±2^64`!** |
| `CWorldEnv` View Matrix (`0x006B3AC0`) | `m[0..3]` contains `±1.844674e19`, `+3.689e20`, `-1.844e20` | **All 3D geometry clipped to infinity!** |

## 3. Exact Mechanical Failure Chain
1. Upon entering Musashi's Room (`MP00103`) from Antheum (`MP00001`), an indoor `CPathDataCamera` (`_vt$15CPathDataCamera @ 0x0030B780`) evaluated both its camera position (`eye`) and look target (`target`) to `(10.0, 20.0, -35.0)`.
2. `CCamera::lookAt` (`0x00115880`) computed `dir = target - eye = (0, 0, 0)` at `0x00115908` (`jal 0x1174f0`) and passed `dir` directly to VU0 `vec_normalize` (`0x00117450`) with **zero length guard**.
3. On PS2 VU0/EE hardware, `vrsqrt(0.0)` clamps `Q` to `MAX_FLOAT (0x7F7FFFFF)`, producing `dir = (+1.844674e19, 0, 0)` (`0x5F7FFFFE`).
4. Because `|dir.x| >= 1e-5`, the retail vertical-pole check (`0x0011591C..0x00115990`) did not trigger, and `CWorldEnv::makeWorldViewMatrix` (`0x00124528`) inverted the corrupted matrix into `±3.68e20` view coordinates.
5. Every 3D polygon in Musashi's Room and Musashi's character model projected outside the GS guardband, leaving only the skybox (with its vertical seam visible in `B4A466E1.02.p2s`'s embedded `Screenshot.png`) and the 2D HUD.

## 4. Surgical Hardware-Safe Fix (`SLUS_209.83`)
- **Hook Site:** `0x00115914`: `jal 0x00117450` -> `jal 0x003AB100` (delay slot `0x00115918: move $a1, $s0` preserved).
- **Code Cave (`0x003AB100..0x003AB15B`, 92 bytes in verified all-zero space):**
  - Computes `len_sq = dx*dx + dy*dy + dz*dz` using only caller-saved `$f0..$f3` and `$at`.
  - Executes ordered float comparison `c.ole.s $f3, $f0` (`1e-6f <= len_sq`).
  - **Normal path (`bc1t 0x003AB154`):** tail-calls `j 0x00117450` (`vec_normalize`) — **100% bit-identical to retail** for every valid camera.
  - **Degenerate/NaN path (`len_sq < 1e-6f` or `NaN`):** writes unit forward `(0.0f, 0.0f, 1.0f)` into `($a0)` and returns (`jr $ra`), guaranteeing a finite orthonormal view matrix looking straight into the room.
- **Hardware Safety:** Zero extra heap/stack allocation, zero impact on original `0x01FC0000` heap limit, zero register clobbering.
