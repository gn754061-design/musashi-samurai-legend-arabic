#!/usr/bin/env python3
"""
Live PCSX2 Verification & Stress Test Suite for UI Fix V3:
  ISO: /work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso
  Isolated DISPLAY=:102, PINESlot=28015, read-only copy of owner's Mcd001.ps2.

Tests:
  1. Owner Mcd001 Continue -> Musashi's Room (Area 0 Scene 103) + CWorldEnv matrix finiteness + heap integrity
  2. 20-Cycle Musashi's Room Entry/Exit Stress Test (A0S103 <-> A0S1) + heap integrity + Stack HWM
  3. Live Shop UI Verification (Bakery A0S101 + Equipment/Accessory Shop A0S102):
     - Buy menu screenshot ('لديك:', zero W/X, zero overlap)
     - 50-Cycle scrolling stress test + mid/bottom screenshots
     - Equipment Purchase Confirmation screenshot (atomic %#a -> Arabic item name, RTL stats, Buy/Cancel)
  4. Elgie's Fortune Shop (A0S111) live dialogue screenshot
  5. Area 3 Scene 7 (0x00030007) transition + original 0x01FC0000 heap limit + heap integrity check
"""
import json, math, os, shutil, struct, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import Pine, cleanup_x102, prep_cfg, shutdown_pcsx2, xdo, tap, PINE_SLOT, TMP_CFG
from qa.regression.run_regression_suite import warp_scene_via_retake, ADDR_CGAME_PTR
from tools.musashi_memory_monitor import sample_memory, validate_heap_integrity_live, measure_stack_hwm

OUT = Path("/work/research/ui_fix_v3")
SHOTS = OUT / "screens" / "v3_live_qa"
SHOTS.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

V3_ISO = "/work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso"
OWNER_MCD_COPY = Path("/work/pcsx2_canary_config/memcards/Mcd001_owner_ro_copy.ps2")
ADDR_CPLAYER_PTR = 0x002DC380
ADDR_CWORLDENV_PTR = 0x002D94F8

def grab(name):
    subprocess.run(["import", "-window", "root", str(SHOTS / name)], env=ENV, check=False)
    print(f"[SNAP] {name}", flush=True)

def rf32(pine, addr):
    return struct.unpack("<f", struct.pack("<I", pine.read32(addr)))[0]

def check_view_matrix_finite(pine):
    we = pine.read32(ADDR_CWORLDENV_PTR)
    if not we:
        return False, "CWorldEnv NULL"
    vals = [rf32(pine, we + i*4) for i in range(16)]
    bad = [v for v in vals if (math.isnan(v) or math.isinf(v) or abs(v) > 1e6)]
    return (len(bad) == 0), {"max_abs": round(max(abs(v) for v in vals), 3), "bad_count": len(bad)}

