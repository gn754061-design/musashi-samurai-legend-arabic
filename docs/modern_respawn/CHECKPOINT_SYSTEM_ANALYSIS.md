# Phase 2 — Native Checkpoint System Analysis (`SLUS-20983`)

## Complete Caller Inventory of `CGame::setAnchor(int)` (`0x00251100`)
Static cross-reference search of all `JAL 0x00251100` (`0x0C094440`) instructions in `SLUS_209.83` confirmed **only 4 callers** in the entire binary:

1. `0x0020663C` — `CArenaDesk::execTrade` (`0x002064E8`): Sets anchor when initiating an Arena match (`Area 7`).
2. `0x0020D07C` — `ATEL::CCheckPoint::checkTrap` (`0x0020D038`): Physical glowing crystal (`EF2230`) touched by Musashi -> calls `CGame::setAnchor(1)`.
3. `0x00227E9C` — `StartVSM` (`0x0021E5D0`, jump table `0x003C7F00` opcode `24` / `0x18`): ATEL script opcode `setAnchor` -> calls `CGame::setAnchor(0)`.
4. `0x0024EF44` — `CGame::preSetupAtel` (`0x0024EEE0`): Automatic anchor only on initial empty anchor or leaving Town (`prev_scene in {0x7F, 0x80}`).

## What `CGame::setAnchor(int use_crystal)` Does
1. Stores `CGame->anchor_area_scene = CGame->cur_area_scene`.
2. Stores `CGameWork::setInt(1, 6, use_crystal ? cur_area_scene : 0)`.
3. If `cur_area_scene != old_anchor_area_scene`, resets `CGameWork::setInt(1, 0xE0, 0)`.
4. Calls `CGameWork::backup()` (`0x00252610`).
5. Calls `CCollUtil::_backupChipStatus()` (`0x001FCBF0`).
