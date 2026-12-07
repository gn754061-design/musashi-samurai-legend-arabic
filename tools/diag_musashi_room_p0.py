#!/usr/bin/env python3
import os, sys, time, struct, subprocess
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import launch_pcsx2, shutdown_pcsx2, xdo, tap
from qa.regression.run_regression_suite import warp_scene_via_retake, ADDR_CGAME_PTR

OUT = Path("/work/research/ui_fix_v3/screens/p0_diag")
OUT.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

ORIG_ISO = "/roms/base/MUSASHI_SLUS-20983.iso"
CAND_ISO = "/work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso"
ADDR_CPLAYER_PTR = 0x002DC380

def grab(name):
    subprocess.run(["import", "-window", "root", str(OUT / name)], env=ENV, check=False)
    print(f"[SNAP] {name}", flush=True)

def rf32(pine, addr): return struct.unpack("<f", struct.pack("<I", pine.read32(addr)))[0]

def dump_state(pine, tag):
    cg = pine.read32(ADDR_CGAME_PTR)
    cp = pine.read32(ADDR_CPLAYER_PTR)
    cur = pine.read32(cg + 0xEC) if cg else 0
    anc = pine.read32(cg + 0xF0) if cg else 0
    st = pine.read32(cg + 0x74) if cg else 0
    frm = pine.read32(cg + 0x100) if cg else 0
    pos = (rf32(pine, cp + 0xC0), rf32(pine, cp + 0xC4), rf32(pine, cp + 0xC8)) if cp else (0,0,0)
    print(f"[{tag}] CGame=0x{cg:08X} CPlayer=0x{cp:08X} cur=0x{cur:08X} anc=0x{anc:08X} st=0x{st:08X} frm={frm} pos=({pos[0]:.2f},{pos[1]:.2f},{pos[2]:.2f})", flush=True)

def fast_boot(pine, tag):
    print(f"[{tag}] Waiting 12s for boot...", flush=True)
    time.sleep(12.0)
    for i in range(8):
        tap("Return", 0.14, 1.0)
    tap("z", 0.15, 1.5)
    grab(f"{tag}_00_after_title.png")
    tap("F4", 0.12, 0.2)
    cp = 0
    t0 = time.time()
    for i in range(300):
        cp = pine.read32(ADDR_CPLAYER_PTR)
        st = pine.read32(cp + 0x534) if cp != 0 else -1
        if i % 30 == 0:
            cg = pine.read32(ADDR_CGAME_PTR)
            cur = pine.read32(cg + 0xEC) if cg else 0
            print(f"[{tag}] boot poll i={i} t={time.time()-t0:.1f}s cg=0x{cg:08X} cur=0x{cur:08X} cp=0x{cp:08X} st={st}", flush=True)
        if cp != 0 and st in (0, 1, 2):
            time.sleep(0.25)
            if pine.read32(cp + 0x534) in (0, 1, 2):
                break
        if i % 15 == 0:
            tap("Return", 0.10, 0.12)
        tap("z", 0.10, 0.15)
    tap("F4", 0.12, 0.3)
    assert cp != 0, f"{tag} failed to reach playable"
    return cp

def test_iso(iso, tag):
    print(f"\n=== TEST {tag}: {os.path.basename(iso)} ===", flush=True)
    xvfb, pcsx2, pine = launch_pcsx2(iso)
    try:
        fast_boot(pine, tag)
        dump_state(pine, f"{tag}_BOOT")

        # 1. Warp to Area 0 Scene 103 (Musashi's Room = 0x00000067) directly
        ok, dt, mem = warp_scene_via_retake(pine, 0x00000067, timeout_s=25.0)
        time.sleep(1.5)
        print(f"[{tag}_A0S103_DIRECT] ok={ok} dt={dt}s alloc={mem.get('allocated_bytes')} top_rem={mem.get('top_remaining_bytes')}", flush=True)
        dump_state(pine, f"{tag}_A0S103_DIRECT")
        grab(f"{tag}_01_a0s103_direct.png")

        # 2. Warp to Area 3 Scene 7 (0x00030007) -> then Area 0 Scene 103 (0x00000067)
        ok2, dt2, _ = warp_scene_via_retake(pine, 0x00030007, timeout_s=25.0)
        print(f"[{tag}_A3S7] ok={ok2} dt={dt2}s", flush=True)
        ok3, dt3, mem3 = warp_scene_via_retake(pine, 0x00000067, timeout_s=25.0)
        time.sleep(1.5)
        print(f"[{tag}_A0S103_FROM_A3] ok={ok3} dt={dt3}s alloc={mem3.get('allocated_bytes')}", flush=True)
        dump_state(pine, f"{tag}_A0S103_FROM_A3")
        grab(f"{tag}_02_a0s103_from_a3.png")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)

if __name__ == "__main__":
    test_iso(CAND_ISO, "CAND")
    test_iso(ORIG_ISO, "ORIG")
