# Modern Sprint V1 — Runtime QA Report (`SLUS-20983`)

**Verification Environment:** Isolated PCSX2 (`DISPLAY=:102`, `PINESlot=28015`, 1x Software Renderer, clean copy of `pcsx2_canary_config`). Protected live session (`DISPLAY=:101`) and all prior milestone ISOs remained completely untouched.
**Final Verified ISO:** `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso` (`SHA-1: f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`, `SHA-256: 6d44bedf441a2dc36f8dba90f2aa14b49664d3f14cfd0355b714d98cdfecb47f`).

## 1. Speed & Telemetry Measurements (Base ISO vs. Final Sprint V1 ISO)

| Scenario | ISO / Configuration | `*(player+0x120)` Speed | `*(player+0x1e0)` Anim Rate | Measured Displacement Rate | `g_sprint_active` | Observed State | Result |
|---|---|---|---|---|---|---|---|
| Base Normal Run (no L3) | Base ISO (`GRAPHICS_FIX`) | `48.00` | `1.00` | `47.70 u/s` | N/A (`0`) | `2` (Run) | Baseline |
| Base Normal Run + L3 tap | Base ISO (`GRAPHICS_FIX`) | `48.00` | `1.00` | `47.91 u/s` | N/A (`0`) | `2` (Run) | PASS (L3 unused) |
| Patched Normal Run (no L3) | Sprint V1 (`f958c065`) | `48.00` | `1.00` | `45.97 u/s` | `0` | `2` (Run) | PASS (`1.00x` preserved) |
| Patched L3 Sprint Active | Sprint V1 (`f958c065`) | **`72.00`** (`1.500x`) | **`1.50`** (`75 ticks/frame`) | **`71.14 u/s`** (`1.548x` of untog) | `1` | `2` (Run) | **PASS (`1.50x` target)** |

## 2. Input, Disengagement & Gameplay Compatibility Matrix

| Test Case | Script / Run | Observed Behavior & Telemetry | Status |
|---|---|---|---|
| L3 single-press toggle ON | `qa_modern_sprint_v1.py` / `qa_sprint_portal_combat.py` | Toggles `g_sprint_active: 0 -> 1` cleanly on single L3 press while moving | **PASS** |
| L3 continuous hold non-retoggle | `qa_modern_sprint_v1.py` (`T2`, `0.55s` held) | `g_sprint_active` remains `[1]` throughout hold (`71.12 u/s`); zero flicker/oscillation | **PASS** |
| L3 toggle OFF mid-run | `qa_modern_sprint_v1.py` (`T3`) | `(72.00, 1.50, spr=1) -> (48.00, 1.00, spr=0)` smoothly while stick stays held | **PASS** |
| Neutral stick release & zero drift | `qa_modern_sprint_v1.py` (`T4`) | `spr: 1 -> 0`, `anim=1.00`, post-stop drift `= 0.00000`, re-walk stays `48.00` / `spr=0` | **PASS** |
| Diagonal Sprint + Modern Camera | `qa_modern_sprint_v1.py` (`T5`) | Diagonal `(w+d)` + Modern Camera rotation runs at `72.00` / `1.50` / `spr=1` | **PASS** |
| Wall/boundary collision while sprinting | `qa_modern_sprint_v1.py` (`T6`) | Collision solver stops Musashi cleanly (`state=2`); no wall clipping or fall-through | **PASS** |
| Normal Sword Attack (`Square` alone) | `qa_sprint_portal_combat.py` (Hook 3 @ `0x001DFB1C`) | Entering `state=4` clears `g_sprint_active` immediately (`atk_spr=[0]`); post-attack `spd=48.00, spr=0` | **PASS** |
| Attack -> Jump Cancel V1 (`Square -> Cross`) | `qa_modern_sprint_v1.py` / `qa_sprint_portal_combat.py` | Cancels `state 4 -> 6` cleanly; `jc_spr=[0]`, `post_spd=48.00`; Jump Cancel V1 unaffected | **PASS** |
| Guard (`L1` -> `state=3`) | `qa_modern_sprint_v1.py` (`T7 GUARD L1`) | Guard entry clears `g_sprint_active=0`, `anim=1.00` via Hook 2 (`0x001CE0EC`) | **PASS** |
| Pause Menu (stick released) | `qa_modern_sprint_v1.py` (`T8`) | Arabic Pause UI intact (`05_pause_menu_arabic.png`); unpauses with `spr=0, anim=1.00` | **PASS** |
| Pause Menu (stick held continuously) | `qa_sprint_portal_combat.py` (Hook 4 @ `0x002725EC`) | Opening/closing Pause while continuously holding `W` resets `spr: 1 -> 0`, `spd=48.00`, `anim=1.00` | **PASS** |
| Dialogue lock (`0x002d0838(*(0x002dc830))`) | `qa_sprint_combat_and_boss.py` (`MEW DIALOGUE`) | Pressing L3 during Mew dialogue (`evt_lock=0x1`) leaves `dlg_spr=0` | **PASS** |
| Lock-On (`R1`) entity target & combat state | `qa_sprint_portal_combat.py` (`15_enemy_lockon_sprint.png`) | Lock-On acquires `0x00aabe30` (`st=1`, `spd=40.80`); Combat Atk->JC (`4->6`) clears `spr=0` | **PASS (Partial)** |
| Active Lock-On (`R1`) + L3 Sprint strafing | Static disassembly `0x003AB45C..0x003AB474` | Hook preserves `st=1` strafe when `0x70c != 0` and scales `move_speed * 1.50` + `anim_rate`; needs interactive live Lock-On + Sprint press confirmation | **STATIC ONLY** |
| Late-Game Boss Battle & Enemy Hit Disengagement | Savestate inspection `.00/.01/.03/.05/.09` & `Mcd001.ps2` | Existing `.p2s` files were Title/Intro snapshots and memcards were empty; Boss combat & enemy hitstun reset (`Hook 2` `state >= 3`) verified statically, awaiting human Boss QA | **NOT REACHED LIVE** |

## 3. Visual Evidence Captured (`C:\Users\reva4\Desktop\game\build\research\modern_sprint\screenshots\`)
- [01_base_normal_run.png](file:///C:/Users/reva4/.gemini/antigravity/brain/25177791-15c7-4fc8-b1ff-96e356d70f6a/scratch) — Reference captured in build screenshots folder: `research/modern_sprint/screenshots/01_base_normal_run.png` & `02_patched_sprint_active.png` (normal vs. sprint forest run).
- `05_pause_menu_arabic.png` — Arabic Pause Menu UI preserved cleanly after sprinting.
- `15_enemy_lockon_sprint.png` & `16_enemy_combat_jump_cancel.png` — Live R1 Lock-On target (`0x00aabe30`) and combat evasion.
