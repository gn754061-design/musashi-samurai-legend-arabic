#!/usr/bin/env python3
"""
qa_modern_respawn_v1.py
Isolated live PCSX2 runtime QA for Modern Respawn V1 on DISPLAY=:102 (PINESlot=28015).
Never touches DISPLAY=:101.
"""

import json
import math
import os
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import (
    ADDR_CPLAYER_PTR,
    ADDR_G_SPRINT_ACTIVE,
    boot_to_title,
    launch_pcsx2,
    sample_player,
    shutdown_pcsx2,
    start_new_game_to_playable,
    tap,
    xdo,
)
from tools.qa_sprint_portal_combat import steer_to, wait_playable

RESPAWN_ISO = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso"
SHOT_DIR = Path("/work/research/modern_respawn/screenshots")
REPORT_JSON = Path("/work/research/modern_respawn/qa_runtime_metrics.json")

ADDR_CGAME_PTR = 0x002DD288
ADDR_GW_G0_INT = 0x006B37B0
ADDR_GW_G1_INT = 0x006B37BC


def pine_write32(pine, addr: int, val: int):
    # PINE MsgWrite32 = 0x07
    pine.req(bytes((6,)) + struct.pack("<II", addr, val & 0xFFFFFFFF))


def pine_writef(pine, addr: int, val: float):
    pine_write32(pine, addr, struct.unpack("<I", struct.pack("<f", val))[0])


def grab_shot(name: str):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    out = SHOT_DIR / name
    import subprocess
    subprocess.run(["import", "-window", "root", str(out)], env=dict(os.environ, DISPLAY=":102"), check=False)
    return str(out)


def read_game_state(pine):
    cg = pine.read32(ADDR_CGAME_PTR)
    cur_as = pine.read32(cg + 0xEC) if cg else 0
    anc_as = pine.read32(cg + 0xF0) if cg else 0
    flags = pine.read32(cg + 0x70) if cg else 0
    gstate = pine.read32(cg + 0x74) & 0xFFFF if cg else 0

    g0_u = pine.read32(ADDR_GW_G0_INT)
    g0_buf = pine.read32(g0_u) if g0_u else 0
    hp = pine.readf(g0_buf + 0xB * 4) if g0_buf else -1.0

    g1_u = pine.read32(ADDR_GW_G1_INT)
    g1_buf = pine.read32(g1_u) if g1_u else 0
    prev_scene = pine.read32(g1_buf + 0) if g1_buf else 0
    crystal_flag = pine.read32(g1_buf + 6 * 4) if g1_buf else 0
    retry_cnt = pine.read32(g1_buf + 0xE0 * 4) if g1_buf else 0

    cp = pine.read32(ADDR_CPLAYER_PTR)
    st = pine.read32(cp + 0x534) if cp else -1
    x = pine.readf(cp + 0xC0) if cp else 0.0
    y = pine.readf(cp + 0xC4) if cp else 0.0
    z = pine.readf(cp + 0xC8) if cp else 0.0
    spr = pine.read32(ADDR_G_SPRINT_ACTIVE)

    return {
        "cgame": hex(cg),
        "cur_area": cur_as >> 16,
        "cur_scene": cur_as & 0xFFFF,
        "cur_area_scene": hex(cur_as),
        "anchor_area": anc_as >> 16,
        "anchor_scene": anc_as & 0xFFFF,
        "anchor_area_scene": hex(anc_as),
        "cgame_flags": hex(flags),
        "cgame_state": gstate,
        "hp": round(hp, 2),
        "hp_addr": hex(g0_buf + 0xB * 4) if g0_buf else "0x0",
        "prev_scene": hex(prev_scene),
        "crystal_flag": hex(crystal_flag),
        "retry_count": retry_cnt,
        "cplayer": hex(cp),
        "p_state": st,
        "pos": [round(x, 2), round(y, 2), round(z, 2)],
        "g_sprint": spr,
    }


