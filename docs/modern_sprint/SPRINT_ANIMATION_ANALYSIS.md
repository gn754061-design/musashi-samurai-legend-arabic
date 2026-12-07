# Sprint Animation Synchronization Analysis (`SLUS-20983`)

## 1. Original Locomotion Animation Selection
- **Free Movement (`0x001ce7a0` called by `0x001e0358`):**
  - `State 0` (Idle): `anim 0x0` (plus timed idle fidgets `0x61`, `0x62`, `0x6e`), transition speed `1.0f`.
  - `State 1` (Walk): `anim 0x1`, transition speed `1.0f`.
  - `State 2` (Run): `anim 0x2`, transition speed `1.0f`.
  - Calls `0x001d0088(player, anim_id, 0.0f)` -> only calls `0x001cfd70` when `anim_id != *(player + 0x4d4)`.
- **Lock-On Strafe Movement (`0x001ce8f0` called by `0x001e03c0`):**
  - `0x003bd0a0` (`[0x4, 0x5, 0x6, 0x7]`): Fwd/Left/Back/Right lock-on walk strafe.
  - `0x003bd0b0` (`[0x28, 0x29, 0x2a, 0x2b]`): Fwd/Left/Back/Right lock-on fast strafe (selected when `0x001e07a8` returns `1`).
  - Both `State 1` and `State 2` use this exact same path when `*(player + 0x70c) != 0`.

## 2. Exact Per-Frame Animation Playback Speed Control
Disassembly of `0x001cfd70` (`CPlayer::setAnim`), `0x001cd610` (called by `state0_game`), and `0x00114590` reveals the exact native animation rate architecture:
1. Inside `0x001cfd70` (`0x001d0024..0x001d0060`):
   - When called with `$f12 == 0.0f` (standard for Walk/Run/Attacks/Jumps), stores **`1.0f` (`0x3f800000`)** into `0x30(player + 0x1b0)` = **`*(float*)(player + 0x1e0)`**.
2. Every frame inside `CPlayer::state0_game` -> `0x001cd610` -> **`0x00114590(player + 0x1b0, dt_ticks)`**:
   - `0x001145a4: lwc1 $f1, 0x30($a0)` loads `*(float*)(player + 0x1e0)`.
   - `0x001145f4: mul.s $f0, $f0, $f1` multiplies frame `dt_ticks` (`50` at 60fps) by `*(player + 0x1e0)`.
   - `0x001145f8: cvt.w.s $f1, $f0` truncates to integer step (`(int)(50 * 1.50f) = 75` ticks/frame — **exact integer with zero jitter!**).
   - `0x0011463c: jal 0x114650` advances the skeletal animation clip by that scaled step, while `CPlayer + 0xb54` continues tracking unscaled real-time state ticks.

## 3. Why `*(player + 0x1e0)` Is Ideal for Sprint Synchronization
- **Synchronized Visual Stride:** At `1.50x` movement speed using native Run cycle (`anim 2` unlocked / lock-on strafe `0x4..0x7`/`0x28..0x2b`), setting `*(player + 0x1e0) = 1.50f` advances legs/arms at exact `1.50x` cadence (`75` ticks/frame vs `50`), eliminating foot-skating while preserving Musashi's original artistic Run silhouette.
- **No Global Speedhack Side Effects:** Only Musashi's `CMotion` (`player + 0x1b0 + 0x30`) is scaled, and ONLY while `PlayerState in {1, 2}` and `g_sprint_active == 1`. World timers, UI, cutscenes, enemies, bosses, and camera continue running at `1.0x`.
- **Clean Immediate Restoration:**
  - On leaving Sprint (via L3 toggle off, stick neutral `< 0.2f`, input block), `*(player + 0x1e0)` is explicitly restored to `1.0f`.
  - On ANY transition to `PlayerState >= 3` inside `CPlayer::setPlayerState` (`0x001ce088`), `g_sprint_active` is cleared to `0` and `*(player + 0x1e0)` is restored to `1.0f`, guaranteeing attacks, Jump Cancel V1, jumps, dodges, guard, and hurt animations ALWAYS play at `1.0x`.
- **Partial Analog Tilts:** When sprinting with partial stick tilt (`0.2f <= mag < 1.0f`), scaling animation rate proportionally `clamp(1.0f, mag * SPRINT_ANIM_MULTIPLIER, SPRINT_ANIM_MULTIPLIER)` keeps stride rate matched to actual speed.
