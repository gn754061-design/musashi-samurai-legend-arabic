# Phase 1 — Player & Game Death State Map (`SLUS-20983`)

| Symbol / Struct | Address / Offset | Size | Purpose |
|---|---|---|---|
| `CGame::m_pInstance` | `*(u32*)0x002DD288` | 4 B | Singleton pointer to `CGame` |
| `CGame::flags` | `CGame + 0x70` | 4 B | `0x80`=is_retake, `0x100`=crystal_vfx, `0x400`=reqRetry, `0x1000`=keep_voice, `0x2000`=curtain |
| `CGame::state` | `CGame + 0x74` | 2 B | Main game state (`4` = Game Over) |
| `CGame::cur_area_scene` | `CGame + 0xEC` | 4 B | `s16 scene` (`+0xEC`), `s16 area` (`+0xEE`) -> `(area << 16) | scene` |
| `CGame::anchor_area_scene` | `CGame + 0xF0` | 4 B | Target `(area << 16) | scene` reloaded by `CGame::retake` |
| `CSceneChanger::m_NextAreaScene` | `0x003D0A30` | 4 B | Next `(area << 16) | scene` queued for `setAreaScene` |
| `CSceneChanger::m_PrevAreaScene` | `0x003D0C78` | 4 B | Previous `(area << 16) | scene` saved by `setAreaScene` |
| `CPlayer::state` | `CPlayer + 0x534` | 4 B | `0x1C` = Death (`initOut`/`exeOut`), `0x2D` = Tenku special |
| `CGameWork(1, 0)` | Int slot `0` | 4 B | `prev_scene` used by ATEL `.ABC` scripts to select entrance spawn point |
| `CGameWork(1, 6)` | Int slot `6` | 4 B | Physical `CCheckPoint` crystal anchor (`cur_area_scene` if crystal, `0` otherwise) |
| `CGameWork(1, 0xE0)` | Int slot `0xE0` | 4 B | Retry counter for current anchor (incremented on `retake`, reset on new anchor) |
| `g_sprint_active` (Sprint V1) | `0x003AB5F0` | 4 B | Modern Sprint V1 toggle flag (must reset to `0` on `retake`) |
