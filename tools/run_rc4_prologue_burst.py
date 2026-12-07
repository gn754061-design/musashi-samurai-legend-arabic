#!/usr/bin/env python3
"""
Direct New Game Prologue Capture on MUSASHI_RC4.iso to capture EXACT Screenshot 1 scene
(SY2100.CTD:ct210000.ctd:0007: الرجل: الأميرة ميسيلا، أنتِ تسيئين فهمنا تماماً.) + 0005 + 0006!
"""
import os, subprocess, time
from pathlib import Path

OUT = Path("/work/reports/RC4_QA_SCREENSHOTS/prologue_burst")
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
    ["pcsx2", "-datapath", "/work/pcsx2_canary_config", "-fastboot", "/work/MUSASHI_RC4.iso"],
    env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)

try:
    time.sleep(10)
    for _ in range(3):
        key("Return", 0.15, 2.5)
    time.sleep(3.5)
    # Main Menu -> cursor is directly on لعبة جديدة -> press z!
    key("Return", 0.15, 2.2)
    key("z", 0.15, 0.5)
    # Wait 16s for loading + opening camera pan to Princess Mycella, then capture every 2.2s for 36s!
    time.sleep(16.0)
    for idx in range(18):
        grab(f"p_{idx:02d}.png")
        time.sleep(2.2)
finally:
    pcsx2.terminate()
    try:
        pcsx2.wait(timeout=5)
    except Exception:
        pcsx2.kill()
    xvfb.terminate()
    print("[DONE] RC4 Direct Prologue Burst complete.")
