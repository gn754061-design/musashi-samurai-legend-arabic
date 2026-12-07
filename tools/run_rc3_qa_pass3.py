#!/usr/bin/env python3
"""
Phase 8 Pass 3 + Phase 9 Baseline:
  Part A: MUSASHI_RC3.iso -> Continue (متابعة) -> Load Existing Save -> Live 3D Antheum + In-Game Arabic Pause Menu!
  Part B: Original Retail ISO -> Main Menu + Animated NOW LOADING screen for authentic 3-way visual comparisons!
"""
import os, subprocess, time
from pathlib import Path

OUT = Path("/work/reports/RC3_RUNTIME_SCREENSHOTS")
OUT.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

def run(cmd):
    subprocess.run(cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def grab(name):
    run(["import", "-window", "root", str(OUT / name)])
    print(f"[CAPTURED] {name}")

def key(k, hold=0.14, wait=0.8):
    run(["xdotool", "keydown", k])
    time.sleep(hold)
    run(["xdotool", "keyup", k])
    time.sleep(wait)

def run_session(iso_path, fn):
    subprocess.run(["pkill", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    pcsx2 = subprocess.Popen(
        ["pcsx2", "-datapath", "/work/pcsx2_canary_config", "-fastboot", iso_path],
        env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    try:
        fn()
    finally:
        pcsx2.terminate()
        try:
            pcsx2.wait(timeout=5)
        except Exception:
            pcsx2.kill()
        xvfb.terminate()
        time.sleep(1.0)

def part_a_rc3_save_and_pause():
    time.sleep(10)
    for _ in range(3):
        key("Return", 0.15, 2.5)
    time.sleep(3.5)
    # Open Main Menu
    key("Return", 0.15, 2.2)
    # Move Down to Continue (متابعة) and press Cross ('z')
    key("Down", 0.12, 0.5)
    key("z", 0.15, 2.5)
    grab("rc3_memcard_select.png")
    # Confirm save slot load (z -> z)
    key("z", 0.15, 1.5)
    key("z", 0.15, 5.0)
    grab("rc3_loaded_antheum_3d.png")
    # Press Start ('Return') to open In-Game Pause Menu!
    key("Return", 0.15, 2.0)
    grab("rc3_ingame_pause_menu.png")

def part_b_orig_english():
    time.sleep(10)
    for _ in range(3):
        key("Return", 0.15, 2.5)
    time.sleep(3.5)
    key("Return", 0.15, 2.2)
    grab("orig_en_main_menu.png")
    key("z", 0.15, 0.3)
    for i in range(4):
        grab(f"orig_en_loading_{i}.png")
        time.sleep(0.55)

run_session("/work/MUSASHI_RC3.iso", part_a_rc3_save_and_pause)
run_session("/roms/base/MUSASHI_SLUS-20983.iso", part_b_orig_english)
print("[DONE] Pass 3 (Save/Load + Pause Menu + Original EN baseline) complete.")
