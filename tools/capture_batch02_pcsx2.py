#!/usr/bin/env python3
"""
Isolated PCSX2 live verification runner for MUSASHI_BATCH02.iso.
Uses DISPLAY=:102 and /work/pcsx2_canary_config (NEVER touches paused PCSX2 on :101).
Captures real in-game screenshots into /work/reports/BATCH02_SCREENSHOTS/:
  1. batch02_controls_menu.png — Options -> Controls (verifying ct10000.ctd 90..94)
  2. batch02_dialogue_guard.png — Opening cutscene Guard (proving newly LZ84-compressed SY2100.CTD loads natively!)
  3. batch02_dialogue_princess.png — Opening cutscene Princess
"""

import os
import signal
import subprocess
import time
from pathlib import Path
from PIL import Image

ISO_PATH = "/work/MUSASHI_BATCH02.iso"
OUT_DIR = Path("/work/reports/BATCH02_SCREENSHOTS")
DISPLAY = ":102"
DATAPATH = "/work/pcsx2_canary_config"


def run_xdo(args):
    env = os.environ.copy()
    env["DISPLAY"] = DISPLAY
    subprocess.run(["xdotool"] + args, env=env, check=False)


def press_key(key: str, hold: float = 0.15):
    run_xdo(["keydown", key])
    time.sleep(hold)
    run_xdo(["keyup", key])


def capture(out_path: Path):
    env = os.environ.copy()
    env["DISPLAY"] = DISPLAY
    tmp = out_path.with_suffix(".full.png")
    subprocess.run(["import", "-window", "root", str(tmp)], env=env, check=True)
    im = Image.open(tmp).convert("RGB")
    w, h = im.size
    content = im.crop((0, 26, w, h))
    bbox = content.getbbox()
    if bbox:
        content = content.crop(bbox)
    content.save(out_path)
    tmp.unlink(missing_ok=True)
    print(f"[CAPTURED] {out_path} ({content.size[0]}x{content.size[1]}, {out_path.stat().st_size} bytes)")


def start_pcsx2():
    env = os.environ.copy()
    env["DISPLAY"] = DISPLAY
    return subprocess.Popen(
        ["pcsx2", "-datapath", DATAPATH, "-fastboot", ISO_PATH],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        preexec_fn=os.setsid,
    )


def stop_pcsx2(proc):
    if proc and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=5)
        except Exception:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                pass


def boot_to_title():
    proc = start_pcsx2()
    time.sleep(10.0)
    press_key("Return")
    time.sleep(4.0)
    press_key("Return")
    time.sleep(2.5)
    return proc


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    xvfb = None
    if subprocess.run(["pgrep", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL).returncode != 0:
        xvfb = subprocess.Popen(
            ["Xvfb", DISPLAY, "-screen", "0", "1280x900x24"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            preexec_fn=os.setsid,
        )
        time.sleep(1.5)

    try:
        # PASS 1: Main Menu -> Options -> Controls Config (Type A / Action & Menu Controls)
        print("=== PASS 1: Options -> Controls Config ===")
        proc = boot_to_title()
        try:
            time.sleep(1.5)
            press_key("Return")
            time.sleep(3.0)
            # Options is item 3 (Down, Down, Cross)
            press_key("Down"); time.sleep(0.5)
            press_key("Down"); time.sleep(0.5)
            press_key("z"); time.sleep(2.0)
            # Controls is item 2 in Options (Down, Cross)
            press_key("Down"); time.sleep(0.5)
            press_key("z"); time.sleep(2.0)
            capture(OUT_DIR / "batch02_controls_menu.png")
        finally:
            stop_pcsx2(proc)
            time.sleep(1.5)

        # PASS 2: New Game -> Opening Cutscene (proves newly LZ84-enabled SY2100.CTD decompresses & renders!)
        print("=== PASS 2: Opening Cutscene (LZ84-enabled SY2100.CTD live proof) ===")
        proc = boot_to_title()
        try:
            time.sleep(1.5)
            press_key("Return")
            time.sleep(3.0)
            press_key("z"); time.sleep(1.0)
            press_key("z")
            time.sleep(23.0)
            capture(OUT_DIR / "batch02_dialogue_guard.png")
            time.sleep(3.5)
            capture(OUT_DIR / "batch02_dialogue_princess.png")
        finally:
            stop_pcsx2(proc)
    finally:
        if xvfb is not None:
            try:
                os.killpg(os.getpgid(xvfb.pid), signal.SIGTERM)
            except Exception:
                pass


if __name__ == "__main__":
    main()
