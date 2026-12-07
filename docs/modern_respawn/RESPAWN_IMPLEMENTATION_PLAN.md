# Phase 7 — Implementation Plan

1. Author `/work/tools/apply_modern_respawn_v1.py`:
   - Copy verified base ISO `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso` (`SHA-1: f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`) to `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso` (never overwrite base).
   - Assert intact signatures for Modern Camera, Jump Cancel V1, Modern Sprint V1, and Arabic V2.
   - Assert cave `0x003AB000..0x003AB1FF` is 100% zeroed.
   - Assert exact original bytes at `0x0024EF3C..0x0024EF43` and `0x0024E798..0x0024E79F`.
   - Assemble MIPS32/EE instructions for Hook 1, Hook 2, and Cave (`0x003AB000` & `0x003AB080`), patch `SLUS_209.83` in-place at ISO offset `0x6BA41800`, and verify via Capstone disassembly.
2. Run isolated live PCSX2 QA on `DISPLAY=:102` (`PINESlot=28015`):
   - Verify boot, Arabic UI, Modern Camera, Jump Cancel V1, Modern Sprint V1.
   - Advance past Area 1 Scene 1 into a sub-area (`Area 1 Scene 2` or further), verify `CGame->anchor_area_scene` automatically updates to the sub-area!
   - Trigger player death (HP=0), verify Arabic Game Over screen, select Continue, verify respawn **in the current sub-area** (NOT chapter start) with full HP/MP and `g_sprint_active == 0`.
   - Run repeated death stress test (5 consecutive deaths/respawns) verifying zero leaks, zero crashes, and working combat/sprint/camera post-respawn.
