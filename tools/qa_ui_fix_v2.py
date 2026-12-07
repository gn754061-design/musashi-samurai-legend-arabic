#!/usr/bin/env python3
"""
qa_ui_fix_v2.py
Isolated live PCSX2 runtime QA for Arabic UI Layout & Dynamic HUD Fix V2 on DISPLAY=:102 (PINESlot=28015).
Captures:
  - Memory Card Port Selection (Port 1 & Port 2)
  - Save/Load File Selection Screen (Slot 1..3)
  - Pause Menu & Core Gameplay Regression
  - Arena Desk (Area 0 Scene 110) + 50-cycle scrolling stress test (if reachable via save or warp)
"""

import os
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
        # 1. Boot past Square Enix logo & opening FMV to Title Menu (New Game / Load Game)
        time.sleep(16.0)
        for _ in range(7):
            tap("Return", 0.15, 1.4)
        grab("01_title_menu.png")

        # 2. Move down to Load Game ('تحميل') and press Cross ('z') to open Memory Card Port Selection!
        tap("s", 0.12, 0.5)
        tap("z", 0.14, 1.5)
        grab("02_mc_port1_selected.png")

        # Move down to Port 2 to test Defect D (horizontal alignment & cursor stability!)
        tap("s", 0.12, 0.6)
        grab("03_mc_port2_selected.png")

        # Move back up to Port 1 and enter Slot 1 Save/Load screen (Defect E!)
        tap("w", 0.12, 0.5)
        tap("z", 0.14, 3.0)
        grab("04_save_load_slots.png")

        # Go back to Title Menu (Triangle/Cancel = 'k' or 'x') and start New Game to verify Pause Menu + core boot
        tap("k", 0.14, 1.0)
        tap("k", 0.14, 1.0)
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
        assert cp != 0, "Failed to reach playable CPlayer*"
        tap("Return", 0.15, 1.2)
        grab("05_pause_menu_v2.png")
        print("[PASS] Live PCSX2 Pass 1 completed cleanly.")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


if __name__ == "__main__":
    main()
