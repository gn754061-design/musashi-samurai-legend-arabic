#!/usr/bin/env python3
"""
Phase 8 — Live PCSX2 Full-Frame Gameplay QA Capture for MUSASHI_RC3.iso on DISPLAY=:102.
Uses Xvfb 1024x768 + PCSX2 native F8 GS framebuffer snapshots for 100% uncropped native PS2 frames.
Never touches the paused debugger session on DISPLAY=:101!
"""
import os, shutil, subprocess, time
from pathlib import Path

OUT = Path("/work/reports/RC3_RUNTIME_SCREENSHOTS")
OUT.mkdir(parents=True, exist_ok=True)
SNAPS = Path("/work/pcsx2_canary_config/snaps")
SNAPS.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

def run(cmd):
    subprocess.run(cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def clear_snaps():
    for f in SNAPS.glob("*.png"):
        f.unlink()

def grab_f8(name):
    before = set(SNAPS.glob("*.png"))
    run(["xdotool", "key", "F8"])
    for _ in range(15):
        time.sleep(0.12)
        after = set(SNAPS.glob("*.png")) - before
        if after:
            src = sorted(after)[-1]
            shutil.copy2(src, OUT / name)
            print(f"[CAPTURED F8] {name} ({src.stat().st_size}B)")
            return
    # Fallback to full window import
    run(["import", "-window", "root", str(OUT / name)])
    print(f"[CAPTURED ROOT] {name}")

def key(k, hold=0.14, wait=0.8):
    run(["xdotool", "keydown", k])
    time.sleep(hold)
    run(["xdotool", "keyup", k])
    time.sleep(wait)

clear_snaps()
subprocess.run(["pkill", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.5)
xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)

pcsx2 = subprocess.Popen(
    ["pcsx2", "-datapath", "/work/pcsx2_canary_config", "-fastboot", "/work/MUSASHI_RC3.iso"],
    env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)

try:
    time.sleep(10)
    for _ in range(3):
        key("Return", 0.15, 2.5)
    time.sleep(3.5)
    grab_f8("rc3_01_press_start.png")

    # Open Main Menu
    key("Return", 0.15, 2.5)
    grab_f8("rc3_02_main_menu.png")

    # Options Menu (Down x2 -> z)
    key("Down", 0.12, 0.5)
    key("Down", 0.12, 0.5)
    key("z", 0.15, 1.8)
    grab_f8("rc3_03_options_autoskill.png")

    # Scroll to Controls (Down x1 -> z)
    key("Down", 0.12, 0.5)
    key("z", 0.15, 1.5)
    grab_f8("rc3_04_controls_menu.png")

    # Back to Main Menu (Triangle 'i' x2)
    key("i", 0.15, 1.0)
    key("i", 0.15, 1.2)

    # New Game (Up x2 -> z) to capture refined RC3 Loading Screen + Opening Prologue Dialogue!
    key("Up", 0.12, 0.4)
    key("Up", 0.12, 0.4)
    key("z", 0.15, 0.6)
    for i in range(5):
        grab_f8(f"rc3_05_loading_{i}.png")
        time.sleep(0.55)

    # Wait for Prologue Opening Cutscene (Guard + Princess + Man)
    time.sleep(11.5)
    grab_f8("rc3_06_prologue_guard.png")
    time.sleep(4.0)
    grab_f8("rc3_07_prologue_princess.png")
    time.sleep(6.0)
    grab_f8("rc3_08_prologue_man_anti.png")
    time.sleep(5.5)
    grab_f8("rc3_09_prologue_mycella_reply.png")
finally:
    pcsx2.terminate()
    try:
        pcsx2.wait(timeout=5)
    except Exception:
        pcsx2.kill()
    xvfb.terminate()
    print("[DONE] RC3 Full-Frame Capture Pass 1 complete.")
