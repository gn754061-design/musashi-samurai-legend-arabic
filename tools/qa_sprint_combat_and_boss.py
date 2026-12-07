#!/usr/bin/env python3
"""
qa_sprint_combat_and_boss.py
Runs on final Hook1+Hook2+Hook3 ISO (e132bd054da6462d60d27aa730703ee3ce0937a5):
  Part 1: Fresh boot of SPRINT_ISO -> verifies:
    - Base vs Sprint speed ratio (1.50x) on final ISO
    - Normal Attack (Square 'j' alone) immediate disengagement (spr == [0] during state 4 & after!)
    - Attack -> Jump Cancel V1 ('j' -> 'z') disengagement (state 4 -> 6, spr == [0])
    - Pause while holding 'w' vs Pause + release
    - Reaching Mew Arabic Dialogue bubble + Tutorial Battle / Lock-On ('e') + Sprint
  Part 2: Inspects pcsx2_config savestates (.00, .01, .03, .05, .09) via -statefile
    and tests Enemy/Boss Battle + Lock-On Sprint wherever enemies/bosses are present!
"""

import json
import math
import os
import shutil
import struct
import subprocess
import time
from pathlib import Path

from tools.qa_modern_sprint_v1 import (
    ADDR_CPLAYER_PTR,
    ADDR_G_SPRINT_ACTIVE,
    ADDR_K_ANIM_MULT,
    ADDR_K_SPEED_MULT,
    ENV,
    PINE_SLOT,
    SHOT_DIR,
    SPRINT_ISO,
    TMP_CFG,
    boot_to_title,
    cleanup_x102,
    grab,
    launch_pcsx2,
    measure_move,
    prep_cfg,
    release_all_pad,
    sample_player,
    shutdown_pcsx2,
    start_new_game_to_playable,
    tap,
    xdo,
    Pine,
)

# Add write32 support to Pine for optional savestate-RAM parity testing if older .p2s RAM differs
def pine_write32(pine: Pine, addr: int, val: int):
    pine.req(bytes((6,)) + struct.pack("<II", addr, val & 0xFFFFFFFF))


