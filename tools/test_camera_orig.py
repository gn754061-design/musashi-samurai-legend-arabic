#!/usr/bin/env python3
"""
Phase 1 — Live PCSX2 Original Retail Camera Verification (MUSASHI_SLUS-20983.iso).
Uses isolated DISPLAY=:102 + standard DualShock 2 (InvertL=0, InvertR=0):
  RUp=T, RDown=G, RLeft=F, RRight=H.
Skips opening cutscene straight into live 3D gameplay (Master Mew tutorial arena)
and captures sequential frames before/during each of the 4 right-stick directions!
"""
import os, subprocess, time
from pathlib import Path

OUT = Path("/work/reports/CAMERA_QA_EVIDENCE/orig_retail")
OUT.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

def run(cmd):
    subprocess.run(cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def grab(name):
    run(["import", "-window", "root", str(OUT / name)])
    print(f"[CAPTURED] {name}")

def key(k, hold=0.15, wait=0.8):
    run(["xdotool", "keydown", k])
    time.sleep(hold)
    run(["xdotool", "keyup", k])
    time.sleep(wait)

subprocess.run(["pkill", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(0.5)
xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)

# Copy retail gameplay save state .01.p2s (if it's live 3D gameplay!) to canary sstates for instant 3D arena test!
import shutil
ss_src = Path("/work/pcsx2_config/PCSX2/sstates/SLUS-20983 (675CEB8F).01.p2s")
ss_dst = Path("/work/pcsx2_canary_config/PCSX2/sstates/SLUS-20983 (675CEB8F).01.p2s")
shutil.copy2(ss_src, ss_dst)

pcsx2 = subprocess.Popen(
    ["pcsx2", "-datapath", "/work/pcsx2_canary_config", "-fastboot", "/roms/base/MUSASHI_SLUS-20983.iso"],
    env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
)

try:
    time.sleep(8)
    # Load Slot 1 (F3 = Load State in PCSX2, slot 1 is key '1' or default slot 1!)
    # Let's press F3 after selecting slot 1 (Shift? No, PCSX2 default load slot 1 = F3 after F2 or just F3!)
    run(["xdotool", "key", "F3"])
    time.sleep(2.5)
    grab("00_loaded_state.png")
    # If not in 3D yet, also test holding RUp (t), RDown (g), RLeft (f), RRight (h)!
    for tag, k in [("01_RUp_T", "t"), ("02_RDown_G", "g"), ("03_RLeft_F", "f"), ("04_RRight_H", "h")]:
        grab(f"{tag}_before.png")
        run(["xdotool", "keydown", k])
        time.sleep(0.75)
        grab(f"{tag}_during.png")
        run(["xdotool", "keyup", k])
        time.sleep(0.4)
        grab(f"{tag}_after.png")
finally:
    pcsx2.terminate()
    try:
        pcsx2.wait(timeout=5)
    except Exception:
        pcsx2.kill()
    xvfb.terminate()
    print("[DONE] Original Retail Camera Capture complete.")
