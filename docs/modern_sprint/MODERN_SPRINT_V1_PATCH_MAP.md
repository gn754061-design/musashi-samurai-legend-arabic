# Modern Sprint V1 — Patch Map (`SLUS_209.83`)

**ISO ELF File Offset:** `0x6BA41800` (`size = 2,983,364` bytes)
**ELF Address Mapping:** `file_offset_in_elf = VA - 0x000FF000` (`iso_offset = 0x6BA41800 + (VA - 0x000FF000)`)
**ELF Program Header `PT_LOAD[0]`:** `vaddr = 0x00100000`, `flags = 0x7` (`PF_R | PF_W | PF_X`)

## 1. `.text` Hook Sites

| Hook | Routine | VA | ISO Offset | Original Word | Patched Word | Disassembly / Effect |
|---|---|---|---|---|---|---|
| Hook 1 | `CPlayer::exeStandUp` | `0x001DDC88` | `0x6BB20488` | `0x0C078086` (`jal 0x001e0218`) | `0x0C0EACE0` (`jal 0x003ab380`) | Calls `sprint_locomotion_hook`; preserves delay slot `0x001DDC8C: move $a0, $s0` |
| Hook 2 | `CPlayer::setPlayerState` | `0x001CE0EC` | `0x6BB108EC` | `0xAE130534` (`sw $s3, 0x534($s0)`) | `0x080EAD40` (`j 0x003ab500`) | Jumps to `sprint_state_cleanup`; delay slot `0x001CE0F0: and $v1, $v1, $v0` runs before target |
| Hook 3 | `CPlayer::initAtk` | `0x001DFB1C` | `0x6BB2231C` | `0xAE030534` (`sw $v1, 0x534($s0)`) | `0x080EAD4C` (`j 0x003ab530`) | Jumps to `sprint_atk_cleanup`; delay slot `0x001DFB20: lw $a0, 0x450($s0)` runs before target |
| Hook 4 | Gameplay `Start` Poll | `0x002725EC` | `0x6BBB4DEC` | `0x0C04160E` (`jal 0x00105838`) | `0x0C0EAD58` (`jal 0x003ab560`) | Calls `sprint_pause_cleanup`; clears `g_sprint_active` if `Start` (`0x0800`) triggers |

## 2. `.sndata` Code Cave & Runtime State (`0x003AB380..0x003AB600`, ISO `0x6BCEDB80..0x6BCEDE00`)

| VA Range | Size (Used / Reserved) | Symbol | Purpose |
|---|---|---|---|
| `0x003AB380..0x003AB49F` | `288 B` / `384 B` | `sprint_locomotion_hook` | Wraps `0x001e0218`, enforces movement/block guards, polls L3 edge (`0x001ee238`), scales `0x120($s0)` and `0x1e0($s0)` |
| `0x003AB500..0x003AB527` | `40 B` / `48 B` | `sprint_state_cleanup` | Executes `sw $s3, 0x534($s0)`; clears `g_sprint_active` and resets `0x1e0($s0)=1.0f` if `$s3 >= 3`; jumps to `0x001CE0F4` |
| `0x003AB530..0x003AB54B` | `28 B` / `48 B` | `sprint_atk_cleanup` | Executes `sw $v1, 0x534($s0)`; clears `g_sprint_active` and resets `0x1e0($s0)=1.0f`; jumps to `0x001DFB24` |
| `0x003AB560..0x003AB58B` | `44 B` / `144 B` | `sprint_pause_cleanup` | Calls `0x00105838(0x0800, 0)`; clears `g_sprint_active` when `$v0 != 0` and returns `$v0` unchanged |
| `0x003AB5F0` | `4 B` | `g_sprint_active` (`u32`) | Runtime Sprint toggle state (`0 = OFF`, `1 = ON`), initialized to `0` |
| `0x003AB5F4` | `4 B` | `k_sprint_speed_mult` (`f32`) | Configurable speed multiplier (`1.50f` = `0x3FC00000`) |
| `0x003AB5F8` | `4 B` | `k_sprint_anim_mult` (`f32`) | Configurable animation rate multiplier (`1.50f` = `0x3FC00000`) |

## 3. Neighboring Region Separation Map (Zero Overlaps)
- `0x003AA000..0x003AB37F` (`5,000 B`): Remaining unused zeroed `.sndata` padding.
- `0x003AB380..0x003AB5FF` (`640 B`): **Modern Sprint V1** (code + runtime data).
- `0x003AB700..0x003AB7C3` (`196 B`): **Jump Cancel V1** cave (hook at `0x001DFEA8`).
- `0x003AB800..0x003AB88A` & `0x003AB900..0x003AB96B`: **Arabic V2** proportional width/metrics tables.
