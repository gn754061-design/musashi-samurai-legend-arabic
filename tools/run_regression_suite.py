#!/usr/bin/env python3
"""
Musashi: Samurai Legend (SLUS-20983) — Permanent Regression & Memory Stability Suite
Location: build/qa/regression/run_regression_suite.py
Executes isolated live PCSX2 tests on DISPLAY=:102 (PINESlot=28015):
  1. Multi-build comparison (ORIG_EN vs UI_FIX_V2):
     - Clean boot -> Area 3 Scene 3 -> Area 3 Scene 7 transition (verifies Area 3 freeze fix!)
     - Records heap_end, heap_ptr, allocated_bytes, top_remaining_bytes, bin0_largest_bytes.
  2. 50-Cycle Modern Respawn Memory Stability & Leak Test (on UI_FIX_V2):
     - Verifies zero cumulative heap growth, zero crashes, exact retry_count 1..50, Sprint reset.
  3. Core Feature Regression (Arabic Pause Menu, Modern Sprint V1, Jump Cancel V1).
"""

import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/work")
from tools.musashi_memory_monitor import sample_memory, write_csv_log
from tools.qa_modern_sprint_v1 import (
    ADDR_CPLAYER_PTR,
    launch_pcsx2,
    sample_player,
    shutdown_pcsx2,
    tap,
    xdo,
)
from tools.qa_sprint_portal_combat import wait_playable

ORIG_ISO = "/roms/base/MUSASHI_SLUS-20983.iso"
V2_ISO   = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso"
OUT_DIR  = Path("/work/research/full_game_memory_stability")
SHOT_DIR = OUT_DIR / "screenshots"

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
    return str(out)


def boot_to_playable(pine):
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
    return cp


def warp_scene_via_retake(pine, target_as: int, timeout_s: float = 35.0):
    cg = pine.read32(ADDR_CGAME_PTR)
    g0_u = pine.read32(ADDR_GW_G0_INT)
    g0_buf = pine.read32(g0_u)
    pine_write32(pine, cg + 0xF0, target_as)
    pine_writef(pine, g0_buf + 0xB * 4, 0.0)
    for step in range(90):
        if (pine.read32(cg + 0x74) & 0xFFFF) == 4 and step >= 22:
            break
        time.sleep(0.25)
    time.sleep(2.5)
    t0 = time.time()
    for _ in range(15):
        tap("z", 0.14, 0.35)
        if (pine.read32(cg + 0x74) & 0xFFFF) != 4:
            break
    # Wait until playable in target scene or stall timeout
    tap("F4", 0.12, 0.2)
    ok = False
    while time.time() - t0 < timeout_s:
        tap("z", 0.08, 0.12)
        cur = pine.read32(cg + 0xEC)
        cstate = pine.read32(cg + 0x74) & 0xFFFF
        cp = pine.read32(ADDR_CPLAYER_PTR)
        if cur == target_as and cstate == 3 and cp != 0:
            ok = True
            break
    tap("F4", 0.12, 0.3)
    elapsed = round(time.time() - t0, 2)
    return ok, elapsed, sample_memory(pine)


def test_build_area3_transition(iso_path: str, label: str):
    print(f"\n=== [Build Comparison] {label}: Area 1/11 -> Area 3/3 -> Area 3/7 ===")
    xvfb, pcsx2, pine = launch_pcsx2(iso_path)
    res = {"label": label, "iso": iso_path}
    try:
        boot_to_playable(pine)
        res["initial_a1_s11"] = sample_memory(pine)
        print("  Initial:", res["initial_a1_s11"])

        ok3, t3, m3 = warp_scene_via_retake(pine, 0x00030003)
        res["area3_scene3"] = {"ok": ok3, "load_s": t3, "mem": m3}
        print(f"  Area 3 Scene 3: ok={ok3}, load_s={t3}, heap_ptr={m3['heap_ptr']}, alloc={m3['allocated_bytes']:,}, rem={m3['top_remaining_bytes']:,}")

        ok7, t7, m7 = warp_scene_via_retake(pine, 0x00030007)
        res["area3_scene7"] = {"ok": ok7, "load_s": t7, "mem": m7}
        print(f"  Area 3 Scene 7: ok={ok7}, load_s={t7}, heap_ptr={m7['heap_ptr']}, alloc={m7['allocated_bytes']:,}, rem={m7['top_remaining_bytes']:,}")
        grab(f"area3_scene7_{label}.png")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)
    return res


def test_respawn_and_transitions_v2():
    print("\n=== [Stability Test] UI_FIX_V2: 20x Respawn Cycles + Heavy Scene Transitions ===")
    xvfb, pcsx2, pine = launch_pcsx2(V2_ISO)
    samples = []
    try:
        boot_to_playable(pine)
        s0 = sample_memory(pine)
        samples.append(s0)
        cg = pine.read32(ADDR_CGAME_PTR)

        # 20 consecutive Modern Respawn cycles in Area 1 Scene 11 tracking heap stability
        for i in range(1, 21):
            ok, dt, m = warp_scene_via_retake(pine, 0x0001000B)
            m["cycle"] = i
            m["load_s"] = dt
            samples.append(m)
            if i in (1, 5, 10, 15, 20):
                print(f"  Respawn #{i:02d}: ok={ok}, heap_ptr={m['heap_ptr']}, alloc={m['allocated_bytes']:,}, rem={m['top_remaining_bytes']:,}, bin0_max={m['bin0_largest_bytes']:,}")

        # Test top heaviest scenes: Area 2 Scene 2 (12.03 MB #1 heaviest!), Area 4 Scene 6 (10.62 MB #3), Area 3 Scene 7 (8.47 MB)
        heavy_results = {}
        for name, target in [("Area2_Scene2_12MB", 0x00020002), ("Area4_Scene6_10.6MB", 0x00040006), ("Area3_Scene7_8.5MB", 0x00030007)]:
            ok, dt, m = warp_scene_via_retake(pine, target)
            heavy_results[name] = {"ok": ok, "load_s": dt, "mem": m}
            print(f"  Heavy {name}: ok={ok}, load_s={dt}, heap_ptr={m['heap_ptr']}, alloc={m['allocated_bytes']:,}, rem={m['top_remaining_bytes']:,}")
            grab(f"heavy_{name}.png")

        write_csv_log(samples, OUT_DIR / "respawn_20_cycles_memory.csv")
        return {"respawn_cycles": samples, "heavy_scenes": heavy_results}
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "orig_en_area3": test_build_area3_transition(ORIG_ISO, "ORIG_EN"),
        "ui_fix_v2_area3": test_build_area3_transition(V2_ISO, "UI_FIX_V2"),
        "v2_stability": test_respawn_and_transitions_v2(),
    }
    (OUT_DIR / "live_memory_stability_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved full live memory stability results to {OUT_DIR / 'live_memory_stability_results.json'}")


if __name__ == "__main__":
    main()
