# Modern Sprint V1 — Implementation Plan (`SLUS-20983`)

## 1. Cave Allocation & Data Layout (`.sndata`)
Verified free zeroed block: `0x003aa000..0x003ab700` (`5,888` bytes, 100% `0x00`, zero `.text` references).
- `0x003ab500..0x003ab5e0`: Sprint MIPS routines (`sprint_locomotion_hook`, `sprint_state_cleanup`).
- `0x003ab5f0`: `u32 g_sprint_active` (runtime toggle flag: `0 = OFF`, `1 = ON`; ELF PH[0] `flags = 0x7` RWE).
- `0x003ab5f4`: `float k_sprint_speed_mult` (default `1.50f` = `0x3fc00000`; patch-time configurable).
- `0x003ab5f8`: `float k_sprint_anim_mult` (default `1.50f` = `0x3fc00000`; patch-time configurable).
- Preserves Jump Cancel V1 (`0x001dfea8`, `0x003ab700..0x003ab7c4`), Arabic V2 (`0x003ab800`, `0x003ab900`), Modern Camera (`0x001cdcc4`, `0x001cdcd4`).

## 2. Exact Two-Point Hook Architecture
### Hook 1: `0x001ddc88` (`CPlayer::exeStandUp`)
- **Original Instruction:** `0c078086` (`jal 0x001e0218`)
- **Patched Instruction:** `jal 0x003ab500` (`sprint_locomotion_hook`)
- **Behavior of `sprint_locomotion_hook($a0 = CPlayer*)`:**
  1. Call original `jal 0x001e0218` -> returns `$v0 = base_state` (`0`, `1`, or `2`) and sets baseline `*(float*)($s0 + 0x120)`.
  2. Check disengagement / block conditions:
     - `base_state == 0` OR `*(float*)($s0 + 0x120) == 0.0f` (stick neutral `< 0.2f` or input locked via `0x450 & 0x200`)
     - `*(u32*)($s0 + 0x450) & 0x400`
     - `0x002d0838($s0) != 0` (`lhu 0xbe6($s0) != 0`, dialog/event lock)
     If ANY hold: clear `g_sprint_active = 0`, restore `*(float*)($s0 + 0x1e0) = 1.0f`, return `0`.
  3. Poll L3 toggle via `jal 0x001ee238` (`CPlayerPad::isButtonTrg($s0 + 0x50, 0x0200)`):
     - Only toggles once per press (single-frame trigger bit in `pad0 + 0x06`, NEVER re-toggles while L3 is held).
     - If triggered: `g_sprint_active ^= 1`.
  4. Apply or restore:
     - If `g_sprint_active == 0`:
       - Restore `*(float*)($s0 + 0x1e0) = 1.0f` and return original `base_state`.
     - If `g_sprint_active == 1`:
       - Read `*(float*)($s0 + 0x120)` (`base_speed`) and scale by `k_sprint_speed_mult` (`1.50f`) -> write to `0x120($s0)`.
       - Compute anim scale: `scale = max(1.0f, stick_mag * k_sprint_anim_mult)` and write to `*(float*)($s0 + 0x1e0)`.
       - Check Lock-On `lw $t0, 0x70c($s0)`:
         - If locked on (`$t0 != 0`): return `1` (preserves `0x001e03c0` / `0x001ce8f0` 4-way strafe & lock-on camera).
         - If free movement (`$t0 == 0`): return `2` (forces native Run `anim 2` smoothly even at `[0.2..0.5)` stick while sprinting).

### Hook 2: `0x001ce0ec` (`CPlayer::setPlayerState`)
- **Original Instruction:** `ae130534` (`sw $s3, 0x534($s0)`)
- **Patched Instruction:** `j 0x003ab5b0` (`sprint_state_cleanup`)
- **Behavior of `sprint_state_cleanup`:**
  1. Execute displaced `sw $s3, 0x534($s0)`.
  2. Check `sltiu $t0, $s3, 3`; if `$t0 == 0` (`new_state >= 3` — i.e., Attack, Jump, Jump Cancel V1, Guard, Dodge, Damage, Dakko, Cutscene, Event):
     - Clear `g_sprint_active = 0`.
     - Restore `*(float*)($s0 + 0x1e0) = 1.0f`.
  3. Jump back to `0x001ce0f0` (`0x0807383c`).

## 3. Build & Verification Plan
1. Write configurable patch builder `/work/tools/apply_modern_sprint_v1.py`:
   - Copies `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso` -> `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso`.
   - Extracts & verifies `SLUS_209.83` at ISO offset `0x6ba41800` (asserts exact original bytes at `0x001ddc88`, `0x001ce0ec`, and all-zero `0x003ab500..0x003ab600`, plus preserves Modern Camera & Jump Cancel V1).
   - Supports `--multiplier {1.25,1.40,1.50,1.60,1.75}` (default `1.50`), updates ISO in-place, prints byte-level diff & hashes.
2. Live Runtime QA in isolated PCSX2 (`DISPLAY=:102`, PINESlot `28015`, 1x Software):
   - Compare Vanilla Normal Run vs Patched Normal Run (`1.00x`) vs Patched L3 Sprint (`1.50x`) in open space & wall/slope collision tests.
   - Verify L3 single-press toggle, hold-L3 non-retoggling, L3 off-toggle, stick-neutral disengagement, Attack / Jump / Jump-Cancel-V1 / Guard / Pause / Enemy-Hit disengagement and non-auto-reactivation.
   - Verify Lock-On + Sprint combat & Boss/Enemy encounter testing (using PCSX2 PINE gameplay & savestates in `pcsx2_config`), Modern Camera + Sprint, and Arabic UI/subtitles.
3. Generate all implementation reports, patch map, runtime QA, regression report, known issues, hardware checklist, and update `/work/ROMHACK.md`.
