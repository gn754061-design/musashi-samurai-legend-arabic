# Phase 1 — Death System Analysis (`SLUS-20983`)

## Overview
Reverse-engineering of `SLUS_209.83` (NTSC-U, `PT_LOAD[0]` `0x00100000`, `file_offset = VA - 0x000FF000`, full SN-Systems `SNR1` symbol table decoded at `0x0036128C` with `12,097` symbols) identified the complete native player death pipeline.

## Death Entry Points
All fatal player states funnel through `CGame::reqGameover(int)` (`0x00251198`), which has **exactly 4 call sites** in the entire executable:

| Call Site VA | Containing Function | Trigger Condition |
|---|---|---|
| `0x001D3E6C` | `CPlayer::initYougan(int)` (`0x001D3DF8`) | Fatal lava/environmental hazard damage (`HP - hazard_dmg <= 0.0f`) |
| `0x001DEA4C` | `CPlayer::initOut(int)` (`0x001DE8E0`) | Immediate Game Over in Duel/Arena (`PL::chkAreaDuel()`, Area 0 Scene 121 / `0x79`) |
| `0x001DEA5C` | `CPlayer::initOut(int)` (`0x001DE8E0`) | Immediate Game Over branch in `initOut` |
| `0x001DEBF4` | `CPlayer::exeOut()` (`0x001DEA80`) | Normal combat/field death after collapse animation finishes |

## Normal HP=0 Death Sequence
1. `CPlayer::chkDamage()` (`0x001DE168`) checks `CPlayerParam::getHP() < 1.0f` or incoming damage reducing HP to `<= 0`.
2. Calls `CPlayer::initOut(player, 0)` (`0x001DE8E0`):
   - Sets player state to `0x1C` (death state) at `CPlayer+0x534`.
   - Stops Dakko/carry state via `0x001E07E0`.
   - Plays ground death animation (`0x52`) or aerial death animation (`0x12`).
   - Checks `PL::chkAreaDuel()` (`0x001F0EA0`, checks Area `0` Scene `0x79` = `121`); if true, calls `CGame::reqGameover` immediately.
3. `CPlayer::exeOut()` (`0x001DEA80`) advances the death animation until completion, then calls `CGame::reqGameover(0)` at `0x001DEBF4`.

## Environmental Hazard / Lava Path (`CPlayer::initYougan`)
- Called from `isStartYougan`, `sendDoll`, `exeJump`, and `exeDakkoJump`.
- Subtracts hazard damage (`*(float*)0x002DC4E4`) from player HP.
- **If `HP <= 0.0f`:** Calls `CGame::reqGameover(0)` + `CPlayer::initOut(0)`.
- **If `HP > 0.0f`:** Stores remaining HP and calls **`CGame::reqRetry()` (`0x002519F8`)**, setting `CGame+0x70 |= 0x400`, which reloads the **current** `(area, scene)` (`CGame+0xEC`) via `CGame::retry()` (`0x00251A20`) **without** rolling back `CGameWork`.
