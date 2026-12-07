# Phase 7 — Respawn Decision Tree

```
Player Enters Scene -> CGame::preSetupAtel (0x0024EF3C -> 0x003AB000)
 ├─ Vanilla condition ($s1 != 0: anchor==0 or prev in {0x7F, 0x80})?
 │   └─ YES -> CGame::setAnchor(0) [Vanilla]
 └─ NO:
     ├─ 1 <= cur_area <= 6? (Excludes Area 0 Town & Area 7 Arena)
     │   └─ NO -> Skip [Vanilla]
     ├─ cur_area_scene != anchor_area_scene? (Protects retake/retry & crystals)
     │   └─ NO -> Skip [Vanilla]
     ├─ (cur_area == 1 && cur_scene in {3, 17})? (Excludes RideAndSlash)
     │   └─ YES -> Skip [Vanilla]
     └─ ALL PASS -> CGame::setAnchor(0) [Auto-Anchor Current Room!]

Player Dies -> Game Over -> Continue -> CGame::retake(1) -> CGame::setAreaScene (0x0024E798 -> 0x003AB080)
 ├─ Always: *(u32*)0x003AB5F0 = 0 (Reset Modern Sprint V1)
 ├─ CGameWork(1, 6) != 0 (Physical EF2230 Crystal)?
 │   └─ YES -> flags |= 0x100 (Crystal VFX), prev_scene = 0 [Vanilla Crystal]
 └─ NO:
     ├─ 1 <= next_area <= 6?
     │   └─ NO -> prev_scene = 0 [Vanilla Area 0 / Area 7]
     └─ YES -> read rolled-back prev = CGameWork::getInt(1, 0)
         ├─ prev in {0x7F, 0x80}? -> prev_scene = 0 [Vanilla Chapter Start]
         └─ ELSE -> prev_scene = prev [Exact Sub-Area Entrance Respawn!]
```
