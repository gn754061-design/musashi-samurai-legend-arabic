# Movement Speed, Velocity Integration & Collision Analysis (`SLUS-20983`)

## 1. Original Movement Configuration Constants (`.data`)
Parsed at boot by `CPlayer::readPlayerConfig` (`0x001cb530`):
| Address | Config Name (`.rodata`) | Raw Hex | Float Value | Effect in `0x001e0218` |
|---|---|---|---|---|
| `0x002dc3b0` | `THRESHOLD_STAND` | `0x3e4ccccd` | `0.20f` | Stick magnitude `< 0.2f` -> `State 0` (Idle), `speed = 0.0f` |
| `0x002dc3b4` | `THRESHOLD_RUN` | `0x3f000000` | `0.50f` | Stick `[0.2f .. 0.5f)` -> `State 1` (Walk), `speed = mag * 30.0f` (`6.0..15.0`) |
| `0x002dc3b8` | `MAX_WALK_SPEED` | `0x41f00000` | `30.0f` | Max unlocked Run speed (`mag = 1.0f -> 30.0f`); lock-on clamps `mag <= 0.5f -> 15.0f` |
| `0x002dc3bc` | `KAMAE_DURATION` | `0x3e99999a` | `0.30f` | Guard/stance transition |
| `0x002dc3c4` | `KAIHI_DURATION` | `0x42340000` | `45.0f` | Dodge timing |
| `0x002dc3c8` | (related to Kaihi) | `0x3e99999a` | `0.30f` | Dodge parameter |
| `0x002dc3dc` | `DAKKO_WALK_MAX_SPEED` (nearby) | `0x3f99999a` | `1.20f` | NPC carrying modifier |

*(Note: Despite the engine config string being named `MAX_WALK_SPEED`, `0x001e0218` uses `0x002dc3b8 = 30.0f` as the universal unlocked locomotion top speed multiplier, producing `15.0f` at the Walk/Run boundary and `30.0f` at full stick Run.)*

## 2. Exact Vanilla Speed Calculation (`0x001e0218..0x001e02ac`)
```c
float mag = (player->Flag1 & 0x200) ? 0.0f : player->pad.stick_mag; // +0x74
if (mag < THRESHOLD_STAND) { // < 0.2f
    player->speed = 0.0f;    // +0x120
    return 0;                // Idle
}
if (mag < THRESHOLD_RUN || player->lock_on_target != NULL) { // < 0.5f or locked-on
    if (mag >= THRESHOLD_RUN) mag = THRESHOLD_RUN; // clamp lock-on max mag to 0.5f -> 15.0f
    player->speed = mag * MAX_WALK_SPEED;          // 6.0 .. 15.0
    return 1;                                      // Walk / Lock-on Strafe
}
player->speed = mag * MAX_WALK_SPEED;              // 15.0 .. 30.0
return 2;                                          // Run
```

## 3. Velocity Integration & Collision Pipeline
- `0x001e0410` calls `0x001cf6f0(player, yaw)` -> `0x001cf5c0(player, f12 = player->speed, f13 = yaw)` -> `0x001cf440`:
  1. Computes unit XZ direction vector from `yaw` (`0x00117b70` / `0x00117d60` / `0x001172d0`).
  2. Multiplies direction vector by `player->dt_sec` (`+0x2c0` = `50/3000 = 0.016667f` per frame at 60fps).
  3. Multiplies by `f21 = *(float*)(player + 0x120)` (`player->speed`), giving per-frame displacement `0.016667 * 30.0 = 0.50` units/frame in normal Run (and `0.75` units/frame at `1.50x` = `45.0f` Sprint).
  4. Calls `0x001cf260` (gravity / vertical term), adds delta to `player->pos` (`+0xd0`), and runs **`0x001cee60`** (the PS2 wall/ground/edge collision & step solver!).
- **Key Proof:** Movement displacement is recomputed fresh every single frame directly from `player->speed` (`+0x120`) without carrying momentum across frames, so scaling `*(player + 0x120)` when Sprint is active produces **exact linear speed scaling** with **zero drift/accumulation** and routes all movement through native wall/ledge collision (`0x001cee60`) and stair/slope checks (`0x001371c0`, `0x001d3c60`).

## 4. Target Sprint Multiplier & Lock-On Scaling
- **Experimental Target:** **`SPRINT_SPEED_MULTIPLIER = 1.50f`** (configurable in `apply_modern_sprint_v1.py`: `1.25f`, `1.40f`, `1.50f`, `1.60f`, `1.75f`).
- **Normal (Unlocked) Sprint:**
  - Normal Run max speed (`stick_mag = 1.0f`): `30.0f` (`0.50` units/frame).
  - Sprint max speed (`stick_mag = 1.0f`): `30.0f * 1.50f = 45.0f` (`0.75` units/frame).
  - Proportional analog response preserved: `speed = stick_mag * 30.0f * 1.50f` (`stick_mag >= 0.2f`).
- **Lock-On (`0x70c != 0`) Sprint:**
  - Vanilla Lock-On speed is clamped to `0.5f * 30.0f = 15.0f`.
  - When Sprint is active during Lock-On, scaling `player->speed` uniformly by `SPRINT_SPEED_MULTIPLIER` (`15.0f * 1.50f = 22.5f`) preserves exact `1.50x` lock-on evasion boost without breaking 4-way strafe animations (`0x001ce8f0`) or causing Musashi to orbit uncontrollably fast around bosses/enemies, and unlocking camera instantly allows `45.0f` full Sprint!
- **All Other Entities Untouched:** Scaling applies solely to the `CPlayer` instance inside `0x001ddc88`; enemies, bosses, NPCs, particles, projectiles, and attack hitboxes are unaffected.
