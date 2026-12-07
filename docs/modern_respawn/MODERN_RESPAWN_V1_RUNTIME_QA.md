# Musashi: Samurai Legend (SLUS-20983) — Modern Respawn V1 Runtime QA Report

## Test Environment
- **Emulator:** PCSX2 Canary (isolated `DISPLAY=:102`, `PINESlot=28015`, `DISPLAY=:101` untouched)
- **Script:** `/work/tools/qa_modern_respawn_v1.py`
- **Raw Metrics:** `/work/research/modern_respawn/qa_runtime_metrics.json`
- **Screenshots:** `/work/research/modern_respawn/screenshots/` (`01_title_arabic.png`, `02_subarea_arrived.png`, `03_arabic_gameover_prompt.png`, `04_post_respawn_1_subarea.png`, `05_post_respawn_5_stress.png`)

## Verified Runtime Results (PCSX2 Emulator)
| Test Case | Observed Live Evidence | Verdict |
|---|---|---|
| Boot & Arabic UI Integrity | Clean boot to gameplay & fiery Arabic Game Over (`انتهت اللعبة` / `متابعة` / `إنهاء اللعبة`) | **PASS (Emulator)** |
| Sub-Area Auto-Anchor (Hook 1) | Entering `Area 1 Scene 11` (`0x1000b`) from `0x1000a` automatically set `anchor_area_scene = 0x1000b` | **PASS (Emulator)** |
| Death While Sprinting (`Cycle #1`) | Pre-death `g_sprint=1`, `HP=0.0` -> `p_state=28` (`initOut/exeOut`) -> `cgame_state=4` -> Continue -> `g_sprint=0`, `HP=100.0` | **PASS (Emulator)** |
| Sub-Area Respawn & `prev_scene` (Hook 2) | Reloaded `cur=0x1000b` (NOT `0x1000a`), preserved `prev_scene=0x1000a`, clean ground spawn `[92.0, -29.81, 420.0]` | **PASS (Emulator)** |
| 5x Repeated Death Stress Test | 5 consecutive deaths/respawns: `retry_count` incremented `1 -> 2 -> 3 -> 4 -> 5`, `HP=100.0`, `spr=0`, zero crashes/leaks | **PASS (Emulator)** |
| Post-Respawn Modern Sprint V1 | `normal_speed=48.0` -> `sprint_speed=72.0` (`1.500x`), `sprint_active=1` | **PASS (Emulator)** |
| Post-Respawn Jump Cancel V1 | `attack_state=4` -> Jump -> `jump_cancel_state=6` immediately | **PASS (Emulator)** |
| Physical PS2 Hardware | Not tested in this session | **NOT YET TESTED** |
