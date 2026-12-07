#!/usr/bin/env python3
"""
Pass 6 Live Gameplay Walkthrough Probe on DISPLAY=:102:
Walks around Mew / over the island-bridge in the opening night forest path
to reach the chest / lantern exit, area transition Loading Screen, Tutorial Fight,
or Great Oar unlock (Maelstrom الدوامة) in MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso.
Strictly isolated on DISPLAY=:102 / PINESlot=28015.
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
        key("F4", 0.12, 0.4)

        # Look at minimap in 19_forest_forward_1: starting at south path facing North toward Mew.
        # Move NE: hold 'w' + 'd' slightly to go right of Mew onto the East bridge across the pond!
        xdo(["keydown", "w"]); xdo(["keydown", "d"]); time.sleep(2.4); xdo(["keyup", "d"]); xdo(["keyup", "w"])
        grab("30_east_bank.png")
        # Walk north across east bridge ('w' 2.8s)
        xdo(["keydown", "w"]); time.sleep(2.8); xdo(["keyup", "w"])
        grab("31_north_bank.png")
        # Now go left ('a'+'w') toward the two stone lanterns & chest, tapping 'z' if dialogue triggers
        xdo(["keydown", "w"]); xdo(["keydown", "a"]); time.sleep(2.2); xdo(["keyup", "a"]); xdo(["keyup", "w"])
        grab("32_near_lanterns.png")
        # Wait/advance through Mew dialogue until combat playable (up to 45s in F4 mode), then test Great Oar Maelstrom!
        key("F4", 0.12, 0.2)
        for k in range(130):
            cp_now = pine.read32(0x002DC380)
            st_now = pine.read32(cp_now + 0x534) if cp_now else -1
            if k >= 25 and cp_now != 0 and st_now in (0, 1, 2):
                time.sleep(0.25)
                if pine.read32(cp_now + 0x534) in (0, 1, 2):
                    print(f"[MEW TUTORIAL PLAYABLE] k={k} cp=0x{cp_now:08x} st={st_now}")
                    break
            key("z", 0.10, 0.18)
        key("F4", 0.12, 0.4)
        grab("36_mew_battle_ready.png")

        # Trigger Great Oar Maelstrom ('i' Triangle / 'l' Circle / check Equipment HUD!)
        for idx in range(3):
            xdo(["keydown", "i"]); time.sleep(0.15); xdo(["keyup", "i"])
            for b in range(6):
                grab(f"37_maelstrom_try_{idx}_{b}.png")
                time.sleep(0.18)
            xdo(["keydown", "l"]); time.sleep(0.15); xdo(["keyup", "l"])
            time.sleep(0.35)
            # Also try attacking ('j') or '3'+'i' in case tutorial needs attack first
            xdo(["keydown", "j"]); time.sleep(0.12); xdo(["keyup", "j"])
            time.sleep(0.35)
        # Advance in case tutorial ends after Great Oar!
        for k in range(25):
            key("z", 0.10, 0.25)
        grab("38_after_mew_battle.png")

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
    print("[DONE] Walk Forward Probe Finished!")


if __name__ == "__main__":
    main()
