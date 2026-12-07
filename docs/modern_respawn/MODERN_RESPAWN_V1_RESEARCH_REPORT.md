# Musashi: Samurai Legend (SLUS-20983) — Modern Respawn V1 Research Report

## Executive Summary
Complete reverse-engineering of `SLUS_209.83` (NTSC-U, `12,097` decoded `SNR1` C++ symbols at `0x0036128C`) and `16,197` disc CRcf records across `187` stage bundles (`G100..G107`) revealed why vanilla death frequently forces long chapter replays:

1. Out of `187` scene bundles, only **11 scenes** contain a physical `EF2230` Checkpoint Crystal (`ATEL::CCheckPoint::checkTrap` -> `CGame::setAnchor(1)`).
2. `CGame::preSetupAtel` (`0x0024EEE0..0x0024EF4C`) only triggers automatic anchoring (`CGame::setAnchor(0)`) when `anchor_area_scene == 0` or when leaving Town (`CGameWork(1, 0) in {0x7F, 0x80}`).
3. `CGame::setAreaScene` (`0x0024E784`) unconditionally overwrites `CGameWork(1, 0)` (`prev_scene`) with `0` on `retake`, discarding the backed-up entrance room ID needed by sub-area ATEL `.ABC` scripts (`SL*.ABC`) to place Musashi at the correct door.

## Selected Native Architecture
**Approach A+B Hybrid (Native Area-Entry Smart Checkpoint Expansion):**
- Expands `CGame::preSetupAtel` to call the game's own `CGame::setAnchor(0)` on entering any safe Area 1–6 sub-area or story boss room (`14` story boss rooms across Areas 1, 2, 4, 5, 6), while excluding `Area 0` (Town/Duel), `Area 7` (Arena), `RideAndSlash.rel` (`Area 1 Scene 3, 17`), and already-anchored scenes (preserving physical `EF2230` crystals and retry counters).
- Updates `CGame::setAreaScene` on non-crystal Area 1–6 retakes to preserve the rolled-back `CGameWork(1, 0)` (`prev_scene`, except Town departures `0x7F`/`0x80` -> `0`) and reset `g_sprint_active` (`0x003AB5F0 = 0`).
- Zero changes to Memory Card save format, audio, or dynamic heap allocation (`CMemMan::reconstituteHeap()` runs natively on every respawn).