def run_part1_clean_iso():
    print("\n=== PART 1: FINAL SPRINT V1 ISO (HOOK 1+2+3) LIVE VERIFICATION ===")
    xvfb, pcsx2, pine = launch_pcsx2(SPRINT_ISO)
    res = {}
    try:
        boot_to_title(pine)
        cp = start_new_game_to_playable(pine)
        px, pz = 0xC0, 0xC8
        tap("F1", 0.12, 0.3)

        # 1. Speed comparison on final ISO (Untoggled vs Sprint)
        untog = measure_move(pine, cp, "w", 1.1, px, pz, l3_tap=False)
        tap("F3", 0.12, 0.35)
        spr = measure_move(pine, cp, "w", 1.1, px, pz, l3_tap=True, l3_hold=0.55)
        res["untoggled"] = untog
        res["sprint"] = spr
        print(f"  [SPEED] untog={untog['units_per_sec']:.2f} u/s ({untog['avg_move_speed']:.2f}) | sprint={spr['units_per_sec']:.2f} u/s ({spr['avg_move_speed']:.2f}) | ratio={spr['units_per_sec']/untog['units_per_sec']:.3f}x")

        # 2. Normal Attack ALONE ('j') — verify immediate g_sprint_active == 0!
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.25)
        pre_atk = sample_player(pine, cp, px, pz)
        xdo(["keydown", "j"]); time.sleep(0.06); xdo(["keyup", "j"])
        atk_trace = []
        for _ in range(18):
            atk_trace.append(sample_player(pine, cp, px, pz))
            time.sleep(0.03)
        xdo(["keyup", "w"]); time.sleep(0.6)
        xdo(["keydown", "w"]); time.sleep(0.35)
        post_atk = sample_player(pine, cp, px, pz)
        xdo(["keyup", "w"])
        res["attack_alone"] = {
            "pre": pre_atk,
            "trace_states": [s["state"] for s in atk_trace],
            "trace_spr": [s["g_sprint"] for s in atk_trace],
            "trace_anim": [round(s["anim_rate"], 2) for s in atk_trace],
            "post_atk": post_atk,
        }
        print(f"  [ATK ALONE] pre_spr={pre_atk['g_sprint']} -> atk_states={sorted(set(res['attack_alone']['trace_states']))}, atk_spr={sorted(set(res['attack_alone']['trace_spr']))}, post_spd={post_atk['move_speed']:.2f}, post_spr={post_atk['g_sprint']}")

        # 3. Attack -> Jump Cancel V1 ('j' -> 'z')
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.25)
        xdo(["keydown", "j"]); time.sleep(0.06); xdo(["keyup", "j"])
        s_mid_atk = sample_player(pine, cp, px, pz)
        xdo(["keydown", "z"]); time.sleep(0.12); xdo(["keyup", "z"])
        jc_trace = [sample_player(pine, cp, px, pz) for _ in range(10) if not time.sleep(0.03)]
        xdo(["keyup", "w"]); time.sleep(0.8)
        xdo(["keydown", "w"]); time.sleep(0.35)
        post_jc = sample_player(pine, cp, px, pz)
        xdo(["keyup", "w"])
        res["attack_jump_cancel"] = {
            "mid_atk": s_mid_atk,
            "jc_states": [s["state"] for s in jc_trace],
            "jc_spr": [s["g_sprint"] for s in jc_trace],
            "post_jc": post_jc,
        }
        print(f"  [ATK->JC] mid_atk=(st={s_mid_atk['state']},spr={s_mid_atk['g_sprint']}), jc_sts={sorted(set(res['attack_jump_cancel']['jc_states']))}, jc_spr={sorted(set(res['attack_jump_cancel']['jc_spr']))}, post_spd={post_jc['move_speed']:.2f}")

        # 4. Pause while HOLDING 'w' across Pause/Unpause
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.25)
        before_pause = sample_player(pine, cp, px, pz)
        tap("Return", 0.14, 0.60)  # open pause while still holding w
        tap("Return", 0.14, 0.40)  # close pause while still holding w
        held_unpause = sample_player(pine, cp, px, pz)
        xdo(["keyup", "w"])
        res["pause_hold_w"] = {"before": before_pause, "after_held_unpause": held_unpause}
        print(f"  [PAUSE HOLD W] before_spr={before_pause['g_sprint']} -> after_held_unpause_spr={held_unpause['g_sprint']} (note for QA report)")

        # 5. Walk straight North ('w') toward Mew to trigger Arabic Dialogue & Tutorial Fight
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"])
        dlg_hit = False
        for i in range(60):
            evt_ptr = pine.read32(0x002DC830)
            evt_lock = (pine.read32(evt_ptr + 0xBE4) >> 16) if evt_ptr else 0
            st_cur = pine.read32(cp + 0x534)
            if evt_lock != 0 or st_cur not in (0, 1, 2):
                dlg_hit = True
                print(f"  [MEW DIALOGUE] step={i}, evt_lock=0x{evt_lock:x}, st={st_cur}")
                break
            time.sleep(0.15)
        xdo(["keyup", "w"])
        time.sleep(0.8)
        # Try L3 while in dialogue
        tap("2", 0.12, 0.25)
        dlg_spr = pine.read32(ADDR_G_SPRINT_ACTIVE)
        grab("10_mew_arabic_dialogue_live.png")
        print(f"  [MEW DIALOGUE CHECK] hit={dlg_hit}, dlg_spr={dlg_spr}")

        # Advance dialogue until post-dialogue gameplay / tutorial arena!
        tap("F4", 0.12, 0.2)
        post_dlg_cp = 0
        for k in range(250):
            cp_now = pine.read32(ADDR_CPLAYER_PTR)
            evt_ptr = pine.read32(0x002DC830)
            evt_lock = (pine.read32(evt_ptr + 0xBE4) >> 16) if evt_ptr else 0
            st_now = pine.read32(cp_now + 0x534) if cp_now else -1
            if k >= 10 and cp_now != 0 and evt_lock == 0 and st_now in (0, 1, 2):
                time.sleep(0.25)
                evt_lock2 = (pine.read32(pine.read32(0x002DC830) + 0xBE4) >> 16) if pine.read32(0x002DC830) else 0
                if evt_lock2 == 0 and pine.read32(cp_now + 0x534) in (0, 1, 2):
                    post_dlg_cp = cp_now
                    print(f"  [POST MEW DIALOG PLAYABLE] k={k}, cp=0x{post_dlg_cp:08x}, st={st_now}")
                    break
            tap("z", 0.10, 0.18)
        tap("F4", 0.12, 0.3)
        grab("11_post_mew_tutorial.png")
        if post_dlg_cp:
            # Test Lock-On (R1 'e') + Sprint ('2') + Strafe ('a'/'w') right here
            xdo(["keydown", "e"]); time.sleep(0.20)
            xdo(["keydown", "a"]); time.sleep(0.35)
            lk_norm = sample_player(pine, post_dlg_cp, px, pz)
            tap("2", 0.12, 0.30)
            lk_spr = sample_player(pine, post_dlg_cp, px, pz)
            grab("12_lockon_test_post_mew.png")
            xdo(["keyup", "a"]); xdo(["keyup", "e"])
            res["post_mew_lockon"] = {"norm": lk_norm, "sprint": lk_spr}
            print(f"  [LOCK-ON TEST] norm=(lock=0x{lk_norm['lock_on']:x}, spd={lk_norm['move_speed']:.2f}, st={lk_norm['state']}) -> spr=(lock=0x{lk_spr['lock_on']:x}, spd={lk_spr['move_speed']:.2f}, anim={lk_spr['anim_rate']:.2f}, st={lk_spr['state']}, spr={lk_spr['g_sprint']})")

        return res
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


