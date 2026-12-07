# Phase 4 — World State Restore Analysis

Because Modern Respawn V1 leverages the game's **own native `CGame::setAnchor(0)` + `CGame::retake(1)`** pipeline rather than teleporting the player in-place:
- **Enemies & Bosses:** Re-instantiated cleanly from `startLoadSceneData` + `SL*.ABC` (`resetEnemyToLoad`). No stale AI states, no dead-boss softlocks, no half-HP desyncs.
- **Destructibles & Collisions:** `CCollUtil::_backupChipStatus()` / `_restoreChipStatus()` snapshots and restores exact world chip state.
- **Player Parameters:** `CGameWork::backup()` / `rollback()` snapshots and restores `0x1B0` bytes of `m_pMCWork` (inventory, items used during failed attempt, status), while `preReSetupData` guarantees full HP and full MP.
- **EE Memory Heap:** `CMemMan::reconstituteHeap()` (`0x00107F80`) completely resets the scene heap on every respawn — zero memory fragmentation or leaks across unlimited retries.