def trigger_death_and_continue(pine, run_idx: int, engage_sprint: bool = False):
    print(f"\n--- [Death/Respawn Cycle #{run_idx}] ---")
    pre = read_game_state(pine)
    if engage_sprint:
        # Walk forward briefly and tap L3 ('2') to engage Modern Sprint V1 before dying
        xdo(["keydown", "w"]); time.sleep(0.25)
        tap("2", 0.12, 0.25)
        pre = read_game_state(pine)
        print(f"  Pre-death (Sprint engaged): spr={pre['g_sprint']}, hp={pre['hp']}, pos={pre['pos']}")
        xdo(["keyup", "w"])
    else:
        print(f"  Pre-death: spr={pre['g_sprint']}, hp={pre['hp']}, pos={pre['pos']}, cur={pre['cur_area_scene']}, anc={pre['anchor_area_scene']}")

    # Set HP to 0.0f in CGameWork(0, 0xB) to trigger real native CPlayer::chkDamage -> initOut -> exeOut -> reqGameover!
    hp_addr = int(pre["hp_addr"], 16)
    pine_writef(pine, hp_addr, 0.0)
    # Wait for Game Over state (cgame_state == 4) and Continue menu to appear
    saw_gameover = False
    for step in range(90):
        st = read_game_state(pine)
        if st["cgame_state"] == 4:
            saw_gameover = True
            if step % 10 == 0:
                print(f"  [t={step}] GameOver active (cgame_state=4, p_state={st['p_state']})")
            # Wait a bit for fade & Continue prompt to open
            if step >= 22:
                break
        time.sleep(0.25)

    time.sleep(2.5)
    if run_idx == 1:
        grab_shot("03_arabic_gameover_prompt.png")
    print(f"  saw_gameover={saw_gameover}; pressing Continue ('z')...")

    # Press 'z' (Cross = Choice 0: Continue) until cgame_state leaves 4 and new scene reloads
    for _ in range(12):
        tap("z", 0.14, 0.35)
        st = read_game_state(pine)
        if st["cgame_state"] != 4:
            break

    # Wait for scene reload & playable state
    time.sleep(2.0)
    cp = wait_playable(pine, max_iters=140, tap_z=True)
    post = read_game_state(pine)
    print(f"  POST-RESPAWN #{run_idx}: cur={post['cur_area_scene']}, anc={post['anchor_area_scene']}, prev={post['prev_scene']}, retry_cnt={post['retry_count']}, hp={post['hp']}, spr={post['g_sprint']}, pos={post['pos']}, p_state={post['p_state']}")
    if run_idx == 1:
        grab_shot("04_post_respawn_1_subarea.png")
    elif run_idx == 5:
        grab_shot("05_post_respawn_5_stress.png")
    return {"run": run_idx, "saw_gameover": saw_gameover, "pre": pre, "post": post}


def main():
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    xvfb, pcsx2, pine = launch_pcsx2(RESPAWN_ISO)
    report = {"iso": RESPAWN_ISO, "cycles": []}
    try:
        # Robustly wait past Square Enix logo & FMV to Title Menu, then New Game -> Playable!
        time.sleep(16.0)
        for _ in range(8):
            tap("Return", 0.15, 1.4)
        grab_shot("01_title_arabic.png")
        tap("z", 0.15, 2.0)
        tap("F4", 0.12, 0.2)
        cp = 0
        for i in range(500):
            cp = pine.read32(ADDR_CPLAYER_PTR)
            st = pine.read32(cp + 0x534) if cp != 0 else -1
            if cp != 0 and st in (0, 1, 2):
                time.sleep(0.30)
                if pine.read32(cp + 0x534) in (0, 1, 2):
                    break
            if i % 15 == 0:
                tap("Return", 0.10, 0.12)
            tap("z", 0.10, 0.18)
        tap("F4", 0.12, 0.4)
        cp = pine.read32(ADDR_CPLAYER_PTR)
        assert cp != 0, "Failed to reach playable CPlayer*"
        px, pz = 0xC0, 0xC8

        s0 = read_game_state(pine)
        print(f"[INITIAL SPAWN] {s0}")
        report["initial_spawn"] = s0

        # Note: New Game starts in Area 1 Scene 10 (0x1000a) and transitions into Area 1 Scene 11 (0x1000b).
        # Hook 1 already auto-anchored 0x1000b (cur=0x1000b, anc=0x1000b, prev=0x1000a)!
        # Let's walk forward slightly in 0x1000b so position clearly differs from spawn before death.
        entered_portal = False
        xdo(["keydown", "w"]); time.sleep(1.2); xdo(["keyup", "w"])
        s_sub = read_game_state(pine)
        print(f"\n[SUB-AREA ARRIVED] entered_portal={entered_portal}")
        print(f"  {s_sub}")
        grab_shot("02_subarea_arrived.png")
        report["subarea_arrived"] = s_sub

        # Run 5 consecutive death & respawn cycles (Cycle 1 with Sprint engaged!)
        for idx in range(1, 6):
            cyc = trigger_death_and_continue(pine, idx, engage_sprint=(idx == 1))
            report["cycles"].append(cyc)

        # Post-5th-respawn regression test: Modern Sprint V1 + Jump Cancel V1 + Modern Camera!
        cp = pine.read32(ADDR_CPLAYER_PTR)
        xdo(["keydown", "w"]); time.sleep(0.25)
        norm_s = sample_player(pine, cp, px, pz)
        tap("2", 0.12, 0.30)
        spr_s = sample_player(pine, cp, px, pz)
        # Attack + Jump Cancel V1
        xdo(["keydown", "j"]); time.sleep(0.06); xdo(["keyup", "j"])
        atk_s = sample_player(pine, cp, px, pz)
        xdo(["keydown", "z"]); time.sleep(0.10); xdo(["keyup", "z"])
        jc_s = sample_player(pine, cp, px, pz)
        xdo(["keyup", "w"])
        report["post_respawn_regression"] = {
            "normal_speed": norm_s["move_speed"],
            "sprint_speed": spr_s["move_speed"],
            "sprint_active": spr_s["g_sprint"],
            "attack_state": atk_s["state"],
            "jump_cancel_state": jc_s["state"],
        }
        print(f"\n[POST-RESPAWN REGRESSION] {report['post_respawn_regression']}")

        REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nSaved QA metrics to {REPORT_JSON}")
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


if __name__ == "__main__":
    main()
