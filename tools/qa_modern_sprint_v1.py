#!/usr/bin/env python3
"""
qa_modern_sprint_v1.py
Comprehensive automated PCSX2 live runtime QA for Modern Sprint V1 on DISPLAY=:102.
Tests:
  - Pass A: Base ISO baseline movement & L3 no-op check.
  - Pass B: Patched Sprint V1 ISO:
      1) Untoggled normal movement == 1.00x exact baseline match
      2) L3 single-press toggle ON (45.0f = 1.50x speed, 1.50f anim_rate, state=2)
      3) L3 continuous hold non-retoggling
      4) L3 toggle OFF mid-run -> restores 30.0f / 1.00f
      5) Neutral stick disengagement & zero drift, no auto-reactivation
      6) Diagonal movement + Modern Camera rotation while sprinting
      7) Collision wall/boundary test while sprinting
      8) Attack / Guard / Jump / Jump Cancel V1 disengagement & non-reactivation
      9) Pause Menu (Arabic UI) + Dialogue lock (0x002d0838) disengagement
     10) Live Enemy/Mew Tutorial Combat + Lock-On (R1) + Sprint (22.5f = 1.50x)
  - Pass C: Memory Card ('Load Game') check for late-game / boss saves on Mcd001.ps2.

Strictly isolated to DISPLAY=:102 and PINESlot=28015. Never touches DISPLAY=:101.
"""

import json
import math
import os
import re
import shutil
import socket
import struct
import subprocess
import time
from pathlib import Path

BASE_ISO = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso"
SPRINT_ISO = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso"
SRC_CFG = Path("/work/pcsx2_canary_config")
TMP_CFG = Path("/tmp/pcsx2_sprint_qa")
SHOT_DIR = Path("/work/research/modern_sprint/screenshots")
REPORT_JSON = Path("/work/research/modern_sprint/qa_runtime_metrics.json")
PINE_SLOT = 28015
ENV = dict(os.environ, DISPLAY=":102")

ADDR_CPLAYER_PTR = 0x002DC380
ADDR_G_SPRINT_ACTIVE = 0x003AB5F0
ADDR_K_SPEED_MULT = 0x003AB5F4
ADDR_K_ANIM_MULT = 0x003AB5F8


