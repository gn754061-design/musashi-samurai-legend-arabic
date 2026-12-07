#!/usr/bin/env python3
"""
qa_sprint_portal_combat.py
Enters the blue forest portal past Mew into Wellspring Woods (Area 1 / Combat)
on the final Hook1+2+3 Sprint V1 ISO, testing:
  - Area loading transition & Arabic location/loading UI preservation
  - Live enemy encounter with R1 Lock-On + L3 Sprint (state=1 strafe, 1.50x speed)
  - Combat Attack & Jump Cancel V1 disengagement mid-fight
  - Free-run Sprint & Modern Camera + Arabic HUD in Wellspring Woods
"""

import json
import math
import time
from pathlib import Path

from tools.qa_modern_sprint_v1 import (
    ADDR_CPLAYER_PTR,
    ADDR_G_SPRINT_ACTIVE,
    SPRINT_ISO,
    boot_to_title,
    grab,
    launch_pcsx2,
    sample_player,
    shutdown_pcsx2,
    start_new_game_to_playable,
    tap,
    xdo,
)


def wait_playable(pine, max_iters=140, tap_z=True):
    tap("F4", 0.12, 0.2)
    cp = 0
    for k in range(max_iters):
        if tap_z:
            tap("z", 0.10, 0.16)
        else:
            time.sleep(0.22)
        cp = pine.read32(ADDR_CPLAYER_PTR)
        evt = pine.read32(0x002DC830)
        elock = (pine.read32(evt + 0xBE4) >> 16) if evt else 0
        st = pine.read32(cp + 0x534) if cp else -1
        if k > 8 and cp != 0 and elock == 0 and st in (0, 1, 2):
            time.sleep(0.25)
            evt2 = pine.read32(0x002DC830)
            elock2 = (pine.read32(evt2 + 0xBE4) >> 16) if evt2 else 0
            if elock2 == 0 and pine.read32(cp + 0x534) in (0, 1, 2):
                tap("F4", 0.12, 0.2)
                return cp
    tap("F4", 0.12, 0.2)
    return pine.read32(ADDR_CPLAYER_PTR)


def steer_to(pine, cp, tx, tz, px=0xC0, pz=0xC8, tol=16.0, max_steps=65, stop_on_event=True):
    """Closed-loop XZ waypoint walker using live CPlayer coordinates."""
    held = set()
    def set_dirs(want):
        for k in list(held - want):
            xdo(["keyup", k]); held.discard(k)
        for k in list(want - held):
            xdo(["keydown", k]); held.add(k)

    try:
        for i in range(max_steps):
            cp_now = pine.read32(ADDR_CPLAYER_PTR)
            if cp_now == 0:
                return "loading", i
            st_now = pine.read32(cp_now + 0x534)
            if stop_on_event and st_now not in (0, 1, 2):
                return f"state_{st_now}", i
            x = pine.readf(cp_now + px)
            z = pine.readf(cp_now + pz)
            dx, dz = tx - x, tz - z
            if math.hypot(dx, dz) <= tol:
                return "arrived", i
            want = set()
            if dx > 8.0: want.add("d")
            elif dx < -8.0: want.add("a")
            if dz > 8.0: want.add("s")
            elif dz < -8.0: want.add("w")
            set_dirs(want)
            if i == 1:
                tap("2", 0.12, 0.05)  # Engage Sprint to cover distance faster!
            time.sleep(0.12)
        return "timeout", max_steps
    finally:
        set_dirs(set())


