# Player Locomotion & State Machine Analysis (`SLUS-20983`)

## 1. Relevant `CPlayer` Memory Layout
| Offset | Type | Meaning |
|---|---|---|
| `+0x050` | `CPlayerPad` | Embedded player input state (`+0x70` stick angle, `+0x74` stick magnitude `[0..1]`) |
| `+0x0d0` | `vec4` | World position `(x, y, z, w)` |
| `+0x0e0` | `float` | Facing / movement yaw angle (radians) |
| `+0x120` | `float` | Scalar horizontal movement speed target (`0.0` .. `30.0` normal) |
| `+0x1b0` | `CMotion` | Main character skeletal animation controller (`+0x1e0` on `CPlayer` = playback speed multiplier `float`, default `1.0f`) |
| `+0x2b8` | `int*` | Player animation ID remap table (`0x88` entries) |
| `+0x2bc` | `int` | Frame `dt` in engine ticks (`50` per frame at 60fps = `1.0/60s` scaled by `3000`) |
| `+0x2c0` | `float` | Frame `dt` in seconds (`*(int*)0x2bc * (1/3000)`) |
| `+0x450` | `u32` | `Flag1` (`& 0x200` blocks locomotion input; `& 0x400` lock/special block) |
| `+0x460` | `u32` | `Flag2` (`& 0x8000` active locomotion step flag) |
| `+0x4d4` | `int` | Current logical animation ID (`0/0x61/0x62/0x6e` Idle, `1` Walk, `2` Run, `4..7`/`0x28..0x2b` Lock-on) |
| `+0x4fc` | `int` | Ground/surface contact status (`2` = grounded) |
| `+0x534` | `int` | Current `PlayerState` (`0`..`0x38` dispatched via `0x003bcd20`) |
| `+0x554` | `int` | Current `SubState` |
| `+0x700` | `int` | Requested locomotion state `{0=Idle, 1=Walk, 2=Run}` returned by `0x001e0218` |
| `+0x70c` | `void*` | Lock-On target pointer (`NULL` in free movement, non-null when locked onto enemy/boss) |
| `+0x714` | `float` | Lock-on dash/run blend or threshold (`1.0f` triggers `0x003bd0b0` in `0x001ce8f0`) |
| `+0xbe6` | `u16` | Event/dialog input lock flag checked by `0x002d0838` |

## 2. State Dispatch & Locomotion Flow
Every frame in `CPlayer::state0_game` (`0x001cc4d0`):
1. `0x001cc558`: calls `0x001d0710` (updates Lock-On acquisition/release into `+0x70c`).
2. `0x001cc5a8..0x001cc5bc`: dispatches `PlayerState` (`0x534`) via jump table `0x003bcd20` (`57` states):
   - **States `0` (Idle), `1` (Walk), `2` (Run):** All jump to **`CPlayer::exeStandUp` (`0x001dda40`)**.
   - **State `3` (`0x001d7290`):** Guard / defence strafe stance (entered via `0x001d70e8` while holding Guard button `0x001ee818`; capped to `THRESHOLD_RUN * MAX_WALK_SPEED = 15.0f` in `0x001d76f0`).
   - **State `4` (`0x001dfda0`):** Ground sword attacks / combos (Jump Cancel V1 hooks at `0x001dfea8`).
   - **States `5, 6, 7` (`0x001d9c88`, `0x001d9078`, `0x001df120`):** Dodge (`Kaihi`), Jump (`0x001d9a60`), Fall/Landing, Air states.
   - **States `11..17`, `35`:** Special moves, damage/knockback/stagger, carrying NPCs (`Dakko`, `0x001d8778`), cutscenes/menus.

## 3. Detailed Trace of `CPlayer::exeStandUp` (`0x001dda40`)
1. `0x001dda50..0x001ddc80`: Checks interrupts in order: glide/quick-fall (`0x001d9d58`), interactive object (`0x001e27d8`), Guard held (`0x001d7218` -> State `3`), technique/dodge (`0x001dd8a0`), special ability (`0x001ddb30`/`0x001ddb74`), Attack (`0x001ddbc4` -> State `4`), and Jump (`0x001ddc58` -> `0x001d9a60`).
2. **`0x001ddc88: jal 0x001e0218`:** Computes desired locomotion state `{0, 1, 2}` and sets `*(float*)(player + 0x120)`.
3. **`0x001ddc94..0x001ddcf8`:** Stores returned state to `+0x700` and calls `CPlayer::setPlayerState(player, state)` (`0x001ce088`).
4. **`0x001ddd00: jal 0x001e0410`:**
   - **If `*(player + 0x70c) == 0` (Free movement):** calls `0x001e0358`:
     - Smoothly rotates `+0xe0` yaw toward stick angle (`0x001e02b0` -> `0x001f03d8` at `10.0 rad/s * dt`).
     - Calls `0x001ce7a0` to set animation (`0`/`0x61`/`0x62`/`0x6e` for Idle, `1` for Walk, `2` for Run via `0x001d0088`).
     - Calls `0x001cf6f0` to move along `+0xe0` at `*(player + 0x120)`.
   - **If `*(player + 0x70c) != 0` (Lock-On movement):** calls `0x001e03c0`:
     - Faces lock-on target (`0x001e03e4` / `0x001ce8f0`).
     - Selects 4-way directional strafe animation (`0x003bd0a0` `[4,5,6,7]` or `0x003bd0b0` `[0x28..0x2b]`).
     - Calls `0x001cf6f0` to move along stick direction `+0x70` (`$f20` from `0x001e02b0`) at `*(player + 0x120)`.
5. `0x001ddd0c..0x001ddd88`: Slope/step checks (`0x001371c0`, `0x001d3c60`), edge/ledge checks.
6. Post-state `state0_game` (`0x001ccb28`): calls `0x001cd610` -> `0x00114590(player + 0x1b0, dt)` to advance animation playback.

## 4. Eligibility & Disengagement Design Conclusions
- Sprint is cleanly isolated if hooked around `0x001e0218` (at `0x001ddc88`) + `CPlayer::setPlayerState` (`0x001ce0ec`).
- Entering ANY non-locomotion state (`PlayerState >= 3`: Attack, Jump, Jump Cancel V1, Guard, Dodge, Damage/Knockback, Dakko, Cutscene, Event) passes through `0x001ce088`, immediately clearing Sprint (`g_sprint_active = 0`) and restoring `*(player + 0x1e0) = 1.0f`.
- Releasing the left stick below `THRESHOLD_STAND` (`0.2f`) or triggering input lock (`Flag1 & 0x200` or `0x002d0838 != 0`) disengages Sprint cleanly rather than leaving a hidden toggle active.
