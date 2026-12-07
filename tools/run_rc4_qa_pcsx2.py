#!/usr/bin/env python3
"""
Phase 8 — Live PCSX2 Verification of MUSASHI_RC4.iso on DISPLAY=:102.
Captures:
  - Options & Controls (verifying sharpened أ/إ hamzas live at font_size=14/16!)
  - New Game -> Animated Loading Screen -> Full Opening Prologue sequence (catching
    SY2100.CTD:0000..0009 including exact Screenshot 1 scene 0007: الرجل: الأميرة ميسيلا، أنتِ تسيئين فهمنا تماماً.!)
  - Progressive reveal states (start / mid / complete).
"""
import os, subprocess, time
from pathlib import Path

OUT = Path("/work/reports/RC4_QA_SCREENSHOTS")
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
    # Open Main Menu
    key("Return", 0.15, 2.2)
    grab("rc4_01_main_menu.png")

    # Options -> capture sharpened إ/أ hamzas (إيقاف، أحادي، استعادة الإعدادات الأصلية)
    key("Down", 0.12, 0.5)
    key("Down", 0.12, 0.5)
    key("z", 0.15, 1.8)
    grab("rc4_02_options_hamza.png")

    # Controls -> capture sharpened أ/إ hamzas (أزرار، إغلاق، إلغاء، إطلاق)
    key("Down", 0.12, 0.5)
    key("z", 0.15, 1.5)
    grab("rc4_03_controls_hamza.png")

    # Back out to Main Menu (Triangle 'i' x2)
    key("i", 0.15, 1.0)
    key("i", 0.15, 1.2)
    # Up x2 -> New Game -> Cross 'z'
    key("Up", 0.12, 0.4)
    key("Up", 0.12, 0.4)
    key("z", 0.15, 0.4)
    for i in range(4):
        grab(f"rc4_04_loading_{i}.png")
        time.sleep(0.55)

    # Burst capture Opening Prologue cutscene (t=15s..58s) to capture Guard, Princess,
    # Man 0005, Princess 0006, and EXACT Screenshot 1 scene 0007 (الرجل: الأميرة ميسيلا، أنتِ تسيئين فهمنا تماماً.)!
    time.sleep(13.0)
    for idx in range(22):
        grab(f"rc4_05_prologue_{idx:02d}.png")
        time.sleep(2.0)
finally:
    pcsx2.terminate()
    try:
        pcsx2.wait(timeout=5)
    except Exception:
        pcsx2.kill()
    xvfb.terminate()
    print("[DONE] RC4 Live PCSX2 Verification complete.")
