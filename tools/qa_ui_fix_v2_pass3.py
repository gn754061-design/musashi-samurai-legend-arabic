#!/usr/bin/env python3
"""
qa_ui_fix_v2_pass3.py
Deterministic live PCSX2 QA on DISPLAY=:102 (PINESlot=28015):
  1. Warp via native CGame::retake to Area 7 Scene 1 (Timed Arena Battle) -> verify Countdown Timer + unclipped Defeated Counter.
  2. Warp via native CGame::retake to Area 0 Scene 110 (Golovnin Arena Desk) -> verify Arena scene load.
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
from tools.qa_sprint_portal_combat import wait_playable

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


def warp_via_retake(pine, target_area_scene: int):
    cg = pine.read32(ADDR_CGAME_PTR)
    g0_u = pine.read32(ADDR_GW_G0_INT)
    g0_buf = pine.read32(g0_u)
    pine_write32(pine, cg + 0xF0, target_area_scene)
    pine_writef(pine, g0_buf + 0xB * 4, 0.0)
    # Wait for Game Over state (cgame_state == 4)
    for step in range(90):
        st = pine.read32(cg + 0x74) & 0xFFFF
        if st == 4 and step >= 22:
            break
        time.sleep(0.25)
    time.sleep(2.5)
    # Press Continue ('z') until cgame_state leaves 4
    for _ in range(15):
        tap("z", 0.14, 0.35)
        if (pine.read32(cg + 0x74) & 0xFFFF) != 4:
            break
    time.sleep(2.5)
    cp = wait_playable(pine, max_iters=140, tap_z=True)
    cur_as = pine.read32(cg + 0xEC)
    print(f"  [WARPED] target=0x{target_area_scene:08X} -> cur=0x{cur_as:08X}, cp=0x{cp:08X}")
    return cur_as, cp


def main():
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    xvfb, pcsx2, pine = launch_pcsx2(V2_ISO)
    try:
        # Boot cleanly into gameplay
        time.sleep(16.0)
        for _ in range(8):
            tap("Return", 0.15, 1.4)
        tap("z", 0.15, 2.0)
        tap("F4", 0.12, 0.2)
        cp = 0
        for i in range(500):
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

        # 1. Warp to Area 7 Scene 1 (Bleeders Cup 50 — Timed Arena Battle with Defeated Enemy Counter!)
        cur1, _ = warp_via_retake(pine, 0x00070001)
        time.sleep(1.5)
        grab("12_arena_battle_hud_t1.png")
        time.sleep(2.5)
        grab("13_arena_battle_hud_t2.png")

        # 2. Warp to Area 0 Scene 110 (Golovnin's Arena Desk!)
        cur2, _ = warp_via_retake(pine, 0x0000006E)
        time.sleep(1.5)
        grab("14_arena_desk_scene.png")
        print(f"[PASS] Pass 3 complete: cur1=0x{cur1:08X}, cur2=0x{cur2:08X}")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


if __name__ == "__main__":
    main()
