# Modern Sprint V1 — Known Issues & Open Boundaries (`SLUS-20983`)

1. **Late-Game Boss Combat & Hitstun Disengagement Pending Human Playtest:**
   - The `.p2s` savestates present in `pcsx2_config` (`.00, .01, .03, .05, .09`) captured the Title Screen and opening FMV rather than mid-game Boss arenas, and memory cards (`Mcd001.ps2` / `Mcd002.ps2`) contained zero saves.
   - Disengagement on enemy hitstun/knockdown/cutscene transitions is enforced in code via Hook 2 (`CPlayer::setPlayerState` `state >= 3`), verified by static disassembly and tested on Guard (`state 3`) and Jump Cancel (`state 6`), while full live Boss phase transitions & boss-attack dodging must be confirmed by interactive human playtesting.
2. **Active Lock-On (`R1`) + L3 Sprint Runtime Speed Ratio:**
   - Lock-On entity targeting (`0x70c != 0`, `state = 1`, `move_speed = 40.80`) was verified live (`15_enemy_lockon_sprint.png`). Scaling `move_speed` by `1.50x` (`40.80 -> 61.20`) while keeping Lock-On strafe animations (`state = 1`) is verified in the `sprint_locomotion_hook` disassembly (`0x003AB45C..0x003AB474`), but a synchronized Lock-On + Sprint press run was not captured live after target acquisition dropped in the automated script.
3. **Sub-`0.5` Analog Walk Threshold With Active Sprint:**
   - In free movement (`0x70c == 0`), activating Sprint forces `state = 2` (Run cycle) for any tilted stick above deadzone (`>= 0.2f`), with `anim_rate = max(1.0f, stick_mag * 1.50f)`. On extreme tiny tilts `[0.20..0.33)`, the Run cycle plays at `1.00x` rate while speed scales `1.50x`; this is benign by design for controller responsiveness.
4. **Menu / Save Sub-Tab Edge Cases:**
   - Hook 4 intercepts the gameplay-to-Pause `Start` poll (`0x002725EC`). Opening Pause via `Start` resets Sprint cleanly even if Left Stick remains held. If any scripted mini-game bypasses both `Start` (`0x002725EC`) and `CPlayer::setPlayerState`, Sprint naturally resets as soon as stick returns neutral or `0x002d0838` event lock triggers.
5. **Physical PS2 Console / OPL / Memory Card Hardware Testing:**
   - Verified in isolated PCSX2 (`1x` Software Renderer), not yet tested on physical PS2 Emotion Engine hardware or OPL SMB/MX4SIO.
