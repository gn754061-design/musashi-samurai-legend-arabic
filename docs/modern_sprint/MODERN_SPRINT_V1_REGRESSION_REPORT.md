# Modern Sprint V1 — Regression Report (`SLUS-20983`)

**ISO Verified:** `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso`
**SHA-1:** `f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`
**SHA-256:** `6d44bedf441a2dc36f8dba90f2aa14b49664d3f14cfd0355b714d98cdfecb47f`

## 1. Binary Integrity & Protected Milestone Verification
- **Byte-Level Diff:** Strictly limited to `SLUS_209.83` (`4` four-byte hook patches at `0x001DDC88`, `0x001CE0EC`, `0x001DFB1C`, `0x002725EC` + `.sndata` code cave `0x003AB380..0x003AB600`). Zero `.RTM`, `.CTD`, `.VTM`, TIM2, or protected `.iso` files were altered.
- **Jump Cancel V1 (`0x001DFEA8`, `0x003AB700..0x003AB7C4`):** Preserved byte-for-byte; runtime verified (`Square` `state=4` -> `Cross` `state=6`) with simultaneous Sprint disengagement (`jc_spr=[0]`, post-landing speed `48.00`).
- **Modern Camera (`0x001CDCC4`, `0x001CDCD4`):** Preserved byte-for-byte; tested alongside diagonal L3 Sprint (`72.00`, `anim=1.50`) without camera snapping or lock interference.
- **Arabic Localization & Graphics Fix (`0x003AB800..`, `0x003AB900..`, 159 graphical records):** Preserved intact; Pause Menu (`05_pause_menu_arabic.png`), Title Screen, HUD gauges, and dialogue blocking (`dlg_spr=0`) verified live.

## 2. Gameplay & Movement Non-Regression Summary
- **Untoggled Normal Movement:** Normal maximum speed remains `48.00` (`45.97 u/s` vs `47.70 u/s` base, `1.00x` internal velocity), animation rate `1.00`, `g_sprint_active = 0`.
- **Analog Neutrality & Zero Drift:** Releasing Left Stick cleanly returns `state=0`, `g_sprint_active=0`, `anim_rate=1.00`, `0.00000` measured coordinate drift.
- **Collision & Physics:** Sprinting at `1.50x` (`72.00`) respects existing `0x001cee60` terrain/wall collision solver cleanly without clipping or fall-through.
- **Combat & UI Interrupts:** Normal Sword Attack (`Hook 3`), Guard/Jump/Jump Cancel/State >= 3 transitions (`Hook 2`), Dialogue lock (`0x002d0838`), and Pause (`Hook 4` even when holding stick continuously) all disengage Sprint cleanly without auto-reactivating afterwards.
