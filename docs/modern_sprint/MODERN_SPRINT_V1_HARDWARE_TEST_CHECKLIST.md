# Modern Sprint V1 — Physical Hardware & Boss QA Test Checklist

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso`
**SHA-1:** `f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`

## 1. Core Locomotion & Toggle Checks
- [ ] Move normally with Left Stick without pressing `L3`: confirm 100% vanilla Walk/Run speed and animation.
- [ ] While moving, press `L3` once: confirm immediate Sprint engagement (`1.50x` speed & smooth synchronized animation).
- [ ] Hold `L3` down for `1+` second while running: confirm Sprint stays ON without flickering ON/OFF.
- [ ] Press `L3` again while sprinting: confirm smooth drop back to normal Run speed (`1.00x`).
- [ ] Release Left Stick to neutral while sprinting: confirm Sprint disengages cleanly (`0` drift) and does NOT auto-resume on next stick push.

## 2. Combat, Jump Cancel V1 & Boss Battle Checks
- [ ] Sprint -> press `Square` (Attack): confirm Sprint cancels cleanly and attack plays at normal combo speed.
- [ ] Sprint -> `Square` -> `Cross` (Jump Cancel V1): confirm immediate jump cancel still fires and Sprint stays OFF on landing.
- [ ] Sprint -> hold `L1` (Guard) / press `Cross` (Jump): confirm Sprint cancels cleanly.
- [ ] Enter real Boss battle -> toggle `L3` Sprint during boss telegraph: confirm responsive escape speed, then engage `R1` Lock-On while sprinting to confirm `1.50x` Lock-On strafe mobility & camera tracking.
- [ ] Take enemy/boss hit while sprinting: confirm normal hitstun recovery with Sprint reset OFF.
- [ ] Verify boss phase transition cutscene / pre-boss dialogue clears Sprint cleanly.

## 3. UI, Arabic Localization & Console Media Checks
- [ ] Hold Left Stick forward -> press `Start` (Pause Menu) -> close Pause Menu while still holding stick: confirm Sprint reset OFF.
- [ ] Verify Arabic dialogue bubbles, Arabic menus, loading screen (`جارٍ التحميل...`), and Modern Camera right-stick controls remain defect-free.
- [ ] Boot on real PS2 (`OPL` ISO/SMB or burned DVD-R) and confirm Memory Card Save/Load works without crashes or slowdowns.
