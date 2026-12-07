#!/usr/bin/env python3
"""
Phase 8 Pass 2 — Direct New Game capture on MUSASHI_RC3.iso:
  1. Press Start -> Main Menu (already on New Game!)
  2. Press Cross ('z') -> Immediate New Game -> Capture RC3 animated Loading Screen (جارٍ التحميل...)
  3. Capture Opening Prologue Dialogue (Guard, Princess, Man 'أنتِ' fix!)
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

subprocess.run(["pkill", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.5)
xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)

pcsx2 = subprocess.Popen(
    ["pcsx2", "-datapath", "/work/pcsx2_canary_config", "-fastboot", "/work/MUSASHI_RC3.iso"],
    env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)

try:
    # Fast-forward past logos to Title Screen
    time.sleep(10)
    for _ in range(3):
        key("Return", 0.15, 2.5)
    time.sleep(3.5)
    grab("rc3_title.png")

    # Open Main Menu (cursor defaults to لعبة جديدة!)
    key("Return", 0.15, 2.5)
    grab("rc3_main_menu.png")

    # Press Cross ('z') on لعبة جديدة -> burst capture RC3 animated loading screen!
    key("z", 0.15, 0.3)
    for i in range(6):
        grab(f"rc3_loading_{i}.png")
        time.sleep(0.55)

    # Wait for Prologue Opening Cutscene dialogue!
    time.sleep(12.0)
    grab("rc3_prologue_1_guard.png")
    time.sleep(3.8)
    grab("rc3_prologue_2_princess.png")
    time.sleep(5.5)
    grab("rc3_prologue_3_man_anti.png")
    time.sleep(5.0)
    grab("rc3_prologue_4_mycella.png")
finally:
    pcsx2.terminate()
    try:
        pcsx2.wait(timeout=5)
    except Exception:
        pcsx2.kill()
    xvfb.terminate()
    print("[DONE] RC3 Pass 2 complete.")
