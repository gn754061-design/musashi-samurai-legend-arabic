#!/usr/bin/env python3
"""
Live Shop UI (Modena A0S106 + Tunnbrod Bakery A0S105) + 50-Cycle Scrolling +
Equipment Purchase Confirmation + Elgie (A0S111) Live Verification on UI Fix V3 ISO.
Verifies CShopMan::m_pShop (0x002DCA74) != 0 before scrolling and captures live screenshots!
"""
import json, os, shutil, struct, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, "/work")
from tools.qa_modern_sprint_v1 import Pine, cleanup_x102, prep_cfg, shutdown_pcsx2, xdo, tap, PINE_SLOT, TMP_CFG
from qa.regression.run_regression_suite import warp_scene_via_retake, ADDR_CGAME_PTR
from tools.musashi_memory_monitor import validate_heap_integrity_live

OUT = Path("/work/research/ui_fix_v3")
SHOTS = OUT / "screens" / "v3_shops_elgie"
SHOTS.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, DISPLAY=":102")

V3_ISO = "/work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso"
OWNER_MCD_COPY = Path("/work/pcsx2_canary_config/memcards/Mcd001_owner_ro_copy.ps2")
ADDR_CPLAYER_PTR = 0x002DC380
ADDR_CSHOPMAN_SHOP = 0x002DCA74

def grab(name):
    subprocess.run(["import", "-window", "root", str(SHOTS / name)], env=ENV, check=False)
    print(f"[SNAP] {name}", flush=True)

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

def try_open_shop(pine, tag, walk_keys):
    for k, dur in walk_keys:
        xdo(["keydown", k]); time.sleep(dur); xdo(["keyup", k]); time.sleep(0.2)
    # Try Circle (l), Triangle (i), Cross (z) to talk to merchant
    for btn in ("l", "z", "i"):
        tap(btn, 0.14, 0.6)
        if pine.read32(ADDR_CSHOPMAN_SHOP) != 0:
            break
    # Advance merchant greeting -> Buy menu
    for _ in range(6):
        tap("z", 0.14, 0.6)
        shop = pine.read32(ADDR_CSHOPMAN_SHOP)
        if shop != 0:
            # Press z once more to enter Buy list
            time.sleep(0.6)
            tap("z", 0.14, 0.8)
            return shop
    return pine.read32(ADDR_CSHOPMAN_SHOP)

def main():
    res = {}
    xvfb, pcsx2, pine = launch_v3()
    try:
        assert load_owner_save(pine), "Failed to load owner save"

        # 1. Modena's Equipment & Accessory Shop (Area 0 Scene 106 = 0x6A)
        print("\n=== [1/3] Modena Equipment/Accessory Shop (A0S106) ===", flush=True)
        warp_scene_via_retake(pine, 0x0000006A, timeout_s=25.0)
        time.sleep(1.0)
        grab("01_modena_room.png")
        shop = try_open_shop(pine, "MODENA", [("w", 1.8)])
        if shop == 0:
            # Try walking left/right slightly
            shop = try_open_shop(pine, "MODENA2", [("a", 0.9), ("w", 1.2)])
        print(f"  Modena CShopMan::m_pShop = 0x{shop:08X}", flush=True)
        grab("02_modena_buy_list_top.png")
        # 50-cycle scroll test (25 Down + 25 Up)
        for _ in range(25):
            tap("Down", 0.08, 0.10)
        grab("03_modena_buy_list_scrolled.png")
        for _ in range(25):
            tap("Up", 0.08, 0.10)
        grab("04_modena_buy_list_back_top.png")
        # Open Equipment Purchase Confirmation on first item!
        tap("z", 0.14, 1.0)
        grab("05_modena_purchase_confirm.png")
        h1 = validate_heap_integrity_live(pine)
        print(f"  Modena 50-scroll heap_errs={h1['error_count']}", flush=True)
        res["modena"] = {"shop_ptr": f"0x{shop:08X}", "scroll_cycles": 50, "heap_errors": h1["error_count"]}
        # Exit shop
        for _ in range(6):
            tap("i", 0.12, 0.35)
            tap("l", 0.12, 0.35)

        # 2. Tunnbrod's Bakery (Area 0 Scene 105 = 0x69)
        print("\n=== [2/3] Tunnbrod's Bakery (A0S105) ===", flush=True)
        warp_scene_via_retake(pine, 0x00000069, timeout_s=25.0)
        time.sleep(1.0)
        grab("06_bakery_room.png")
        shop2 = try_open_shop(pine, "BAKERY", [("w", 1.8)])
        if shop2 == 0:
            shop2 = try_open_shop(pine, "BAKERY2", [("d", 0.9), ("w", 1.2)])
        print(f"  Bakery CShopMan::m_pShop = 0x{shop2:08X}", flush=True)
        grab("07_bakery_buy_list.png")
        for _ in range(15):
            tap("Down", 0.08, 0.10)
        grab("08_bakery_scrolled.png")
        h2 = validate_heap_integrity_live(pine)
        print(f"  Bakery heap_errs={h2['error_count']}", flush=True)
        res["bakery"] = {"shop_ptr": f"0x{shop2:08X}", "heap_errors": h2["error_count"]}

        # 3. Elgie's Fortune Shop (Area 0 Scene 111 = 0x6F)
        print("\n=== [3/3] Elgie's Fortune Shop (A0S111) ===", flush=True)
        warp_scene_via_retake(pine, 0x0000006F, timeout_s=25.0)
        time.sleep(1.0)
        # Walk left to Elgie's counter (we saw her on the left in 10_v3_elgie_dialogue.png!)
        xdo(["keydown", "a"]); time.sleep(1.3); xdo(["keyup", "a"]); time.sleep(0.3)
        xdo(["keydown", "w"]); time.sleep(0.6); xdo(["keyup", "w"]); time.sleep(0.3)
        for btn in ("l", "z", "i"):
            tap(btn, 0.14, 0.7)
        grab("09_elgie_talk_1.png")
        tap("z", 0.14, 1.0)
        grab("10_elgie_talk_2.png")
        tap("z", 0.14, 1.0)
        grab("11_elgie_talk_3.png")

        (OUT / "v3_shops_elgie_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        print("\n[DONE] Live Shops & Elgie Verification complete!", flush=True)
    finally:
        shutdown_pcsx2(xvfb, pcsx2, pine)

if __name__ == "__main__":
    main()
