# L3 Input Trace & Full Button Audit (`SLUS-20983`)

## 1. Hardware Pad Polling & Buffer Layout
- **Global Pad Pointer Array:** `0x002d9130` (`[pad0, pad1]`).
- **Low-level Pad Update:** `0x00105b98`, `0x00105f98`, `0x00105e50`, `0x00106200` read the DualShock 2 controller buffer and store into `pad0`:
  - `pad0 + 0x02` (`lhu`): current digital buttons (active-LOW raw bits; SOCD opposing D-pad bits `0x5000` Up+Down and `0xa000` Left+Right filtered at `0x00105ed8..0x00105ef8`).
  - `pad0 + 0x04` (`lhu`): previous frame digital buttons.
  - `pad0 + 0x06` (`lhu`): newly pressed edge trigger bits (`old & ~new`, active-HIGH `1` on the single frame a button transitions from released to pressed, at `0x00105f18..0x00105f30`).
  - `pad0 + 0x08` (`lhu`): newly released bits (`new & ~old`).
  - `pad0 + 0x0a` (`lhu`): repeat-fire bits.
  - `pad0 + 0x80..0x83` (`lbu`): right stick & left stick analog axes (`0x80` neutral).
- **Hardware Input Accessors:**
  - `0x00105838` (`hw_isTrg(mask, pad_idx=0)`): calls `0x00105cd0`, returns `(lhu 6(pad0)) & mask` (single-frame rising-edge trigger; **does NOT re-trigger while held**).
  - `0x00105868` (`hw_isDown(mask, pad_idx=0)`): calls `0x00105ca0`, returns `((lhu 2(pad0)) & mask) == 0 ? 1 : 0`.
  - `0x00105a58` (`getPadConfigType()`): returns control Type (`0 = Type A`, non-zero = `Type B`).

## 2. Verified 16-Bit Controller Bitmask Table
Every bit in the game's 16-bit digital pad mask is directly confirmed in `.text`:

| Bit Mask | Bit # | DualShock 2 Button | Verified Code Reference(s) |
|---|---|---|---|
| `0x0001` | 0 | L2 | `0x001ee5d8` (Dodge modifier), `0x001e2fd0` |
| `0x0002` | 1 | R2 | `0x001d9d84` (Air glide / slow-fall), `0x001e2ffc` |
| `0x0004` | 2 | L1 | `0x001ee72c`/`0x001ee838` (Type A/B Lock-On or Guard) |
| `0x0008` | 3 | R1 | `0x001ee728`/`0x001ee83c` (Type A/B Guard or Lock-On) |
| `0x0010` | 4 | Triangle | `0x001ddb78` (Ability), `0x001ee5e8` (Dodge) |
| `0x0020` | 5 | Circle | `0x001ee1fc` / `0x001ee628` (Action / Interact) |
| `0x0040` | 6 | Cross | `0x001059ac` / `0x001ee688` (Jump / Confirm) |
| `0x0080` | 7 | Square | `0x001ee68c` / `0x001e27f4` (Attack / Cancel) |
| `0x0100` | 8 | Select | `0x00257e48` (Map/HUD toggle) |
| **`0x0200`** | **9** | **L3** | **0 calls across entire binary (UNUSED)** |
| `0x0400` | 10 | R3 | `0x00258c10` (`jal 0x00258ed8` Camera Reset) |
| `0x0800` | 11 | Start | `0x00106284`, `0x00270f34` (Pause / Skip) |
| `0x1000` | 12 | D-Pad Up | `0x001ee7b8`, `0x00105e68` |
| `0x2000` | 13 | D-Pad Right | `0x001ee7d4`, `0x00105e84` |
| `0x4000` | 14 | D-Pad Down | `0x001ee7e8`, `0x00105ea0` |
| `0x8000` | 15 | D-Pad Left | `0x001ee7a4`, `0x00105ebc` |

## 3. Player Input Wrapper (`CPlayerPad` at `CPlayer + 0x50`)
- `CPlayerPad::isButtonTrg(CPlayerPad* this, u32 mask)` at **`0x001ee238`**:
  1. Checks Type A/B swap when `*(this + 0x58) != 0` and mask is `0x40`/`0x10` (does NOT affect `0x0200`).
  2. Checks gameplay input block via `0x001cc1e8` (global cutscene/pause/freeze state).
  3. Checks `*(float*)(this + 0x50) > 0.0f` (short input cooldown timer).
  4. Calls `0x00105838(mask, 0)` (`hw_isTrg`).
- Note on `0x002d0838(CPlayer*)`: reads `lhu 0xbe6($a0)` (event/dialog lock flag checked inside `exeStandUp` at `0x001ddab0`, `0x001ddaf0`, `0x001ddb64`, `0x001ddbb4`, `0x001ddc48`).
- Analog stick fields updated at `0x001edf4c..0x001edfa4` on `CPlayerPad`:
  - `+0x20` (`CPlayer + 0x70`): desired stick yaw angle (`atan2(lx, ly)`).
  - `+0x24` (`CPlayer + 0x74`): normalized stick magnitude, clamped `<= 1.0f` (`0x3f800000`).
  - Zeroed cleanly by `0x001ee168` whenever input is locked.

## 4. Exhaustive Collision Audit for `0x0200` (L3)
- Scanned all `76` calls to `0x00105838`, `0x00105868`, `0x001ee238`, `0x001ee2d8` and all `31` calls to `0x00105898` and `0x001058c8` across `0x00100000..0x002d8b68`.
- Also scanned for `addiu/ori $a0/$a1, $zero, 0x0200`: the few matches (`0x0010bf64`, `0x00120220`, `0x001229d8`, etc.) are buffer/string sizes (`512`), none near pad logic.
- (Earlier `andi $v0, $v0, 0x200` at `0x001e021c` reads `CPlayer + 0x450` (`Flag1` bit 9), not controller input; `.rodata` `"0xl3"` at `0x003bddf0` has zero `.text` xrefs.)
- **Conclusion:** Bit `0x0200` (L3) is 100% free, available identically in Type A & Type B controls, and `CPlayerPad::isButtonTrg(player + 0x50, 0x0200)` naturally respects game input locks and provides glitch-free single-frame edge toggle detection.
