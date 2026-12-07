#!/usr/bin/env python3
"""
Phase 1 + Phase 6 — Live 3D Gameplay Camera Verification on BOTH:
  1. /work/MUSASHI_RC4.iso (Original Retail Camera)
  2. /work/MUSASHI_AR_MODERN_CAMERA_TEST.iso (Modern Camera)
Loads the exact same Antheum 3D Memory Card save in both ISOs using identical
standard DualShock 2 config (InvertL=0, InvertR=0), then tests:
  - Neutral
  - RUp (T), RDown (G), RLeft (F), RRight (H)
  - Left Stick forward walk (W) regression check
"""
import os, subprocess, time
from pathlib import Path

BASE_OUT = Path("/work/reports/CAMERA_QA_EVIDENCE")
ENV = dict(os.environ, DISPLAY=":102")

def run(cmd):
    subprocess.run(cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def key(k, hold=0.14, wait=0.8):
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
        # Main Menu -> Down to Continue (متابعة) -> Cross (z)
        key("Return", 0.15, 2.0)
        key("Down", 0.12, 0.5)
        key("z", 0.15, 2.2)
        # Memory Card Slot 1 -> press Circle (l) AND Cross (z) to confirm slot + save file + Yes!
        # Note: in NTSC-U Musashi, Cross (z) confirms! Let's press z with clean waits for MC read!
        key("z", 0.15, 3.0)
        grab("00_mc_after_slot1.png")
        key("z", 0.15, 1.5)
        key("z", 0.15, 1.5)
        # Also try Left + z in case Yes/No defaults to No!
        key("Left", 0.12, 0.4)
        key("z", 0.15, 5.5)
        grab("01_3d_neutral.png")

        # Test RUp (T)
        run(["xdotool", "keydown", "t"]); time.sleep(0.75); run(["xdotool", "keyup", "t"]); time.sleep(0.3)
        grab("02_after_RUp_T.png")

        # Test RDown (G) for 1.5s (past neutral to clearly look opposite!)
        run(["xdotool", "keydown", "g"]); time.sleep(1.4); run(["xdotool", "keyup", "g"]); time.sleep(0.3)
        grab("03_after_RDown_G.png")

        # Return to level (T 0.7s) then test RLeft (F)
        run(["xdotool", "keydown", "t"]); time.sleep(0.7); run(["xdotool", "keyup", "t"]); time.sleep(0.3)
        grab("04_before_RLeft_F.png")
        run(["xdotool", "keydown", "f"]); time.sleep(0.75); run(["xdotool", "keyup", "f"]); time.sleep(0.3)
        grab("05_after_RLeft_F.png")

        # Test RRight (H) for 1.5s
        run(["xdotool", "keydown", "h"]); time.sleep(1.4); run(["xdotool", "keyup", "h"]); time.sleep(0.3)
        grab("06_after_RRight_H.png")

        # Test Left Stick walk forward (W) to verify character movement unchanged!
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

test_iso("/work/MUSASHI_RC4.iso", "live_orig_camera")
test_iso("/work/MUSASHI_AR_MODERN_CAMERA_TEST.iso", "live_modern_camera")
print("[DONE] Live 3D Camera Comparison (Original vs Modern) complete!")
