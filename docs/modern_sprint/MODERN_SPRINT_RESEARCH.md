# Modern Sprint V1 — Reverse Engineering & Research Overview

## 1. Target Identity & Verified Baseline
- **Title:** *Musashi: Samurai Legend* (PlayStation 2, NTSC-U, `SLUS-20983`)
- **Executable:** `SLUS_209.83` (extracted from ISO offset `0x6ba41800` -> `/work/research/modern_sprint/slus_v1_gfx.elf`, `2,983,364` bytes)
- **Base Build:** `/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso`
  - **Size:** `1,829,896,192` bytes
  - **SHA-1:** `05ea4feaa804b586869490e487c8ec106f9b96d3`
  - **SHA-256:** `102e748da9f78409d802efe0bccb5176e9ef39881906e63fa41effa1e5f0f69d`
- **ELF Program Header `PH[0]` (`PT_LOAD`):**
  - `offset = 0x1000`, `vaddr = 0x00100000`, `filesz = 0x2d0990`, `memsz = 0x5b3a3c`, `flags = 0x7` (RWE)
  - Address translation across `.text`, `.data`, `.sndata`, `.rodata`: `file_offset = VA - 0x000FF000`.
- **Sections:**
  - `.text`: `0x00100000` (size `0x1d8b68`)
  - `.data`: `0x002d8b80` (size `0x032e18`)
  - `.sndata`: `0x0030ba00` (size `0x0a0000`, ends `0x003aba00`)
  - `.rodata`: `0x003aba00` (size `0x024e18`)
  - `.bss`: `0x003d0e80` (size `0x2e2bbc`)

## 2. Existing Modifications (Must Be Strictly Preserved)
1. **Modern Camera:** `0x001cdcc4` (`neg.s $f21, $f0`) and `0x001cdcd4` (`neg.s $f20, $f0`) inside `0x001cdc88` (right-stick X/Y camera inversion).
2. **Jump Cancel V1:** `0x001dfea8` (`jal 0x003ab700`) and cave at `0x003ab700..0x003ab7c4` in `.sndata`.
3. **Arabic V2 Font & Rendering Patches:** `.sndata` `0x003ab800..0x003ab88a` and `0x003ab900..0x003ab96b`, plus localized CTDs and 159 graphics archive updates in `SLUS` / `DATA.CVM`.

## 3. Research Summary
1. **L3 Button Availability:** DualShock 2 button bit `0x0200` (L3) is unpacked cleanly by the hardware pad pipeline (`0x00105e50` / `0x00106200` / `0x00105838`) and wrapped by `CPlayerPad::isButtonTrg(player + 0x50, 0x0200)` (`0x001ee238`). Scanning every call to `hw_isTrg` (`0x00105838`), `hw_isDown` (`0x00105868`), `hw_0x105898`, `hw_0x1058c8`, `CPlayerPad::isButtonTrg` (`0x001ee238`), and `CPlayerPad::isButtonDown` (`0x001ee2d8`) across the entire `.text` segment confirms **`0` occurrences of bitmask `0x0200`**. L3 is completely unused by gameplay, menus, camera, and Type A / Type B control schemes.
2. **Grounded Locomotion Pipeline:** States `0` (Idle), `1` (Walk), and `2` (Run) are handled by `CPlayer::exeStandUp` (`0x001dda40`). After checking priority action interrupts (quick-fall, interact, Guard state 3, Dodge, Abilities, Attack, Jump), it calls `0x001e0218` to classify stick magnitude against `THRESHOLD_STAND` (`0.2f` at `0x002dc3b0`) and `THRESHOLD_RUN` (`0.5f` at `0x002dc3b4`) and compute target speed `*(float*)(player + 0x120) = f1 * MAX_WALK_SPEED` (`30.0f` at `0x002dc3b8`). Lock-on (`*(player + 0x70c) != 0`) clamps `f1` to `0.5f` (`15.0f` max, State `1`). Then `0x001e0410` drives turning (`0x001e0358` free / `0x001e03c0` lock-on), locomotion animation selection (`0x001ce7a0` / `0x001ce8f0`), and per-frame collision-resolved movement (`0x001cf6f0` -> `0x001cf5c0` -> `0x001cf440` -> `0x001cee60`).
3. **Skeletal Animation Speed Multiplier:** `0x001cd610` calls `0x00114590(player + 0x1b0, dt)` every frame, which multiplies delta ticks (`50`/frame) by **`*(float*)(player + 0x1e0)`** (`0x30($s3)` on `player + 0x1b0`), defaulted to `1.0f` by `CPlayer::setAnim` (`0x001cfd70`). Setting `*(player + 0x1e0)` during active Sprint synchronizes leg stride rate (`50 * 1.50 = 75` exact ticks/frame) without affecting non-locomotion actions or NPCs/enemies.
4. **Collision & Non-Accumulation Safety:** `0x001cf440` recomputes each frame's displacement vector directly from `dt * *(player + 0x120)` and runs it through `0x001cee60` (wall/slope collision solver). There is no cross-frame velocity accumulation.
5. **Code Cave Selection:** `.sndata` region `0x003aa000..0x003ab700` (`5,888` bytes) is confirmed 100% zeroed with `0` xrefs in `.text`, well clear of Jump Cancel (`0x003ab700`) and Arabic V2 (`0x003ab800`/`0x003ab900`). We allocate our Sprint code cave and runtime toggle state at `0x003ab500..0x003ab600`.

## 4. Detailed Research Documents
- [L3_INPUT_TRACE.md](file:///C:/Users/reva4/Desktop/game/build/research/modern_sprint/L3_INPUT_TRACE.md)
- [PLAYER_LOCOMOTION_ANALYSIS.md](file:///C:/Users/reva4/Desktop/game/build/research/modern_sprint/PLAYER_LOCOMOTION_ANALYSIS.md)
- [MOVEMENT_SPEED_ANALYSIS.md](file:///C:/Users/reva4/Desktop/game/build/research/modern_sprint/MOVEMENT_SPEED_ANALYSIS.md)
- [SPRINT_ANIMATION_ANALYSIS.md](file:///C:/Users/reva4/Desktop/game/build/research/modern_sprint/SPRINT_ANIMATION_ANALYSIS.md)
- [SPRINT_IMPLEMENTATION_PLAN.md](file:///C:/Users/reva4/Desktop/game/build/research/modern_sprint/SPRINT_IMPLEMENTATION_PLAN.md)