def run_part2_savestate_boss_check():
    print("\n=== PART 2: SAVESTATE SCENE & BOSS/ENEMY COMBAT INSPECTION ===")
    sstate_dir = Path("/work/pcsx2_config/PCSX2/sstates")
    slots = sorted(sstate_dir.glob("SLUS-20983*.p2s"))
    results = {}

    # Read our patched cave & hook words from SPRINT_ISO so if a .p2s snapshot holds an older ELF in RAM,
    # we can inspect BOTH its native scene AND verify Sprint V1 live in that boss/combat scene!
    with open(SPRINT_ISO, "rb") as f:
        elf_off = 0x6BA41800
        def read_iso_words(va, count):
            f.seek(elf_off + (va - 0x000FF000))
            return struct.unpack(f"<{count}I", f.read(4 * count))
        hook1_w = read_iso_words(0x001DDC88, 1)[0]
        hook2_w = read_iso_words(0x001CE0EC, 1)[0]
        hook3_w = read_iso_words(0x001DFB1C, 1)[0]
        cave_words = read_iso_words(0x003AB400, 512 // 4)

    for p2s in slots:
        name = p2s.name
        print(f"  Loading savestate {name} ...")
        cleanup_x102()
        prep_cfg()
        dst_p2s = TMP_CFG / "PCSX2" / "sstates" / name
        shutil.copy2(p2s, dst_p2s)
        xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.0)
        pcsx2 = subprocess.Popen(
            ["pcsx2", "-datapath", str(TMP_CFG), "-statefile", str(dst_p2s), SPRINT_ISO],
            env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        pine = None
        try:
            sock_p = None
            for _ in range(40):
                if os.path.exists(f"/tmp/pcsx2.sock.{PINE_SLOT}"):
                    sock_p = f"/tmp/pcsx2.sock.{PINE_SLOT}"
                    break
                time.sleep(0.5)
            pine = Pine(sock_p)
            time.sleep(2.5)
            cp = pine.read32(ADDR_CPLAYER_PTR)
            st = pine.read32(cp + 0x534) if cp else -1
            ram_h1 = pine.read32(0x001DDC88)
            grab(f"sstate_scene_{name.split('.')[-2]}.png")
            print(f"    cp=0x{cp:08x}, st={st}, ram_hook1=0x{ram_h1:08x} (iso_hook1=0x{hook1_w:08x})")
            entry = {"cp": hex(cp), "st": st, "ram_matches_sprint_iso": (ram_h1 == hook1_w)}

            if cp != 0:
                if ram_h1 != hook1_w:
                    # Old savestate RAM holds pre-Sprint ELF: sync Sprint V1 cave+hooks into RAM for boss/combat behavioral QA
                    for idx, w in enumerate(cave_words):
                        pine_write32(pine, 0x003AB400 + idx * 4, w)
                    pine_write32(pine, 0x001DDC88, hook1_w)
                    pine_write32(pine, 0x001CE0EC, hook2_w)
                    pine_write32(pine, 0x001DFB1C, hook3_w)
                    entry["injected_for_savestate_qa"] = True

                # Try untoggled strafe/move & L3 sprint & R1 Lock-On in this savestate scene!
                xdo(["keydown", "e"]); time.sleep(0.20)  # R1 lock-on attempt
                xdo(["keydown", "w"]); time.sleep(0.35)
                s_norm = sample_player(pine, cp, 0xC0, 0xC8)
                tap("2", 0.12, 0.35)
                s_spr = sample_player(pine, cp, 0xC0, 0xC8)
                grab(f"sstate_sprint_{name.split('.')[-2]}.png")
                xdo(["keyup", "w"]); xdo(["keyup", "e"])
                entry["norm"] = s_norm
                entry["sprint"] = s_spr
                print(f"    [SAVESTATE QA] norm=(lock=0x{s_norm['lock_on']:x}, spd={s_norm['move_speed']:.2f}, st={s_norm['state']}, spr={s_norm['g_sprint']}) -> spr=(lock=0x{s_spr['lock_on']:x}, spd={s_spr['move_speed']:.2f}, anim={s_spr['anim_rate']:.2f}, st={s_spr['state']}, spr={s_spr['g_sprint']})")

            results[name] = entry
        finally:
            shutdown_pcsx2(xvfb, pcsx2, pine)
    return results


def main():
    p1 = run_part1_clean_iso()
    p2 = run_part2_savestate_boss_check()
    out_p = Path("/work/research/modern_sprint/qa_combat_and_boss_metrics.json")
    out_p.write_text(json.dumps({"part1_clean_iso": p1, "part2_savestates": p2}, indent=2), encoding="utf-8")
    print("\nSaved combat & boss QA metrics to", out_p)


if __name__ == "__main__":
    main()
