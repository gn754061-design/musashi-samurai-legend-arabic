#!/usr/bin/env python3
"""Live PCSX2 QA for V3.1 PS3-Compat ISO (g_sprint_active relocated to 0x003D09C0)."""
import os, sys, time, struct
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import launch_pcsx2, shutdown_pcsx2, tap, xdo
from qa.regression.run_regression_suite import boot_to_playable, warp_scene_via_retake, ADDR_CGAME_PTR
from tools.musashi_memory_monitor import sample_memory, validate_heap_integrity_live

V3_1_ISO = "/work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3_1_PS3_COMPAT.iso"
ADDR_CPLAYER_PTR = 0x002DC380
ADDR_G_SPRINT_NEW = 0x003D09C0
ADDR_G_SPRINT_OLD = 0x003AB5F0

def rf32(pine, addr):
    return struct.unpack("<f", struct.pack("<I", pine.read32(addr)))[0]

def main():
    xvfb, pcsx2, pine = launch_pcsx2(V3_1_ISO)
    try:
        cp = boot_to_playable(pine)
        print(f"[1/4] Playable! CPlayer=0x{cp:08X}", flush=True)
        assert pine.read32(ADDR_G_SPRINT_NEW) == 0, "Expected g_sprint_active == 0 at boot"
        assert pine.read32(ADDR_G_SPRINT_OLD) == 0, "Old address 0x003AB5F0 must remain 0"

        # Toggle L3 ON while running backward ('s') in open space!
        xdo(["keydown", "s"]); time.sleep(0.4)
        spd0 = rf32(pine, cp + 0x120)
        tap("2", 0.14, 0.15)
        time.sleep(0.3)
        g_on = pine.read32(ADDR_G_SPRINT_NEW)
        g_old = pine.read32(ADDR_G_SPRINT_OLD)
        spd1 = rf32(pine, cp + 0x120)
        anim1 = rf32(pine, cp + 0x1E0)
        print(f"[2/4] Sprint ON test: g_new={g_on} g_old={g_old} spd={spd0:.1f}->{spd1:.1f} anim={anim1:.2f}", flush=True)
        xdo(["keyup", "s"]); time.sleep(0.3)
        assert g_on == 1, f"Expected g_sprint_active==1, got {g_on}"
        assert g_old == 0, f"Old 0x003AB5F0 was written! {g_old}"
        assert abs(spd1 - spd0 * 1.5) < 0.5 and abs(anim1 - 1.5) < 0.05, f"Unexpected sprint spd={spd1} anim={anim1}"

        # Warp to Musashi's Room (A0S103) via Modern Respawn retake -> verifies Hook 2 clears 0x003D09C0!
        ok, dt, mem = warp_scene_via_retake(pine, 0x00000067, timeout_s=25.0)
        g_after = pine.read32(ADDR_G_SPRINT_NEW)
        h = validate_heap_integrity_live(pine)
        print(f"[3/4] A0S103 retake: ok={ok} dt={dt}s g_after_retake={g_after} heap_end={mem['heap_end']} heap_errs={h['error_count']}", flush=True)
        assert ok and g_after == 0 and mem["heap_end"] == "0x01FC0000" and h["error_count"] == 0

        # Area 3 Scene 7 check
        ok3, dt3, mem3 = warp_scene_via_retake(pine, 0x00030007, timeout_s=30.0)
        h3 = validate_heap_integrity_live(pine)
        print(f"[4/4] Area 3/7: ok={ok3} dt={dt3}s heap_end={mem3['heap_end']} heap_errs={h3['error_count']}", flush=True)
        assert ok3 and mem3["heap_end"] == "0x01FC0000" and h3["error_count"] == 0
        print("[PASS] ALL V3.1 PS3-COMPAT LIVE CHECKS PASSED!", flush=True)
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)

if __name__ == "__main__":
    main()