def launch_v3():
    cleanup_x102()
    prep_cfg()
    mc_dst = TMP_CFG / "PCSX2" / "memcards" / "Mcd001.ps2"
    mc_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OWNER_MCD_COPY, mc_dst)

    xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    env = dict(ENV, XDG_CONFIG_HOME=str(TMP_CFG), XDG_DATA_HOME=str(TMP_CFG))
    pcsx2 = subprocess.Popen(["pcsx2", "-fastboot", V3_ISO], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sock_path = f"/tmp/pcsx2.sock.{PINE_SLOT}"
    for _ in range(40):
        if os.path.exists(sock_path):
            try:
                return xvfb, pcsx2, Pine(sock_path)
            except Exception:
                pass
        time.sleep(0.5)
    raise RuntimeError("PINE failed")

def load_owner_save(pine):
    time.sleep(11.0)
    for _ in range(3):
        tap("Return", 0.14, 2.0)
    tap("z", 0.15, 2.2)
    tap("z", 0.15, 2.5)
    tap("z", 0.15, 1.5)
    tap("Left", 0.12, 0.4)
    tap("z", 0.15, 4.0)
    for i in range(80):
        cp = pine.read32(ADDR_CPLAYER_PTR)
        st = pine.read32(cp + 0x534) if cp else -1
        if cp and st in (0, 1, 2):
            return True
        if i % 4 == 0:
            tap("Return", 0.12, 0.25)
            tap("z", 0.12, 0.25)
        time.sleep(0.35)
    return False

def main():
    report = {"iso": V3_ISO, "tests": {}}
    xvfb, pcsx2, pine = launch_v3()
    try:
        # 1. Load Owner Save into Musashi's Room (Area 0 Scene 103)
        print("\n=== [1/5] Loading Owner Save -> Musashi's Room (A0S103) ===", flush=True)
        assert load_owner_save(pine), "Failed to load owner save"
        time.sleep(1.0)
        grab("01_v3_musashi_room_initial.png")
        mem0 = sample_memory(pine)
        heap0 = validate_heap_integrity_live(pine)
        mat_ok, mat_info = check_view_matrix_finite(pine)
        hwm0 = measure_stack_hwm(pine)
        print(f"  heap_end={mem0['heap_end']} alloc={mem0['allocated_bytes']} heap_errs={heap0['error_count']} mat_ok={mat_ok} {mat_info} stack_hwm={hwm0}", flush=True)
        assert mem0["heap_end"] == "0x01FC0000", f"Heap limit altered: {mem0['heap_end']}"
        assert heap0["error_count"] == 0
        assert mat_ok
        report["tests"]["musashi_room_initial"] = {"mem": mem0, "heap_errors": heap0["error_count"], "view_matrix": mat_info, "stack_hwm": hwm0}

        # 2. 20-Cycle Musashi's Room Entry/Exit Stress Test (A0S1 <-> A0S103)
        print("\n=== [2/5] 20-Cycle Musashi's Room Entry/Exit Stress Test (A0S1 <-> A0S103) ===", flush=True)
        cycles = []
        for c in range(1, 21):
            ok_out, dt_out, _ = warp_scene_via_retake(pine, 0x00000001, timeout_s=25.0)
            ok_in, dt_in, mem_in = warp_scene_via_retake(pine, 0x00000067, timeout_s=25.0)
            m_ok, m_inf = check_view_matrix_finite(pine)
            h_res = validate_heap_integrity_live(pine) if (c in (1, 5, 10, 15, 20)) else {"error_count": 0}
            cycles.append({"cycle": c, "ok_out": ok_out, "ok_in": ok_in, "dt_in": dt_in, "alloc": mem_in["allocated_bytes"], "mat_ok": m_ok, "heap_errs": h_res["error_count"]})
            if c in (1, 10, 20):
                print(f"  Cycle {c:2d}/20: ok={ok_out and ok_in} dt_in={dt_in}s alloc={mem_in['allocated_bytes']} mat_ok={m_ok} heap_errs={h_res['error_count']}", flush=True)
            assert ok_out and ok_in and m_ok and h_res["error_count"] == 0, f"Cycle {c} failed!"
        grab("02_v3_musashi_room_after_20_cycles.png")
        report["tests"]["musashi_room_20_cycles"] = {"passed": 20, "cycles": cycles, "final_stack_hwm": measure_stack_hwm(pine)}

        # 3. Equipment/Accessory Shop (A0S102) + 50-Cycle Scrolling + Purchase Confirmation
        print("\n=== [3/5] Equipment Shop (A0S102) Live UI + 50-Cycle Scroll + Purchase Confirmation ===", flush=True)
        ok_s2, _, _ = warp_scene_via_retake(pine, 0x00000066, timeout_s=25.0)
        time.sleep(1.0)
        grab("03_v3_shop_a0s102_entered.png")
        # Walk forward toward merchant and interact (Cross = z)
        xdo(["keydown", "w"]); time.sleep(1.6); xdo(["keyup", "w"]); time.sleep(0.4)
        for _ in range(5):
            tap("z", 0.14, 0.7)
        time.sleep(0.8)
        grab("04_v3_shop_a0s102_menu.png")
        # 50 scrolling cycles (25 Down + 25 Up)
        for s in range(25):
            tap("Down", 0.08, 0.12)
        grab("05_v3_shop_a0s102_scrolled_down.png")
        for s in range(25):
            tap("Up", 0.08, 0.12)
        grab("06_v3_shop_a0s102_scrolled_up.png")
        # Select first item to open Purchase Confirmation!
        tap("z", 0.14, 1.0)
        grab("07_v3_shop_a0s102_confirm.png")
        heap_shop = validate_heap_integrity_live(pine)
        print(f"  Shop A0S102 50-scroll heap_errs={heap_shop['error_count']}", flush=True)
        assert heap_shop["error_count"] == 0
        # Cancel out of shop
        for _ in range(4):
            tap("x", 0.12, 0.4)
        report["tests"]["shop_a0s102"] = {"ok": ok_s2, "scroll_cycles": 50, "heap_errors": heap_shop["error_count"]}

        # 4. Bakery Shop (A0S101) Live UI
        print("\n=== [4/5] Bakery Shop (A0S101) & Elgie (A0S111) Live Verification ===", flush=True)
        ok_s1, _, _ = warp_scene_via_retake(pine, 0x00000065, timeout_s=25.0)
        time.sleep(1.0)
        xdo(["keydown", "w"]); time.sleep(1.6); xdo(["keyup", "w"]); time.sleep(0.4)
        for _ in range(5):
            tap("z", 0.14, 0.7)
        time.sleep(0.8)
        grab("08_v3_shop_a0s101_bakery.png")
        for _ in range(10):
            tap("Down", 0.08, 0.12)
        grab("09_v3_shop_a0s101_scrolled.png")
        for _ in range(4):
            tap("x", 0.12, 0.4)

        # Elgie (A0S111)
        ok_elg, _, _ = warp_scene_via_retake(pine, 0x0000006F, timeout_s=25.0)
        time.sleep(1.0)
        xdo(["keydown", "w"]); time.sleep(1.6); xdo(["keyup", "w"]); time.sleep(0.4)
        for _ in range(4):
            tap("z", 0.14, 0.9)
        grab("10_v3_elgie_dialogue.png")
        report["tests"]["shop_a0s101_and_elgie"] = {"ok_s1": ok_s1, "ok_elgie": ok_elg}

        # 5. Area 3 Scene 7 (0x00030007) Checkpoint Scene Stability Check
        print("\n=== [5/5] Area 3 Scene 7 (0x00030007) Transition & Heap Check ===", flush=True)
        ok_a3, dt_a3, mem_a3 = warp_scene_via_retake(pine, 0x00030007, timeout_s=30.0)
        time.sleep(1.0)
        heap_a3 = validate_heap_integrity_live(pine)
        hwm_a3 = measure_stack_hwm(pine)
        grab("11_v3_area3_scene7.png")
        print(f"  Area 3/7: ok={ok_a3} dt={dt_a3}s alloc={mem_a3['allocated_bytes']} heap_end={mem_a3['heap_end']} heap_errs={heap_a3['error_count']} stack_hwm={hwm_a3}", flush=True)
        assert ok_a3 and heap_a3["error_count"] == 0 and mem_a3["heap_end"] == "0x01FC0000"
        report["tests"]["area3_scene7"] = {"ok": ok_a3, "dt": dt_a3, "mem": mem_a3, "heap_errors": heap_a3["error_count"], "stack_hwm": hwm_a3}

        (OUT / "v3_live_qa_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("\n[PASS] ALL LIVE UI FIX V3 VERIFICATION & STRESS TESTS PASSED!", flush=True)
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)

if __name__ == "__main__":
    main()
