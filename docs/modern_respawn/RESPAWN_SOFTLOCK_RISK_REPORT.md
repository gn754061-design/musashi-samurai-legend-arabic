# Phase 4 — Respawn Softlock Risk Report

| Risk Scenario | Mitigation in Modern Respawn V1 | Residual Risk |
|---|---|---|
| Respawning in `Area 0` (Town / Duel) or `Area 7` (Arena) | Explicitly excluded (`1 <= cur_area <= 6` guard in Hook 1 & Hook 2) | None (100% vanilla) |
| Respawning in `RideAndSlash.rel` motorcycle scenes (`Area 1 Scene 3, 17`) | Explicitly excluded by Guard 3 (no `.ABC` script) | None (falls back to prior anchor) |
| Overwriting a physical `EF2230` Checkpoint Crystal on repeated death | Guard 2 (`cur_area_scene != anchor_area_scene`) prevents re-anchoring on `retake`/`retry` | None |
| Wrong door / OOB spawn in sub-area due to `prev_scene == 0` | Hook 2 preserves rolled-back `CGameWork(1, 0)` on non-crystal Area 1–6 retakes | Low (verified in runtime QA) |
| Stuck Sprint state after dying while sprinting | Hook 2 clears `*(u32*)0x003AB5F0 = 0` on every `retake` | None |
| Heap exhaustion on repeated deaths | Native `CMemMan::reconstituteHeap()` runs on every `retake` | None |
