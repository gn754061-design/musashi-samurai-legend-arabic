# Physical PlayStation 2 Hardware Verification Plan

**Target Build:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso`
**SHA-1:** `0979711ad4fe4ed74df462f3e2bd65a6428a39fc`
**Current Physical Hardware Status:** **NOT YET EXECUTED (PENDING)** — Emulator verification in PCSX2 is necessary but does **not** substitute for real PS2 Emotion Engine + IOP + DVD/OPL hardware testing.

---

## 1. Hardware Constraints to Validate on Real PS2

1. **Strict 32 MiB EE Physical RAM Ceiling (`0x00000000–0x01FFFFFF`):**
   - Confirm `CMemMan::m_pMallocEnd = 0x01FF0000` boots cleanly and never triggers TLB/Address Error exceptions on real R5900 hardware (PS2 Fat SCPH-3900x/5000x and PS2 Slim SCPH-7000x/9000x).
2. **EE Main Thread Stack Guard (`0x01FF0000–0x01FFFFFF`, `64 KiB`):**
   - Verify no stack overflow occurs during deepest call chains: Memory Card save/load (`MCSERV.IRX`), Arena trophy/reward popups, boss cutscenes, and Area 2/3/4/7 transitions.
3. **Disc / OPL Streaming Latency (`CDVDSTM.IRX` + `CRcf::_readRCFProc`):**
   - Real DVD-ROM / OPL SMB / OPL MX4SIO / HDD streaming has different timing than PCSX2's fast ISO reader. Verify `0x00101EF4` (`jal CMemMan::reconstituteHeap`) causes no audio stutter, deadlock, or semaphore contention under real disc latency.
4. **Memory Card Compatibility (`8 MiB MagicGate`):**
   - Confirm existing English `SLUS-20983` saves load without corruption and new saves created on `UI_FIX_V2` save/load cleanly on both Port 1 and Port 2.

---

## 2. Step-by-Step Physical PS2 Test Checklist

| Test ID | Scenario | Target Area / Feature | Pass Criteria | Status |
|---|---|---|---|---|
| `HW-01` | Cold boot to Title Screen -> New Game / Load Save | Boot + Arabic V2 + Loading Screen | Boots cleanly; *"جارٍ التحميل..."* renders without flicker or freeze | **PENDING** |
| `HW-02` | Area 3 Scene 3 -> Area 3 Scene 7 transition | `Area3DLL.rel` + Heap Expansion | Loads smoothly with zero infinite loading freeze | **PENDING** |
| `HW-03` | Heavy scenes (`Area 2 Scene 2`, `Area 4 Scene 6`, `Area 7 Scene 31`) | Peak RAM footprint (`10.6–12.0 MiB`) | Zero crashes, zero texture corruption, stable 60 fps | **PENDING** |
| `HW-04` | 20+ consecutive deaths / Modern Respawn V1 cycles | Respawn + Heap stability | Zero slowdown, zero freeze, intact HUD/camera | **PENDING** |
| `HW-05` | Arena battles (timer, defeat counter, cleared cups, item rewards) | UI Fix V1/V2 + HUD | Timer ticks cleanly, defeat counter unclipped, rewards legible | **PENDING** |
| `HW-06` | Modern Camera + Jump Cancel V1 + Modern Sprint V1 (L3) | Gameplay patches + Audio | All controls responsive; sprint audio synced; zero desync | **PENDING** |
| `HW-07` | Memory Card Save / Load on Port 1 and Port 2 | `MCSERV` + `SY1000.CTD` | Arabic Port 1/2 labels accurate; save reloads cleanly | **PENDING** |
| `HW-08` | 2+ hour continuous playthrough across Areas 1–5 | Long-duration fragmentation | Zero infinite loading screens, zero stack/heap crashes | **PENDING** |

---

## 3. Recommended Delivery Methods for Physical Testing

- **Primary:** OPL (Open PS2 Loader) over internal HDD (Fat) or SMB / MX4SIO (Slim) with default modes (no extra GSM/cheat hooks).
- **Secondary:** Burned DVD-R (ESR / MechaPwn / Modchip) to validate true optical seek timing on `CDVDSTM.IRX`.
