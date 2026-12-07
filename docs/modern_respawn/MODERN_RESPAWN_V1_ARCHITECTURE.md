# Phase 7 — Modern Respawn V1 Architecture

## Selected Strategy: Native Area-Entry Smart Checkpoint Expansion (Approach A+B Hybrid)
Instead of inventing a fragile custom save/teleport system, Modern Respawn V1 expands the game's **native `CGame::setAnchor` / `CGame::retake` checkpoint engine** using **2 surgical MIPS hooks** and a **small code cave at `0x003AB000`** (inside the verified zeroed `.sndata` block `0x003AA000..0x003AB37F`):

1. **Hook 1 (`CGame::preSetupAtel` @ `0x0024EF3C` -> `0x003AB000`):**
   - Preserves vanilla anchoring whenever `$s1 != 0` (`anchor == 0` or `prev_scene in {0x7F, 0x80}`).
   - Additionally triggers `CGame::setAnchor(0)` automatically whenever:
     - `1 <= cur_area <= 6` (field, dungeon, and story boss areas only), **AND**
     - `cur_area_scene != anchor_area_scene` (new room entry only — never clobbers physical crystal anchors or retry counters during `retake`/`retry`), **AND**
     - `(cur_area, cur_scene)` is NOT `(1, 3)` or `(1, 17)` (`RideAndSlash.rel`).
2. **Hook 2 (`CGame::setAreaScene` @ `0x0024E798` -> `0x003AB080`):**
   - Runs strictly on `retake` (`CGame->flags & 0x80`) right after `CGameWork::getInt(1, 6)`.
   - Clears `g_sprint_active` (`*(u32*)0x003AB5F0 = 0`) so Modern Sprint V1 never sticks across death/respawn.
   - If `CGameWork(1, 6) != 0` (physical `EF2230` crystal): jumps to `0x0024E7A0` (100% vanilla crystal VFX + `prev_scene = 0`).
   - If `CGameWork(1, 6) == 0` (auto-anchor):
     - Checks `next_area = m_NextAreaScene >> 16`. If `1 <= next_area <= 6`, reads rolled-back `CGameWork::getInt(1, 0)`.
     - If rolled-back `prev_scene` is NOT `0x7F` and NOT `0x80`, passes it in `$a2` to `CGameWork::setInt(1, 0, $a2)` so the reloaded room's ATEL script spawns Musashi at the exact entrance door he entered from!
     - Otherwise passes `$a2 = 0` (100% vanilla fallback).
