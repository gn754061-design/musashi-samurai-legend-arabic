#!/usr/bin/env python3
"""
Phase 1 + Phase 6 — Live 3D Gameplay Camera Verification via New Game -> Skip Cutscene -> Master Mew 3D Arena!
Tests BOTH:
  1. /work/MUSASHI_RC4.iso (Original Camera)
  2. /work/MUSASHI_AR_MODERN_CAMERA_TEST.iso (Modern Camera)
Identical standard DualShock 2 config (InvertL=0, InvertR=0):
  RUp=T, RDown=G, RLeft=F, RRight=H, LUp=W.
"""
import os, subprocess, time
from pathlib import Path

BASE_OUT = Path("/work/reports/CAMERA_QA_EVIDENCE")
ENV = dict(os.environ, DISPLAY=":102")

def run(cmd):
    subprocess.run(cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def key(k, hold=0.14, wait=0.7):
    run(["xdotool", "keydown", k])
    time.sleep(hold)
    run(["xdotool", "keyup", k])
    time.sleep(wait)

def test_iso(iso_path: str, tag: str):
    out = BASE_OUT / tag
    out.mkdir(parents=True, exist_ok=True)
    def grab(name):
        run(["import", "-window", "root", str(out / name)])
        print(f"[{tag}] CAPTURED {name}")

    subprocess.run(["pkill", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    pcsx2 = subprocess.Popen(
        ["pcsx2", "-datapath", "/work/pcsx2_canary_config", "-fastboot", iso_path],
        env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    try:
        # Boot to Title Screen
        time.sleep(10)
        for _ in range(3):
            key("Return", 0.15, 2.4)
        time.sleep(3.5)
        # Main Menu -> New Game (already highlighted) -> Cross (z)
        key("Return", 0.15, 2.0)
        key("z", 0.15, 5.5)
        # Skip opening cutscene (Start = Return -> Wait -> Start = Return) to enter 3D Master Mew Courtyard!
        for _ in range(5):
            key("Return", 0.15, 1.8)
            key("z", 0.15, 1.0)
        time.sleep(4.0)
        # Advance initial Master Mew dialogue bubbles (z) until free 3D control!
        for _ in range(6):
            key("z", 0.15, 1.0)
        time.sleep(1.5)
        grab("01_3d_neutral.png")

        # 1. Right Stick UP (T)
        run(["xdotool", "keydown", "t"]); time.sleep(0.75); run(["xdotool", "keyup", "t"]); time.sleep(0.3)
        grab("02_after_RUp_T.png")

        # 2. Right Stick DOWN (G)
        run(["xdotool", "keydown", "g"]); time.sleep(1.4); run(["xdotool", "keyup", "g"]); time.sleep(0.3)
        grab("03_after_RDown_G.png")

        # Level out (T 0.7s) then 3. Right Stick LEFT (F)
        run(["xdotool", "keydown", "t"]); time.sleep(0.7); run(["xdotool", "keyup", "t"]); time.sleep(0.3)
        grab("04_before_RLeft_F.png")
        run(["xdotool", "keydown", "f"]); time.sleep(0.75); run(["xdotool", "keyup", "f"]); time.sleep(0.3)
        grab("05_after_RLeft_F.png")

        # 4. Right Stick RIGHT (H)
        run(["xdotool", "keydown", "h"]); time.sleep(1.4); run(["xdotool", "keyup", "h"]); time.sleep(0.3)
        grab("06_after_RRight_H.png")

        # 5. Left Stick UP (W) regression check (character walks forward!)
        run(["xdotool", "keydown", "w"]); time.sleep(0.7); run(["xdotool", "keyup", "w"]); time.sleep(0.3)
        grab("07_after_LStick_W.png")
    finally:
        pcsx2.terminate()
        try:
            pcsx2.wait(timeout=5)
        except Exception:
            pcsx2.kill()
        xvfb.terminate()
        time.sleep(1.0)

test_iso("/work/MUSASHI_RC4.iso", "live_3d_orig")
test_iso("/work/MUSASHI_AR_MODERN_CAMERA_TEST.iso", "live_3d_modern")
print("[DONE] Live 3D Arena Camera Comparison complete!")
