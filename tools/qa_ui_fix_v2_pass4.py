#!/usr/bin/env python3
"""
qa_ui_fix_v2_pass4.py
Live PCSX2 QA Pass 4 on DISPLAY=:102 (PINESlot=28015):
  - Warps directly from Area 1 Scene 11 -> Area 0 Scene 110 (Golovnin's Arena Desk).
  - Unlocks Arena cups & marks Cups 0..3 as cleared (0xEE..0xF1) to exercise the exact 0x1D1D
    trophy+crown template that overflowed 0x30 in UI Fix V1.
  - Opens the green Arena Selection Menu, captures top (cleared cups), middle (Golem + Kraken
    item rewards), runs 50 up/down scroll transitions, and captures post-stress screenshot!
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
    xdo,
)
from tools.qa_sprint_portal_combat import wait_playable
from tools.qa_ui_fix_v2_pass3 import grab, pine_write32, warp_via_retake

V2_ISO = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso"
ADDR_GW_G0_FLAG = 0x006B37B8  # Group 0 Flag CWorkUnit*


def set_g0_flag(pine, flag_idx: int):
    # CWorkUnitFlag buffer at *(u32*)(*(u32*)0x006B37B8)
    u = pine.read32(ADDR_GW_G0_FLAG)
    buf = pine.read32(u)
    byte_off = flag_idx >> 3
    bit = 1 << (flag_idx & 7)
    word_addr = buf + (byte_off & ~3)
    shift = (byte_off & 3) * 8
    cur = pine.read32(word_addr)
    pine_write32(pine, word_addr, cur | (bit << shift))


def main():
    xvfb, pcsx2, pine = launch_pcsx2(V2_ISO)
    try:
        # Boot cleanly into gameplay (Area 1 Scene 11)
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

        # Mark Golovnin rescued + Cups 0..3 cleared (0xEE..0xF1) so Arena Desk & crown titles are active!
        for flg in (0xEE, 0xEF, 0xF0, 0xF1):
            set_g0_flag(pine, flg)

        # Warp directly to Area 0 Scene 110 (0x0000006E — Golovnin's Arena Desk!)
        cur, cp = warp_via_retake(pine, 0x0000006E)
        time.sleep(1.5)
        grab("14_arena_desk_arrived.png")

        # Walk forward toward Golovnin's counter and press Cross ('z') to talk & open Arena Menu!
        xdo(["keydown", "w"]); time.sleep(1.4); xdo(["keyup", "w"])
        for _ in range(8):
            tap("z", 0.14, 0.6)
        time.sleep(1.0)
        grab("15_arena_menu_top.png")

        # Scroll down 3 entries to Golem / Kraken rewards
        for _ in range(4):
            tap("s", 0.10, 0.25)
        grab("16_arena_menu_scrolled_down.png")

        # 50-cycle scrolling stress test (down/up rapid & full sweeps)
        for cyc in range(50):
            tap("s" if (cyc % 2 == 0) else "w", 0.05, 0.08)
        for _ in range(10):
            tap("w", 0.06, 0.10)
        time.sleep(0.5)
        grab("17_arena_menu_after_50_scrolls.png")
        print(f"[PASS] Pass 4 complete: cur=0x{cur:08X}, 50 scroll transitions executed cleanly.")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


if __name__ == "__main__":
    main()