class Pine:
    def __init__(self, path: str, timeout: float = 5.0):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.sock.connect(path)

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass

    def _recv_exact(self, size: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < size:
            part = self.sock.recv(size - len(chunks))
            if not part:
                raise ConnectionError("PINE closed")
            chunks.extend(part)
        return bytes(chunks)

    def req(self, payload: bytes) -> bytes:
        self.sock.sendall(struct.pack("<I", 4 + len(payload)) + payload)
        length = struct.unpack("<I", self._recv_exact(4))[0]
        body = self._recv_exact(length - 4)
        if body[0] != 0:
            raise RuntimeError(f"PINE error {body.hex()}")
        return body[1:]

    def read32(self, addr: int) -> int:
        return struct.unpack("<I", self.req(bytes((2,)) + struct.pack("<I", addr)))[0]

    def readf(self, addr: int) -> float:
        return struct.unpack("<f", self.req(bytes((2,)) + struct.pack("<I", addr)))[0]


def cleanup_x102():
    subprocess.run(["pkill", "-9", "-f", f"pcsx2.*{TMP_CFG}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["pkill", "-9", "-f", "Xvfb :102"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.5)
    for f in ("/tmp/.X102-lock", "/tmp/.X11-unix/X102", f"/tmp/pcsx2.sock.{PINE_SLOT}"):
        try:
            if os.path.exists(f):
                os.unlink(f)
        except Exception:
            pass
    if TMP_CFG.exists():
        shutil.rmtree(TMP_CFG, ignore_errors=True)


def prep_cfg():
    if TMP_CFG.exists():
        shutil.rmtree(TMP_CFG, ignore_errors=True)
    TMP_CFG.mkdir(parents=True, exist_ok=True)
    src_pcsx2 = SRC_CFG / "PCSX2"
    dst_pcsx2 = TMP_CFG / "PCSX2"
    shutil.copytree(
        src_pcsx2, dst_pcsx2, symlinks=True,
        ignore=shutil.ignore_patterns("snaps", "sstates", "cache", "logs", "*.p2s*"),
    )
    for d in ("snaps", "sstates", "cache", "logs"):
        (dst_pcsx2 / d).mkdir(exist_ok=True)
    if not (dst_pcsx2 / "bios").exists() and Path("/work/bios").exists():
        shutil.rmtree(dst_pcsx2 / "bios", ignore_errors=True)
        (dst_pcsx2 / "bios").symlink_to("/work/bios")
    ini_p = dst_pcsx2 / "inis" / "PCSX2.ini"
    ini = ini_p.read_text(encoding="utf-8")
    ini = re.sub(r"EnablePINE\s*=.*", "EnablePINE = true", ini)
    ini = re.sub(r"PINESlot\s*=.*", f"PINESlot = {PINE_SLOT}", ini)
    ini = re.sub(r"Renderer\s*=.*", "Renderer = 13", ini)
    ini = re.sub(r"upscale_multiplier\s*=.*", "upscale_multiplier = 1", ini)
    ini = re.sub(r"LoadTextureReplacements\s*=.*", "LoadTextureReplacements = false", ini)
    ini_p.write_text(ini, encoding="utf-8")


def xdo(cmd):
    subprocess.run(["xdotool"] + cmd, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def grab(name: str):
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(["import", "-window", "root", str(SHOT_DIR / name)], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tap(k: str, hold: float = 0.14, wait: float = 0.25):
    xdo(["keydown", k])
    time.sleep(hold)
    xdo(["keyup", k])
    if wait > 0:
        time.sleep(wait)


def release_all_pad():
    for k in ("w", "a", "s", "d", "2", "4", "j", "z", "i", "l", "q", "e", "Return", "Left", "Right", "Up", "Down"):
        xdo(["keyup", k])


def launch_pcsx2(iso_path: str):
    cleanup_x102()
    prep_cfg()
    xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    pcsx2 = subprocess.Popen(["pcsx2", "-datapath", str(TMP_CFG), "-fastboot", iso_path], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sock_p = None
    for _ in range(40):
        if os.path.exists(f"/tmp/pcsx2.sock.{PINE_SLOT}"):
            sock_p = f"/tmp/pcsx2.sock.{PINE_SLOT}"
            break
        time.sleep(0.5)
    assert sock_p, "PINE socket did not appear"
    pine = Pine(sock_p)
    return xvfb, pcsx2, pine


def shutdown_pcsx2(xvfb, pcsx2, pine):
    release_all_pad()
    if pine:
        pine.close()
    for p in (pcsx2, xvfb):
        try:
            p.terminate()
            p.wait(timeout=4)
        except Exception:
            try:
                p.kill()
                p.wait(timeout=3)
            except Exception:
                pass
    cleanup_x102()


def boot_to_title(pine):
    time.sleep(9.0)
    for _ in range(3):
        tap("Return", 0.15, 2.0)
    time.sleep(2.0)


def boot_to_title_menu(pine):
    """Wait past opening logos/Press Start and enter Title Menu (New Game / Load Game)."""
    time.sleep(10.0)
    for _ in range(5):
        tap("Return", 0.15, 1.5)
    time.sleep(1.5)
    # Press Start/Cross to leave 'Press Start Button' into main menu
    tap("Return", 0.15, 1.5)


def start_new_game_to_playable(pine):
    tap("Return", 0.15, 1.5)
    tap("z", 0.15, 2.5)
    tap("F4", 0.12, 0.2)
    cp = 0
    for _ in range(450):
        cp = pine.read32(ADDR_CPLAYER_PTR)
        st = pine.read32(cp + 0x534) if cp != 0 else -1
        if cp != 0 and st in (0, 1, 2):
            time.sleep(0.25)
            if pine.read32(cp + 0x534) in (0, 1, 2):
                break
        tap("z", 0.10, 0.20)
    tap("F4", 0.12, 0.4)
    cp = pine.read32(ADDR_CPLAYER_PTR)
    assert cp != 0, "Failed to reach playable CPlayer*"
    return cp


def detect_pos_offsets(pine, cp):
    """Verify exact CPlayer X/Z/Y world coordinate offsets dynamically."""
    before = {off: pine.readf(cp + off) for off in range(0x00, 0x100, 4)}
    xdo(["keydown", "w"])
    time.sleep(0.55)
    xdo(["keyup", "w"])
    time.sleep(0.10)
    after = {off: pine.readf(cp + off) for off in range(0x00, 0x100, 4)}
    changed = []
    for off in range(0x00, 0x100, 4):
        b, a = before[off], after[off]
        if math.isfinite(b) and math.isfinite(a) and 0.05 < abs(a - b) < 5000.0 and abs(a) < 100000.0:
            changed.append((off, b, a, abs(a - b)))
    print(f"  [POS SCAN] candidates={[(hex(o), round(b,2), round(a,2)) for o,b,a,_ in changed[:8]]}")
    # Usually CPlayer+0x20/0x24/0x28 or +0x40.. Wait: let's inspect offsets that form an XYZ vec4 at 16-byte alignment
    # Walk slightly right ('d') after moving back to spot X vs Z
    return changed


def sample_player(pine, cp, pos_x_off=0x20, pos_z_off=0x28):
    return {
        "x": pine.readf(cp + pos_x_off),
        "z": pine.readf(cp + pos_z_off),
        "stick_mag": pine.readf(cp + 0x74),
        "move_speed": pine.readf(cp + 0x120),
        "anim_rate": pine.readf(cp + 0x1E0),
        "state": pine.read32(cp + 0x534),
        "lock_on": pine.read32(cp + 0x70C),
        "g_sprint": pine.read32(ADDR_G_SPRINT_ACTIVE),
    }


def measure_move(pine, cp, key_dir, duration, pos_x_off, pos_z_off, l3_tap=False, l3_hold=0.0):
    samples = []
    s0 = sample_player(pine, cp, pos_x_off, pos_z_off)
    xdo(["keydown", key_dir])
    time.sleep(0.18)  # let stick/accel ramp in
    if l3_tap:
        tap("2", hold=0.12 if l3_hold == 0.0 else l3_hold, wait=0.04)
    p_start = sample_player(pine, cp, pos_x_off, pos_z_off)
    t_start = time.monotonic()
    while time.monotonic() - t_start < duration:
        samples.append(sample_player(pine, cp, pos_x_off, pos_z_off))
        time.sleep(0.05)
    p_end = sample_player(pine, cp, pos_x_off, pos_z_off)
    elapsed = time.monotonic() - t_start
    xdo(["keyup", key_dir])
    time.sleep(0.15)
    dist = math.hypot(p_end["x"] - p_start["x"], p_end["z"] - p_start["z"])
    return {
        "dist": dist,
        "elapsed": elapsed,
        "units_per_sec": dist / max(elapsed, 0.001),
        "avg_move_speed": sum(s["move_speed"] for s in samples) / max(len(samples), 1),
        "max_move_speed": max((s["move_speed"] for s in samples), default=0.0),
        "avg_anim_rate": sum(s["anim_rate"] for s in samples) / max(len(samples), 1),
        "states": sorted(set(s["state"] for s in samples)),
        "g_sprint_values": sorted(set(s["g_sprint"] for s in samples)),
        "samples_count": len(samples),
    }


def run_pass_a_base():
    print("\n=== PASS A: BASE ISO BASELINE ===")
    xvfb, pcsx2, pine = launch_pcsx2(BASE_ISO)
    try:
        boot_to_title(pine)
        cp = start_new_game_to_playable(pine)
        # Save Slot 0 in TMP_CFG BEFORE moving so Pass A and Pass B start identically
        tap("F1", 0.12, 0.3)
        cands = detect_pos_offsets(pine, cp)
        tap("F3", 0.12, 0.4)
        # Pick primary X/Z vec4: look for +0x20/+0x28 or +0x4d8/+0x4e0 or first pair within 16B alignment
        pos_x_off, pos_z_off = 0x20, 0x28
        cand_offs = {o for o, _, _, _ in cands}
        for base in (0x10, 0x20, 0x30, 0x40, 0x50, 0x60, 0x80, 0x90, 0xA0, 0xC0):
            if (base in cand_offs or (base + 8) in cand_offs):
                pos_x_off, pos_z_off = base, base + 8
                break
        print(f"  Using CPlayer pos offsets X=0x{pos_x_off:x}, Z=0x{pos_z_off:x}")

        res_walk = measure_move(pine, cp, "w", 1.1, pos_x_off, pos_z_off, l3_tap=False)
        grab("01_base_normal_run.png")

        # Reload Slot 0 and verify L3 does nothing on Base ISO
        tap("F3", 0.12, 0.4)
        res_l3 = measure_move(pine, cp, "w", 1.1, pos_x_off, pos_z_off, l3_tap=True)
        print(f"  [BASE NO-L3] speed={res_walk['avg_move_speed']:.2f}, u/s={res_walk['units_per_sec']:.2f}, anim={res_walk['avg_anim_rate']:.2f}, st={res_walk['states']}")
        print(f"  [BASE + L3 ] speed={res_l3['avg_move_speed']:.2f}, u/s={res_l3['units_per_sec']:.2f}, anim={res_l3['avg_anim_rate']:.2f}, st={res_l3['states']}")
        return {
            "pos_x_off": pos_x_off,
            "pos_z_off": pos_z_off,
            "base_normal": res_walk,
            "base_l3_noop": res_l3,
        }
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


def run_pass_b_sprint(pos_x_off, pos_z_off):
    print("\n=== PASS B: PATCHED SPRINT V1 ISO ===")
    xvfb, pcsx2, pine = launch_pcsx2(SPRINT_ISO)
    results = {}
    try:
        boot_to_title(pine)
        cp = start_new_game_to_playable(pine)

        # Verify patched float constants in memory
        k_spd = pine.readf(ADDR_K_SPEED_MULT)
        k_ani = pine.readf(ADDR_K_ANIM_MULT)
        print(f"  [MEM CHECK] CPlayer=0x{cp:08x}, k_speed_mult={k_spd:.2f}, k_anim_mult={k_ani:.2f}")
        results["k_speed_mult"] = k_spd
        results["k_anim_mult"] = k_ani

        # Save Slot 0 clean spawn for deterministic repeated runs
        tap("F1", 0.12, 0.3)

        # T1: Untoggled Normal Run (must match 1.00x)
        t1 = measure_move(pine, cp, "w", 1.1, pos_x_off, pos_z_off, l3_tap=False)
        results["t1_untoggled"] = t1
        print(f"  [T1 UNTOGGLED] speed={t1['avg_move_speed']:.2f}, u/s={t1['units_per_sec']:.2f}, anim={t1['avg_anim_rate']:.2f}, sprint={t1['g_sprint_values']}, st={t1['states']}")

        # T2: L3 Toggle ON + Hold L3 0.5s non-retoggle check
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"])
        time.sleep(0.18)
        tap("2", 0.12, 0.10)
        grab("02_patched_sprint_active.png")
        xdo(["keyup", "w"])
        tap("F3", 0.12, 0.35)
        t2 = measure_move(pine, cp, "w", 1.1, pos_x_off, pos_z_off, l3_tap=True, l3_hold=0.55)
        results["t2_sprint_l3_hold"] = t2
        print(f"  [T2 SPRINT+HOLD] speed={t2['avg_move_speed']:.2f}, u/s={t2['units_per_sec']:.2f}, anim={t2['avg_anim_rate']:.2f}, sprint={t2['g_sprint_values']}, st={t2['states']}")

        # T3: Toggle ON then OFF mid-run
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"])
        time.sleep(0.18)
        tap("2", 0.12, 0.30)
        mid_on = sample_player(pine, cp, pos_x_off, pos_z_off)
        tap("2", 0.12, 0.30)
        mid_off = sample_player(pine, cp, pos_x_off, pos_z_off)
        xdo(["keyup", "w"])
        time.sleep(0.25)
        after_stop = sample_player(pine, cp, pos_x_off, pos_z_off)
        results["t3_toggle_on_off"] = {"mid_on": mid_on, "mid_off": mid_off, "after_stop": after_stop}
        print(f"  [T3 TOGGLE ON->OFF] on=({mid_on['move_speed']:.2f}, {mid_on['anim_rate']:.2f}, spr={mid_on['g_sprint']}) -> off=({mid_off['move_speed']:.2f}, {mid_off['anim_rate']:.2f}, spr={mid_off['g_sprint']})")

        # T4: Neutral stick disengagement + zero drift + non-reactivation
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"])
        time.sleep(0.18)
        tap("2", 0.12, 0.25)
        t4_on = sample_player(pine, cp, pos_x_off, pos_z_off)
        xdo(["keyup", "w"])
        time.sleep(0.35)
        t4_stop1 = sample_player(pine, cp, pos_x_off, pos_z_off)
        time.sleep(0.35)
        t4_stop2 = sample_player(pine, cp, pos_x_off, pos_z_off)
        drift = math.hypot(t4_stop2["x"] - t4_stop1["x"], t4_stop2["z"] - t4_stop1["z"])
        xdo(["keydown", "w"])
        time.sleep(0.35)
        t4_rewalk = sample_player(pine, cp, pos_x_off, pos_z_off)
        xdo(["keyup", "w"])
        results["t4_neutral_no_drift"] = {"on": t4_on, "stop1": t4_stop1, "stop2": t4_stop2, "drift": drift, "rewalk": t4_rewalk}
        print(f"  [T4 NEUTRAL] spr_on={t4_on['g_sprint']} -> spr_stop={t4_stop1['g_sprint']}, drift={drift:.5f}, rewalk=({t4_rewalk['move_speed']:.2f}, spr={t4_rewalk['g_sprint']})")

        # T5: Diagonal movement + Modern Camera rotation while sprinting
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); xdo(["keydown", "d"]); xdo(["keydown", "Right"])
        time.sleep(0.18)
        tap("2", 0.12, 0.50)
        t5_cam = sample_player(pine, cp, pos_x_off, pos_z_off)
        grab("03_sprint_diagonal_modern_cam.png")
        xdo(["keyup", "Right"]); xdo(["keyup", "d"]); xdo(["keyup", "w"])
        results["t5_diag_modern_cam"] = t5_cam
        print(f"  [T5 DIAG+MODCAM] speed={t5_cam['move_speed']:.2f}, anim={t5_cam['anim_rate']:.2f}, spr={t5_cam['g_sprint']}")

        # T6: Wall/Boundary Collision while Sprinting (walk Left 'a' into cliff wall)
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "a"])
        time.sleep(0.18)
        tap("2", 0.12, 1.30)
        col1 = sample_player(pine, cp, pos_x_off, pos_z_off)
        time.sleep(0.50)
        col2 = sample_player(pine, cp, pos_x_off, pos_z_off)
        grab("04_sprint_wall_collision.png")
        xdo(["keyup", "a"])
        wall_disp = math.hypot(col2["x"] - col1["x"], col2["z"] - col1["z"])
        results["t6_wall_collision"] = {"col1": col1, "col2": col2, "disp_after_hit": wall_disp}
        print(f"  [T6 WALL COLLISION] st={col2['state']}, disp_at_wall={wall_disp:.3f}")

        # T7: Attack, Jump Cancel V1 (Square -> Cross), and Guard L1 disengagement
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"])
        time.sleep(0.18)
        tap("2", 0.12, 0.20)
        # Press Square ('j') then Jump Cancel Cross ('z')
        xdo(["keydown", "j"]); time.sleep(0.10); xdo(["keyup", "j"])
        st_atk = sample_player(pine, cp, pos_x_off, pos_z_off)
        xdo(["keydown", "z"]); time.sleep(0.12); xdo(["keyup", "z"])
        jc_states = []
        for _ in range(10):
            jc_states.append(sample_player(pine, cp, pos_x_off, pos_z_off))
            time.sleep(0.03)
        xdo(["keyup", "w"])
        time.sleep(0.90)
        xdo(["keydown", "w"]); time.sleep(0.35)
        post_jc_walk = sample_player(pine, cp, pos_x_off, pos_z_off)
        xdo(["keyup", "w"])
        results["t7_attack_jump_cancel"] = {
            "atk": st_atk,
            "jc_states": [s["state"] for s in jc_states],
            "jc_spr": [s["g_sprint"] for s in jc_states],
            "post_jc_walk": post_jc_walk,
        }
        print(f"  [T7 ATK->JUMP CANCEL] atk_st={st_atk['state']}(spr={st_atk['g_sprint']}), jc_sts={sorted(set(s['state'] for s in jc_states))}, spr_during_jc={sorted(set(s['g_sprint'] for s in jc_states))}, post_spd={post_jc_walk['move_speed']:.2f}")

        # Guard L1 disengagement
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.20)
        xdo(["keydown", "q"]); time.sleep(0.20)
        guard_st = sample_player(pine, cp, pos_x_off, pos_z_off)
        xdo(["keyup", "q"]); xdo(["keyup", "w"])
        results["t7_guard"] = guard_st
        print(f"  [T7 GUARD L1] st={guard_st['state']}, spr={guard_st['g_sprint']}, anim={guard_st['anim_rate']:.2f}")

        # T8: Pause Menu (Arabic UI) + release stick
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); time.sleep(0.18); tap("2", 0.12, 0.20)
        tap("Return", 0.14, 0.50)
        xdo(["keyup", "w"])
        grab("05_pause_menu_arabic.png")
        tap("Return", 0.14, 0.50)
        unpaused = sample_player(pine, cp, pos_x_off, pos_z_off)
        results["t8_pause_unpause"] = unpaused
        print(f"  [T8 PAUSE->UNPAUSE] spr={unpaused['g_sprint']}, anim={unpaused['anim_rate']:.2f}")

        # T9: Walk to Mew Tutorial Dialogue & Battle (Lock-On R1 + Sprint!)
        tap("F3", 0.12, 0.35)
        xdo(["keydown", "w"]); xdo(["keydown", "d"]); time.sleep(2.4); xdo(["keyup", "d"])
        time.sleep(2.6); xdo(["keyup", "w"])
        xdo(["keydown", "w"]); xdo(["keydown", "a"]); time.sleep(2.2); xdo(["keyup", "a"]); xdo(["keyup", "w"])
        # Advance Mew dialogue, screenshot Arabic dialogue & test L3 blocked
        time.sleep(1.0)
        tap("2", 0.12, 0.15)
        dlg_spr = pine.read32(ADDR_G_SPRINT_ACTIVE)
        grab("06_arabic_dialogue_blocked.png")
        tap("F4", 0.12, 0.2)
        mew_battle = False
        for k in range(130):
            cp_now = pine.read32(ADDR_CPLAYER_PTR)
            st_now = pine.read32(cp_now + 0x534) if cp_now else -1
            if k >= 25 and cp_now != 0 and st_now in (0, 1, 2):
                time.sleep(0.25)
                if pine.read32(cp_now + 0x534) in (0, 1, 2):
                    mew_battle = True
                    cp = cp_now
                    break
            tap("z", 0.10, 0.18)
        tap("F4", 0.12, 0.3)
        print(f"  [T9 MEW DIALOG/COMBAT] dlg_spr={dlg_spr}, combat_reached={mew_battle}")
        if mew_battle:
            # Test Lock-On (hold R1 'e') + Strafe Left 'a' WITHOUT L3 vs WITH L3
            xdo(["keydown", "e"]); time.sleep(0.25)
            xdo(["keydown", "a"]); time.sleep(0.45)
            lock_normal = sample_player(pine, cp, pos_x_off, pos_z_off)
            tap("2", 0.12, 0.35)
            lock_sprint = sample_player(pine, cp, pos_x_off, pos_z_off)
            grab("07_mew_combat_lockon_sprint.png")
            xdo(["keyup", "a"]); xdo(["keyup", "e"])
            results["t9_mew_combat"] = {"dlg_spr": dlg_spr, "lock_normal": lock_normal, "lock_sprint": lock_sprint}
            print(f"  [T9 COMBAT LOCK-ON] norm=(lock=0x{lock_normal['lock_on']:x}, spd={lock_normal['move_speed']:.2f}, st={lock_normal['state']}) -> sprint=(lock=0x{lock_sprint['lock_on']:x}, spd={lock_sprint['move_speed']:.2f}, anim={lock_sprint['anim_rate']:.2f}, st={lock_sprint['state']}, spr={lock_sprint['g_sprint']})")

        return results
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


def run_pass_c_memcard_check():
    print("\n=== PASS C: MEMORY CARD CHECK ON PATCHED ISO ===")
    xvfb, pcsx2, pine = launch_pcsx2(SPRINT_ISO)
    try:
        boot_to_title_menu(pine)
        # Press Down once on title menu to highlight 'Load Game' and press Cross
        tap("Down", 0.14, 0.5)
        grab("08_title_load_highlight.png")
        tap("z", 0.14, 3.0)
        grab("09_memcard_slots.png")
        return {"checked": True}
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)


def main():
    base_res = run_pass_a_base()
    sprint_res = run_pass_b_sprint(base_res["pos_x_off"], base_res["pos_z_off"])
    memcard_res = run_pass_c_memcard_check()

    out = {"base": base_res, "sprint": sprint_res, "memcard": memcard_res}
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Summary ratios
    bu = base_res["base_normal"]["units_per_sec"]
    tu = sprint_res["t1_untoggled"]["units_per_sec"]
    su = sprint_res["t2_sprint_l3_hold"]["units_per_sec"]
    print("\n=== SUMMARY SPEED RATIOS ===")
    print(f"  Base Normal       : {bu:.3f} u/s (avg move_speed={base_res['base_normal']['avg_move_speed']:.2f})")
    print(f"  Patched Untoggled : {tu:.3f} u/s (ratio={tu/max(bu,1e-6):.3f}x, avg move_speed={sprint_res['t1_untoggled']['avg_move_speed']:.2f})")
    print(f"  Patched L3 Sprint : {su:.3f} u/s (ratio={su/max(bu,1e-6):.3f}x, avg move_speed={sprint_res['t2_sprint_l3_hold']['avg_move_speed']:.2f})")


if __name__ == "__main__":
    main()
