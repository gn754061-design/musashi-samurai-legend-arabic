# Phase 5 — Last Safe Position Feasibility Study

## Evaluation of Approach C (In-Place Last Safe Ground Position)
We analyzed `CPlayer::checkStandAtari` (`0x001CE230`) and `CPlayer` ground flags (`+0x4FC`) to evaluate recording Musashi's last grounded `(X, Y, Z, yaw)` and teleporting him back on death.

## Why Approach C Was Rejected for V1
1. **Stale World/Script State:** Teleporting Musashi in-place without `CGameWork::rollback()` and scene reload leaves triggered ambushes, locked doors, half-dead boss phases, broken floor triggers, and ATEL coroutine states desynchronized.
2. **Hazard/Cliff Loops:** Grounded coordinates near moving platforms, collapsing bridges, rising lava, or boss AoE zones can trap the player in immediate re-death loops.
3. **Superior Native Alternative:** Extending the game's own `CGame::setAnchor(0)` + `CGame::retake(1)` to every safe Area 1–6 room entry (Approach A+B Hybrid) provides **full native world/enemy/heap/item rollback**, **safe verified door spawn coordinates**, and **zero softlock risk** while eliminating chapter-start backtracking.