def main():
    xvfb, pcsx2, pine = launch_pcsx2(SPRINT_ISO)
    res = {}
    try:
        boot_to_title(pine)
        cp = start_new_game_to_playable(pine)
        px, pz = 0xC0, 0xC8
        tap("F1", 0.12, 0.3)

        # 0. Verify Speed, Attack Hook 3, Jump Cancel V1, and Pause Hook 4 on FINAL 33012f ISO!
        from tools.qa_modern_sprint_v1 import measure_move
        untog = measure_move(pine, cp, "w", 1.1, px, pz, l3_tap=False)
        tap("F3", 0.12, 0.35)
        spr = measure_move(pine, cp, "w", 1.1, px, pz, l3_tap=True, l3_hold=0.55)
        print(f"[FINAL ISO SPEED] untog={untog['units_per_sec']:.2f} u/s ({untog['avg_move_speed']:.2f}) | spr={spr['units_per_sec']:.2f} u/s ({spr['avg_move_speed']:.2f}) | ratio={spr['units_per_sec']/untog['units_per_sec']:.3f}x")

        # Attack Hook 3 check
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.20)
        xdo(["keydown", "j"]); time.sleep(0.06); xdo(["keyup", "j"])
        atk_s = [sample_player(pine, cp, px, pz) for _ in range(12) if not time.sleep(0.03)]
        xdo(["keyup", "w"]); time.sleep(0.55)
        xdo(["keydown", "w"]); time.sleep(0.30)
        post_a = sample_player(pine, cp, px, pz)
        xdo(["keyup", "w"])
        print(f"[FINAL ATK ALONE] atk_spr={sorted(set(s['g_sprint'] for s in atk_s))}, atk_sts={sorted(set(s['state'] for s in atk_s))}, post_spd={post_a['move_speed']:.2f}, post_spr={post_a['g_sprint']}")

        # Pause Hook 4 check (even WHILE HOLDING 'w' continuously!)
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.25)
        p_pre = sample_player(pine, cp, px, pz)
        tap("Return", 0.14, 0.65)
        tap("Return", 0.14, 0.35)
        p_post = sample_player(pine, cp, px, pz)
        xdo(["keyup", "w"])
        print(f"[FINAL PAUSE HOLD W] pre_spr={p_pre['g_sprint']} -> post_spr={p_post['g_sprint']}, spd={p_post['move_speed']:.2f}, anim={p_post['anim_rate']:.2f}")

        res["final_iso_core"] = {
            "untog": untog,
            "sprint": spr,
            "atk_spr_set": sorted(set(s["g_sprint"] for s in atk_s)),
            "atk_post_spd": post_a["move_speed"],
            "pause_hold_pre_spr": p_pre["g_sprint"],
            "pause_hold_post_spr": p_post["g_sprint"],
            "pause_hold_post_spd": p_post["move_speed"],
        }

        # 1. Start right from Slot 0 clean spawn -> proven East-bridge route onto North bank (-63, 81)
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); xdo(["keydown", "d"]); time.sleep(1.8); xdo(["keyup", "d"])
        time.sleep(2.5); xdo(["keyup", "w"])
        xdo(["keydown", "w"]); xdo(["keydown", "a"]); time.sleep(2.0); xdo(["keyup", "a"]); xdo(["keyup", "w"])
        cp_now = pine.read32(ADDR_CPLAYER_PTR)
        print(f"After bridge: cp=0x{cp_now:08x}, pos=({pine.readf(cp_now+px):.1f}, {pine.readf(cp_now+pz):.1f})")

        # 2. Waypoint navigate from North bank -> NW corridor -> West portal!
        waypoints = [
            (-150.0, 20.0),   # Mouth of West corridor
            (-260.0, 15.0),   # Straight through Red Exit / Blue Portal!
        ]
        entered_portal = False
        for wp in waypoints:
            reason, steps = steer_to(pine, cp, wp[0], wp[1], px, pz)
            cp_now = pine.read32(ADDR_CPLAYER_PTR)
            if cp_now:
                pos_s = f"({pine.readf(cp_now+px):.1f}, {pine.readf(cp_now+pz):.1f})"
            else:
                pos_s = "(null)"
            print(f"  WP {wp} -> {reason} in {steps} steps, pos={pos_s}")
            if reason == "loading" or reason.startswith("state_"):
                entered_portal = True
                break
        grab("13_portal_transition.png")

        # Wait through loading & opening cutscene of Area 1 / Wellspring Woods!
        time.sleep(3.5)
        cp = wait_playable(pine, max_iters=160, tap_z=True)
        s_area1 = sample_player(pine, cp, px, pz)
        print(f"[AREA 1 PLAYABLE] entered_portal={entered_portal}, cp=0x{cp:08x}, pos=({s_area1['x']:.1f}, {s_area1['z']:.1f}), st={s_area1['state']}, spr={s_area1['g_sprint']}")
        grab("14_area1_arrived.png")
        res["area1_entry"] = {"entered_portal": entered_portal, "sample": s_area1}

        # 3. Explore forward ('w', 'a', 'd') in Area 1 probing for enemy Lock-On (R1 'e')!
        found_lock = False
        for phase_key in ("w", "d", "w", "a"):
            if found_lock:
                break
            xdo(["keydown", phase_key]); tap("2", 0.12, 0.1)
            for step in range(25):
                xdo(["keydown", "e"]); time.sleep(0.12)
                lk = pine.read32(cp + 0x70C)
                if lk != 0:
                    found_lock = True
                    xdo(["keyup", phase_key]); xdo(["keydown", "a"]); time.sleep(0.35)
                    lk_spr = sample_player(pine, cp, px, pz)
                    grab("15_enemy_lockon_sprint.png")
                    tap("2", 0.12, 0.30)  # Toggle OFF while locked on!
                    lk_norm = sample_player(pine, cp, px, pz)
                    xdo(["keyup", "a"])
                    xdo(["keydown", "w"]); time.sleep(0.15); tap("2", 0.12, 0.25)
                    xdo(["keydown", "j"]); time.sleep(0.06); xdo(["keyup", "j"])
                    st_a = sample_player(pine, cp, px, pz)
                    xdo(["keydown", "z"]); time.sleep(0.10); xdo(["keyup", "z"])
                    st_jc = sample_player(pine, cp, px, pz)
                    xdo(["keyup", "w"]); xdo(["keyup", "e"])
                    grab("16_enemy_combat_jump_cancel.png")
                    res["enemy_lockon_combat"] = {
                        "phase": phase_key,
                        "step": step,
                        "lockon_sprint": lk_spr,
                        "lockon_normal": lk_norm,
                        "atk_disengage": st_a,
                        "jc_disengage": st_jc,
                    }
                    print(f"[ENEMY LOCK-ON FOUND phase={phase_key} step={step}] ptr=0x{lk:08x}")
                    print(f"  Sprint Locked : spd={lk_spr['move_speed']:.2f}, anim={lk_spr['anim_rate']:.2f}, st={lk_spr['state']}, spr={lk_spr['g_sprint']}")
                    print(f"  Normal Locked : spd={lk_norm['move_speed']:.2f}, anim={lk_norm['anim_rate']:.2f}, st={lk_norm['state']}, spr={lk_norm['g_sprint']}")
                    print(f"  Combat Atk->JC: atk=(st={st_a['state']},spr={st_a['g_sprint']}) -> jc=(st={st_jc['state']},spr={st_jc['g_sprint']})")
                    break
                xdo(["keyup", "e"])
                evt = pine.read32(0x002DC830)
                if (evt and (pine.read32(evt + 0xBE4) >> 16) != 0) or pine.read32(cp + 0x534) not in (0, 1, 2):
                    xdo(["keyup", phase_key])
                    grab("14b_area1_dialogue.png")
                    cp = wait_playable(pine, max_iters=120, tap_z=True)
                    xdo(["keydown", phase_key]); tap("2", 0.12, 0.1)
                time.sleep(0.12)
            xdo(["keyup", phase_key])
        if not found_lock:
            xdo(["keyup", "w"])
            grab("15_area1_no_enemy_yet.png")
            print("[AREA 1] Walked 45 steps without finding Lock-On target yet.")
        res["found_lockon_target"] = found_lock

        Path("/work/research/modern_sprint/qa_portal_combat_metrics.json").write_text(
            json.dumps(res, indent=2), encoding="utf-8"
        )
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


if __name__ == "__main__":
    main()
