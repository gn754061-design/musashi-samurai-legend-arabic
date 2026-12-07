#!/usr/bin/env python3
"""
Pass 5 Live Gameplay Probe on DISPLAY=:102 for
/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso:
  1. Opens Equipment (المعدات) and Abilities (المهارات) Pause menus.
  2. Verifies Modern Camera RUp/RDown response.
  3. Crosses the night forest bridge toward the next zone / chest / lantern exit,
     capturing area-transition Loading Screen (SY5000) and Wellspring Woods (st1.tm2)
     if triggered, plus testing Circle ('l') and Triangle ('i') Great Oar actions.
"""

import os, re, shutil, socket, struct, subprocess, time
from pathlib import Path

OUT_ISO = "/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso"
SRC_CFG = Path("/work/pcsx2_canary_config")
TMP_CFG = Path("/tmp/pcsx2_v1_qa_dp")
OUT_DIR = Path("/work/reports/GRAPHICS_FIX_EVIDENCE")
PINE_SLOT = 28015
ENV = dict(os.environ, DISPLAY=":102")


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
    subprocess.run(["import", "-window", "root", str(OUT_DIR / name)], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[SHOT] {name}")


def key(k: str, hold: float = 0.14, wait: float = 0.5):
    xdo(["keydown", k])
    time.sleep(hold)
    xdo(["keyup", k])
    time.sleep(wait)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cleanup_x102()
    prep_cfg()
    xvfb = subprocess.Popen(["Xvfb", ":102", "-screen", "0", "1024x768x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.2)
    pcsx2 = subprocess.Popen(["pcsx2", "-datapath", str(TMP_CFG), "-fastboot", OUT_ISO], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pine = None
    try:
        sock_p = None
        for _ in range(30):
            if os.path.exists(f"/tmp/pcsx2.sock.{PINE_SLOT}"):
                sock_p = f"/tmp/pcsx2.sock.{PINE_SLOT}"
                break
            time.sleep(0.5)
        pine = Pine(sock_p)

        time.sleep(9.0)
        for _ in range(3):
            key("Return", 0.15, 2.0)
        time.sleep(2.5)
        key("Return", 0.15, 1.5)
        key("z", 0.15, 2.5)

        key("F4", 0.12, 0.2)
        cp = 0
        for step in range(450):
            cp = pine.read32(0x002DC380)
            st_cur = pine.read32(cp + 0x534) if cp != 0 else -1
            if cp != 0 and st_cur in (0, 1, 2):
                time.sleep(0.25)
                if pine.read32(cp + 0x534) in (0, 1, 2):
                    print(f"[PLAYABLE] step={step} cp=0x{cp:08x}")
                    break
            key("z", 0.10, 0.20)
        key("F4", 0.12, 0.5)

        # 1. Open Pause Menu -> Equipment -> Abilities
        key("Return", 0.14, 1.0)
        key("Down", 0.12, 0.4)
        key("z", 0.14, 1.0)
        grab("24_menu_equip.png")
        key("i", 0.14, 0.8)
        key("Down", 0.12, 0.4)
        key("z", 0.14, 1.0)
        grab("25_menu_skills.png")
        key("i", 0.14, 0.8)
        key("Return", 0.14, 0.8)

        # 2. Modern Camera check (RUp 't' vs RDown 'g')
        xdo(["keydown", "t"]); time.sleep(0.7); xdo(["keyup", "t"]); time.sleep(0.2)
        grab("26_cam_up.png")
        xdo(["keydown", "g"]); time.sleep(1.2); xdo(["keyup", "g"]); time.sleep(0.2)
        grab("27_cam_down.png")

        # 3. Walk across river bridge to exit toward Wellspring Woods / Antheum intro!
        # First turn slightly left onto bridge on the minimap (w 1.6s, a 0.8s, w 4.5s)
        xdo(["keydown", "w"]); time.sleep(1.5); xdo(["keyup", "w"])
        xdo(["keydown", "a"]); time.sleep(0.7); xdo(["keyup", "a"])
        xdo(["keydown", "w"]); time.sleep(3.5); xdo(["keyup", "w"])
        grab("28_bridge_run_0.png")
        xdo(["keydown", "d"]); time.sleep(0.8); xdo(["keyup", "d"])
        xdo(["keydown", "w"]); time.sleep(4.0); xdo(["keyup", "w"])
        for _ in range(10):
            key("z", 0.12, 0.3)
        for k in range(6):
            grab(f"29_zone_advance_{k}.png")
            time.sleep(0.7)
            key("z", 0.12, 0.3)

    finally:
        if pine:
            pine.close()
        for p in (pcsx2, xvfb):
            try:
                p.terminate(); p.wait(timeout=4)
            except Exception:
                try:
                    p.kill(); p.wait(timeout=3)
                except Exception:
                    pass
        cleanup_x102()
    print("[DONE] Stage 1 / Menu / Camera Probe Finished!")


if __name__ == "__main__":
    main()
