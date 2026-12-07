# Stability Known Issues & Residual Risks

**Audited Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso` (`SHA-1: 0979711ad4fe4ed74df462f3e2bd65a6428a39fc`)

---

## 1. Known Engine Characteristics (Not Caused by Patches)

1. **Non-Compacting Retail Heap (`CMemMan`):**
   - `CMemMan::reconstituteHeap()` coalesces adjacent free blocks and retracts `m_pMallocPtr` only when top-of-heap blocks are free; it cannot relocate live objects.
   - Multi-hour sessions without saving/reloading can still accumulate fragmented holes (`~8.6 MiB` observed in the user's Area 3 save state). `UI_FIX_V2` mitigates this with `+192 KiB` (`0x01FF0000`) of additional contiguous headroom (`+174 KiB` net over `ORIG_EN`).
2. **Antigrav Vehicle Stage Detection in `run_regression_suite.py`:**
   - `warp_scene_via_retake()` checks on-foot `ADDR_CPLAYER_PTR != 0` and `cgame_state == 3`, so vehicle stages (`Area 2 Scene 2`, `Area 4 Scene 6`) report `ok=False` despite loading cleanly at 59 FPS (visually verified via `heavy_Area2_Scene2_12MB.png` and `heavy_Area4_Scene6_10.6MB.png`). Future harness enhancement: add vehicle-stage readiness check.

---

## 2. Unverified / Pending Scope (Honest Disclosure)

1. **Physical PS2 Hardware Testing:** Not yet performed on retail PS2 Fat/Slim (`32 MiB` EE RAM, real `CDVDSTM.IRX` optical/OPL timing, real MagicGate Memory Card). Tracked in `PHYSICAL_PS2_TEST_PLAN.md`.
2. **Extended 30-Minute to 8-Hour Continuous Play Soak:** Not yet performed end-to-end across all 187 scenes (`Area 4–7`, `Area 7 Scene 31` `#2` heaviest boss arena).
3. **Late-Game Arena Cleared-Cup Scrolling & Memory Card Port 1/2 Live Capture:** Static-verified in `UI_FIX_V2`; awaiting live verification with a late-game cleared-cup Memory Card save.

---

## 3. Confirmed Non-Issues (Cleared by This Audit)

- **Zero** high-RAM (`0x01FC0000–0x01FF0000`) address collisions in `SLUS_209.83` or any of the 22 `.rel` overlays.
- **Zero** stack overflow risk (`64 KiB` stack guard = `3.96×` observed `16.17 KiB` deep-playthrough peak).
- **Zero** `CRcf::_readRCFProc` thread-safety risk (`CMemMan::reconstituteHeap` is semaphore-protected and natively called on the exact same `CRcf` thread at `0x001025C4`).
- **Zero** memory leak in Modern Respawn V1 (`20/20` cycles, `<= 0 B/cycle` drift).
- **Zero** graphical texture RAM overhead (`+0 B` across all 159 modified `.VTM`/TIM2 records).
