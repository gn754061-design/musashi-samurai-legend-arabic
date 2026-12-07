#!/usr/bin/env python3
"""
qa_ui_fix_v2_pass2.py
Live PCSX2 runtime QA on DISPLAY=:102 (PINESlot=28015) for:
  1. Memory Card Port 1 & Port 2 Selection (Defect D)
  2. Save/Load File Slot Screen (Defect E)
  3. Live Arena Timed Battle (Area 7 Scene 1: Countdown Timer + Defeated Enemy Counter 0 & 21) (Defect C)
"""

import os
import struct
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import (
    ADDR_CPLAYER_PTR,
    launch_pcsx2,
    shutdown_pcsx2,
    tap,
)

V2_ISO = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso"
SHOT_DIR = Path("/work/research/arabic_ui_layout_hud_fix_v2/screenshots")
ADDR_CGAME_PTR = 0x002DD288
ADDR_GW_G0_INT = 0x006B37B0


def pine_write32(pine, addr: int, val: int):
    pine.req(bytes((6,)) + struct.pack("<II", addr, val & 0xFFFFFFFF))


def pine_writef(pine, addr: int, val: float):
    pine_write32(pine, addr, struct.unpack("<I", struct.pack("<f", val))[0])


def grab(name: str):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    out = SHOT_DIR / name
    subprocess.run(["import", "-window", "root", str(out)], env=dict(os.environ, DISPLAY=":102"), check=False)
    print(f"  [SHOT] {out}")
    return str(out)


def main():
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    xvfb, pcsx2, pine = launch_pcsx2(V2_ISO)
    try:
        # 1. Boot cleanly to Title Menu (watch for title screen without overshooting into New Game)
        time.sleep(15.0)
        tap("Return", 0.14, 2.0)  # skip Square Enix / logo
        tap("Return", 0.14, 2.5)  # skip FMV -> Press Start
        tap("Return", 0.14, 2.0)  # open Title Menu (New Game / Load Game)
        grab("06_title_menu_clean.png")

        # 2. Select Load Game (Down + Cross) -> Memory Card Port Selection!
        tap("s", 0.12, 0.7)
        tap("z", 0.14, 2.0)
        grab("07_mc_port1_v2.png")

        # Move to Port 2 to verify identical horizontal alignment (Defect D)!
        tap("s", 0.12, 0.7)
        grab("08_mc_port2_v2.png")

        # Move back to Port 1 and enter Save/Load Slot Screen (Defect E)!
        tap("w", 0.12, 0.6)
        tap("z", 0.14, 3.5)
        grab("09_save_load_slots_v2.png")

        # Return to Title Menu & Start New Game -> Warp via native retake to Area 7 Scene 1 (Timed Arena Battle!)
        for _ in range(3):
            tap("x", 0.14, 0.8)
            tap("k", 0.14, 0.8)
        tap("w", 0.12, 0.5)
        tap("z", 0.14, 2.0)
        tap("F4", 0.12, 0.2)
        cp = 0
        for i in range(450):
            cp = pine.read32(ADDR_CPLAYER_PTR)
            st = pine.read32(cp + 0x534) if cp != 0 else -1
            if cp != 0 and st in (0, 1, 2):
                time.sleep(0.30)
                if pine.read32(cp + 0x534) in (0, 1, 2):
                    break
            if i % 15 == 0:
                tap("Return", 0.10, 0.12)
            tap("z", 0.10, 0.18)
        tap("F4", 0.12, 0.4)
        assert cp != 0, "Failed to reach playable"

        # Dev-QA warp to Area 7 Scene 1 (Bleeders Cup 50: Timed Arena Battle + Defeated Enemy Counter!)
        cg = pine.read32(ADDR_CGAME_PTR)
        g0_u = pine.read32(ADDR_GW_G0_INT)
        g0_buf = pine.read32(g0_u)
        pine_write32(pine, cg + 0xF0, 0x00070001)  # anchor = Area 7 Scene 1
        pine_writef(pine, g0_buf + 0xB * 4, 0.0)   # trigger Game Over -> Continue -> native load of Area 7 Scene 1
        time.sleep(7.5)
        for _ in range(10):
            tap("z", 0.14, 0.35)
        time.sleep(4.0)
        tap("F4", 0.12, 0.2)
        for _ in range(80):
            tap("z", 0.10, 0.15)
            cp2 = pine.read32(ADDR_CPLAYER_PTR)
            if cp2 and pine.read32(cp2 + 0x534) in (0, 1, 2):
                break
        tap("F4", 0.12, 0.3)
        time.sleep(2.0)
        cur_as = pine.read32(cg + 0xEC)
        print(f"  [ARENA BATTLE] cur_area_scene=0x{cur_as:08X}")
        grab("10_arena_hud_t1.png")
        time.sleep(2.5)
        grab("11_arena_hud_t2_countdown.png")
        print("[PASS] Live PCSX2 Pass 2 completed.")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


if __name__ == "__main__":
    main()
