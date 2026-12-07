# Modern Sprint V1 — Implementation Report (`SLUS-20983`)

**Build Classification:** `IMPLEMENTED — PARTIAL RUNTIME VERIFICATION`
**Base ISO:** `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso` (`1,829,896,192` bytes, `SHA-1: 05ea4feaa804b586869490e487c8ec106f9b96d3`)
**Target ISO:** `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso` (`1,829,896,192` bytes, `SHA-1: f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`, `SHA-256: 6d44bedf441a2dc36f8dba90f2aa14b49664d3f14cfd0355b714d98cdfecb47f`)
**Patch Builder:** [apply_modern_sprint_v1.py](file:///C:/Users/reva4/Desktop/game/build/tools/apply_modern_sprint_v1.py)

## 1. Executive Summary
Implemented a native, L3-toggleable **Modern Sprint V1** mechanic for *Musashi: Samurai Legend* (`SLUS-20983`) inside the unused `.sndata` region (`0x003AB380..0x003AB600`, ELF `PT_LOAD[0]` `RWE` `flags=0x7`). Default experimental speed and animation scaling multiplier is **`1.50x`** (patch-time configurable via `--multiplier {1.25, 1.40, 1.50, 1.60, 1.75}`).

Normal movement remains `100%` unchanged (`48.00` speed units, `1.00x` animation rate) whenever Sprint has not been activated. Pressing `L3` (`0x0200`) while grounded and actively moving toggles Sprint ON, scaling both world displacement velocity (`48.00 -> 72.00`) and synchronized skeletal animation playback rate (`1.00 -> 1.50`, resulting in `50 * 1.50 = 75` exact integer ticks/frame in `0x00114590`) without breaking collision, Jump Cancel V1, Modern Camera, or Arabic UI localization.

## 2. Architecture & Four-Hook Safeguards
1. **Hook 1 (`0x001DDC88` inside `CPlayer::exeStandUp`):**
   - Replaces `jal 0x001e0218` with `jal 0x003AB380` (`sprint_locomotion_hook`).
   - Invokes original `0x001e0218(CPlayer*)` to obtain baseline state (`0`=Idle, `1`=Walk, `2`=Run) and `*(float*)(player + 0x120)`.
   - Disengages (`g_sprint_active = 0`, restores `*(float*)(player + 0x1e0) = 1.0f`) whenever:
     - `base_state == 0` (analog stick neutral `< 0.2f` or `Flag1 & 0x200` input lock)
     - `*(float*)(player + 0x120) <= 0.0f`
     - `*(u32*)(player + 0x450) & 0x0400` (special/camera lock bit)
     - `0x002d0838(*(u32*)(0x002dc830)) != 0` (dialogue/event manager lock `lhu 0xbe6`)
   - Polls rising-edge `L3` via `CPlayerPad::isButtonTrg(player + 0x50, 0x0200)` (`0x001ee238`), ensuring a single toggle per button press with zero oscillation when held continuously.
   - When active: multiplies `*(float*)(player + 0x120)` by `k_sprint_speed_mult` (`1.50f` @ `0x003AB5F4`), computes `anim_rate = max(1.0f, stick_mag * k_sprint_anim_mult)` (`0x003AB5F8`) into `*(float*)(player + 0x1e0)`, and returns `$s1` (`1` strafe) when locked on (`0x70c != 0`) or `2` (Run cycle) during free movement.
2. **Hook 2 (`0x001CE0EC` inside `CPlayer::setPlayerState`):**
   - Jumps to `0x003AB500` (`sprint_state_cleanup`), executes displaced `sw $s3, 0x534($s0)`, clears `g_sprint_active = 0` and restores `0x1e0($s0) = 1.0f` for any `new_state >= 3` (Jump, Jump Cancel V1 `state 6`, Guard `state 3`, Dodge, Damage, Cutscene, Event), then returns to `0x001CE0F4`.
3. **Hook 3 (`0x001DFB1C` inside `CPlayer::initAtk`):**
   - Caught during live testing: normal sword attacks set `state = 4` directly (`sw $v1, 0x534($s0)`) without routing through `CPlayer::setPlayerState`.
   - Hook 3 jumps to `0x003AB530` (`sprint_atk_cleanup`), clears `g_sprint_active = 0` and restores `0x1e0($s0) = 1.0f` immediately upon attack initiation, then resumes at `0x001DFB24`.
4. **Hook 4 (`0x002725EC` inside gameplay Pause poll):**
   - Caught during continuous stick-hold testing across `Start`: hooks `jal 0x00105838` (`0x0800` Start trigger) via `0x003AB560` (`sprint_pause_cleanup`), clearing `g_sprint_active = 0` whenever the Pause menu is opened even if the player keeps holding the Left Analog stick throughout Pause/Unpause.

## 3. Preserved Systems Verified
- **Jump Cancel V1 (`0x001DFEA8` & `0x003AB700..0x003AB7C4`):** Verified byte-identical in ISO and runtime functional (`state 4 -> state 6` mid-swing).
- **Modern Camera (`0x001CDCC4`, `0x001CDCD4`):** Verified byte-identical in ISO and functional alongside active Sprint.
- **Arabic V2 Font, Widths, & Localized Artwork/CTD:** Verified intact (`0x003AB800..0x003AB88B`, `0x003AB900..0x003AB96C`), confirmed visually in-game in Arabic Pause UI (`05_pause_menu_arabic.png`).
