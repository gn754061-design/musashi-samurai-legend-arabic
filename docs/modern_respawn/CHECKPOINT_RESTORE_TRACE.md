# Phase 2 — Checkpoint Restore Trace (`retake` -> `setAreaScene` -> `preSetupAtel`)

1. `CGame::selectOverChoices` (`0x00251838`) calls `CGame::retake(1)` (`0x00251978`).
2. `CGame::retake` sets `CGame->flags |= 0x80` and queues `CSceneChanger::m_NextAreaScene = CGame->anchor_area_scene`.
3. `CGame::preReSetupData` (`0x0024E4A0`) runs:
   - `CMemMan::reconstituteHeap()` (`0x00107F80`)
   - Sees `flags & 0x80`: calls `CGameWork::rollback()`, `CCollUtil::_restoreChipStatus()`, `setHP(getNowMaxHP())`, `setMP(getNowMaxMP())`.
4. `CGame::setAreaScene` (`0x0024E720`) runs:
   - Sees `flags & 0x80`: clears `0x80`, increments `CGameWork(1, 0xE0)`, checks `CGameWork(1, 6)`.
   - **Vanilla Defect for Sub-Area Anchors:** Unconditionally overwrites `CGameWork(1, 0) = 0` (`prev_scene = 0`) at `0x0024E784` (`move $s0, $zero`), discarding the backed-up entrance `prev_scene` that sub-area ATEL scripts use to place Musashi at the correct door!
   - If `CGameWork(1, 6) != 0`, sets `CGame->flags |= 0x100` (crystal respawn VFX).
   - Stores `CGame->cur_area_scene = m_NextAreaScene`.
5. `CGame::startLoadSceneData` (`0x0024E9F0`) loads map geometry, enemies, and `SL*.ABC`.
6. `CGame::preSetupAtel` (`0x0024EEE0`) initializes ATEL and spawns Musashi via `getPlayerStageStartData` (`0x002050D0`).
