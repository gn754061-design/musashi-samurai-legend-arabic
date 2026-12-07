# Phase 6 — Special Gameplay Respawn Matrix

| Gameplay Mode | Area / Scene | Handling in Modern Respawn V1 |
|---|---|---|
| **Antheum Town / Hub** | `Area 0` (all scenes) | Excluded (`cur_area == 0`) -> 100% vanilla |
| **Arena Battles** | `Area 7` (all 16 scenes) | Excluded (`cur_area >= 7`) -> 100% vanilla (`CArenaDesk` anchor + auto-retake) |
| **Ride & Slash Motorcycle** | `Area 1 Scene 3`, `Area 1 Scene 17` | Excluded by explicit Guard 3 (no `.ABC` script) -> falls back to prior anchor |
| **Physical Checkpoint Crystals** | 11 `EF2230` scenes | 100% preserved (`CGameWork(1,6) != 0` keeps crystal VFX & `prev_scene = 0`; Guard 2 prevents clobbering on retake) |
| **Lava / Pit Non-Fatal Hazards** | `CPlayer::initYougan` (`reqRetry`) | 100% vanilla (does not set `0x80`; Guard 2 skips re-anchoring since `cur == anchor`) |
| **Tenku Escort / Rescue** | `Area 6 Scene 11` (`reqRetryTenku`) | Auto-anchors at room entry; `CGameWork` byte `0x40` rolled back cleanly on death |
| **Dakko (Carrying Maidens/NPCs)** | Field/Dungeon scenes | `initOut` stops Dakko cleanly; `retake` reloads current room with maiden/NPC reset cleanly |
