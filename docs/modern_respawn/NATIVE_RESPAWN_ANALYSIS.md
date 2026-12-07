# Phase 1 — Native Respawn Analysis (`SLUS-20983`)

## Two Native Reload Mechanisms
Musashi: Samurai Legend has two distinct native scene-reload paths in `CGame`:

### 1. `CGame::retake(int)` (`0x00251978`) — Game Over Respawn
- Triggered by `CGame::selectOverChoices` (Continue) and `CGame::gameover` (Arena).
- Sets `CGame->flags` (`CGame+0x70`) bit `0x80` (`is_retake`).
- Requests scene transition to `CGame->anchor_area_scene` (`CGame+0xF0`).
- Executes full scene teardown + `CGame::preReSetupData` (`0x0024E4A0`):
  - `CMemMan::reconstituteHeap()` (`0x00107F80`) — full EE scene heap reset.
  - `CGameWork::rollback()` (`0x00252780`) — restores backed-up script variables & `m_pMCWork`.
  - `CCollUtil::_restoreChipStatus()` (`0x001FCC90`) — restores destructible/collision chip state.
  - `CPlayerParam::setHP(getNowMaxHP())` and `setMP(getNowMaxMP())` — restores full HP & MP.
  - `CGame::setAreaScene()` (`0x0024E720`) — clears `0x80`, increments retry counter `CGameWork(1, 0xE0)`, sets `CGameWork(1, 0)` (`prev_scene`), checks `CGameWork(1, 6)` for crystal VFX (`flags |= 0x100`), updates `CGame+0xEC`.

### 2. `CGame::retry()` (`0x00251A20`) — Non-Fatal Environmental Hazard Reload
- Triggered only by `CGame::reqRetry()` (`0x002519F8`) from `CPlayer::initYougan`.
- Reloads `CGame->cur_area_scene` (`CGame+0xEC`) **without** setting `0x80` (so `CGameWork::rollback()` does NOT run and reduced HP is preserved).

## Root Cause of Chapter-Start Respawns
`CGame::preSetupAtel` (`0x0024EEE0..0x0024EF4C`) only calls `CGame::setAnchor(0)` when:
- `(cur_area < 7 && anchor_area_scene == 0)`, **OR**
- `CGameWork::getInt(1, 0) in (0x7F, 0x80)` (leaving Antheum/Town hub).

As a result, progressing through sub-areas inside a chapter never updates `CGame->anchor_area_scene` unless the player explicitly touches one of the **11 physical `EF2230` Checkpoint Crystals** in the entire game or an ATEL script explicitly invokes opcode `0x18` (`setAnchor`).
