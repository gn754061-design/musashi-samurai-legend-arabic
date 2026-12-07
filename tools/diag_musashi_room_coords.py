#!/usr/bin/env python3
import os, sys, time, struct, shutil, subprocess
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import Pine, cleanup_x102, prep_cfg, shutdown_pcsx2, xdo, tap, PINE_SLOT, TMP_CFG
from qa.regression.run_regression_suite import warp_scene_via_retake, ADDR_CGAME_PTR, pine_write32, pine_writef

OUT = Path("/work/research/ui_fix_v3/screens/p0_coords")
OUT.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

ORIG_ISO = "/roms/base/MUSASHI_SLUS-20983.iso"
CAND_ISO = "/work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso"
OWNER_MCD_COPY = Path("/work/pcsx2_canary_config/memcards/Mcd001_owner_ro_copy.ps2")
ADDR_CPLAYER_PTR = 0x002DC380

def grab(name):
    subprocess.run(["import", "-window", "root", str(OUT / name)], env=ENV, check=False)
    print(f"[SNAP] {name}", flush=True)

def rf32(pine, addr): return struct.unpack("<f", struct.pack("<I", pine.read32(addr)))[0]

def launch_owner_mcd(iso):
    cleanup_x102()
    prep_cfg()
    mc_dst = TMP_CFG / "PCSX2" / "memcards" / "Mcd001.ps2"
    mc_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OWNER_MCD_COPY, mc_dst)

    xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    env = dict(ENV, XDG_CONFIG_HOME=str(TMP_CFG), XDG_DATA_HOME=str(TMP_CFG))
    pcsx2 = subprocess.Popen(["pcsx2", "-fastboot", iso], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sock_path = f"/tmp/pcsx2.sock.{PINE_SLOT}"
    for _ in range(40):
        if os.path.exists(sock_path):
            try:
                pine = Pine(sock_path)
                return xvfb, pcsx2, pine
            except Exception:
                pass
        time.sleep(0.5)
    raise RuntimeError("PINE failed")

def load_owner_save(pine, tag):
    time.sleep(11.0)
    for _ in range(3):
        tap("Return", 0.14, 2.0)
    # When Mcd001 has a save, Main Menu already defaults to Continue!
    tap("z", 0.15, 2.2)
    tap("z", 0.15, 2.5)
    tap("z", 0.15, 1.5)
    tap("Left", 0.12, 0.4)
    tap("z", 0.15, 4.0)
    for i in range(80):
        cp = pine.read32(ADDR_CPLAYER_PTR)
        cg = pine.read32(ADDR_CGAME_PTR)
        cur = pine.read32(cg + 0xEC) if cg else 0
        st = pine.read32(cp + 0x534) if cp else -1
        if cp and st in (0, 1, 2):
            print(f"[{tag}] Loaded owner save! cur=0x{cur:08X} cp=0x{cp:08X} pos=({rf32(pine, cp+0xC0):.2f},{rf32(pine, cp+0xC4):.2f},{rf32(pine, cp+0xC8):.2f})", flush=True)
            return True
        if i % 4 == 0:
            tap("Return", 0.12, 0.3)
            tap("z", 0.12, 0.3)
        time.sleep(0.35)
    grab(f"{tag}_load_fail.png")
    return False

def test_coords(iso, tag):
    print(f"\n=== TEST COORDS {tag} ===", flush=True)
    xvfb, pcsx2, pine = launch_owner_mcd(iso)
    try:
        ok = load_owner_save(pine, tag)
        if not ok:
            return
        grab(f"{tag}_01_owner_save_loaded.png")

        # Warp to Area 0 Scene 103 (Musashi's Room)
        ok_w, dt, _ = warp_scene_via_retake(pine, 0x00000067, timeout_s=25.0)
        time.sleep(1.0)
        cp = pine.read32(ADDR_CPLAYER_PTR)
        cam = pine.read32(cp + 0x4A8)
        print(f"[{tag}] In A0S103: cp=0x{cp:08X} cam=0x{cam:08X} pos=({rf32(pine,cp+0xC0):.2f},{rf32(pine,cp+0xC4):.2f},{rf32(pine,cp+0xC8):.2f}) eye=({rf32(pine,cam+0xD0):.2f},{rf32(pine,cam+0xD4):.2f},{rf32(pine,cam+0xD8):.2f}) dist={rf32(pine,cam+0xE8):.2f}", flush=True)
        grab(f"{tag}_02_a0s103_center.png")

        # Move Musashi to EXACT owner savestate position (15.970, 0.050, 4.651) and yaw 1.554!
        for off in (0xC0, 0xD0, 0x150):
            pine_writef(pine, cp + off, 15.970)
            pine_writef(pine, cp + off + 4, 0.050)
            pine_writef(pine, cp + off + 8, 4.651)
        pine_writef(pine, cp + 0xE0, 1.554)
        pine_writef(pine, cam + 0xE0, 1.443)
        pine_writef(pine, cam + 0x110, 1.554)
        time.sleep(1.2)
        print(f"[{tag}] After teleport to (15.97, 0.05, 4.65): pos=({rf32(pine,cp+0xC0):.2f},{rf32(pine,cp+0xC4):.2f},{rf32(pine,cp+0xC8):.2f}) eye=({rf32(pine,cam+0xD0):.2f},{rf32(pine,cam+0xD4):.2f},{rf32(pine,cam+0xD8):.2f})", flush=True)
        grab(f"{tag}_03_a0s103_at_owner_pos.png")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)

if __name__ == "__main__":
    test_coords(CAND_ISO, "CAND")
    test_coords(ORIG_ISO, "ORIG")
