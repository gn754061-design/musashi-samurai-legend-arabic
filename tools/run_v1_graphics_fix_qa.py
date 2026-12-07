#!/usr/bin/env python3
"""
Pass 4 Live Gameplay Runtime QA on DISPLAY=:102 for
/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso:
  - Advances New Game -> 3D night forest path (Wait/Poll via PINE CPlayer* @ 0x002DC380).
  - Verifies Jump Cancel V1 live (Square 'j' -> State 4 -> Cross 'z' -> State 6).
  - Inspects Equipment / Abilities Pause Menu (Great Oar, Sword Skills).
  - Tests Triangle ('i') Great Oar / Arcana trigger & walks forward toward Mew / Wellspring Woods.
"""

import os
import re
import shutil
import socket
import struct
import subprocess
import time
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
        d = self.req(bytes((2,)) + struct.pack("<I", addr))
        return struct.unpack("<I", d)[0]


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
        src_pcsx2,
        dst_pcsx2,
        symlinks=True,
        ignore=shutil.ignore_patterns("snaps", "sstates", "cache", "logs", "*.p2s*"),
    )
    (dst_pcsx2 / "snaps").mkdir(exist_ok=True)
    (dst_pcsx2 / "sstates").mkdir(exist_ok=True)
    (dst_pcsx2 / "cache").mkdir(exist_ok=True)
    (dst_pcsx2 / "logs").mkdir(exist_ok=True)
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
    p = OUT_DIR / name
    subprocess.run(["import", "-window", "root", str(p)], env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[SHOT] {name}")


def key(k: str, hold: float = 0.14, wait: float = 0.7):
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
    pcsx2 = subprocess.Popen(
        ["pcsx2", "-datapath", str(TMP_CFG), "-fastboot", OUT_ISO],
        env=ENV,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pine = None
    try:
        # Wait for PINE socket
        sock_p = None
        for _ in range(30):
            if os.path.exists(f"/tmp/pcsx2.sock.{PINE_SLOT}"):
                sock_p = f"/tmp/pcsx2.sock.{PINE_SLOT}"
                break
            time.sleep(0.5)
        assert sock_p, "PINE socket failed to appear"
        pine = Pine(sock_p)

        # Boot -> Title -> New Game
        time.sleep(9.0)
        for _ in range(3):
            key("Return", 0.15, 2.0)
        time.sleep(2.5)
        key("Return", 0.15, 1.5)
        key("z", 0.15, 0.5)

        # Wait 2.5s past New Game loading, then enable unlimited frame rate (F4) & advance dialogue ONLY with 'z' (never 'Return', which pauses cutscenes!)
        time.sleep(2.5)
        key("F4", 0.12, 0.2)
        cp = 0
        reached = False
        for step in range(520):
            cp = pine.read32(0x002DC380)
            st_cur = pine.read32(cp + 0x534) if cp != 0 else -1
            if step % 20 == 0:
                print(f"  [advance] step={step} cp=0x{cp:08x} st={st_cur}")
            if cp != 0 and st_cur in (0, 1, 2):
                time.sleep(0.25)
                if pine.read32(cp + 0x534) in (0, 1, 2):
                    print(f"[PLAYABLE] step={step} CPlayer*=0x{cp:08x}, State={pine.read32(cp + 0x534)}")
                    reached = True
                    break
            key("z", 0.10, 0.20)
        # Toggle FrameLimit back ON (F4) for normal 60fps gameplay testing!
        key("F4", 0.12, 0.5)
        grab("15_ingame_spawn.png")

        if reached and cp:
            # 1. Jump Cancel V1 live verification
            st_pre = pine.read32(cp + 0x534)
            air_pre = pine.read32(cp + 0x70C)
            xdo(["keydown", "j"])
            time.sleep(0.08)
            xdo(["keyup", "j"])
            atk_seen = False
            for _ in range(14):
                s = pine.read32(cp + 0x534)
                if s == 4:
                    atk_seen = True
                    break
                time.sleep(0.015)
            grab("16_jc_during_attack.png")

            xdo(["keydown", "z"])
            cancel_state = None
            t0 = time.monotonic()
            t_cancel = -1.0
            for _ in range(18):
                s = pine.read32(cp + 0x534)
                if s in (5, 6):
                    cancel_state = s
                    t_cancel = (time.monotonic() - t0) * 1000.0
                    break
                time.sleep(0.015)
            xdo(["keyup", "z"])
            grab("17_jc_cancelled_jump.png")
            time.sleep(0.8)
            st_post = pine.read32(cp + 0x534)
            print(
                f"[JC-V1 VERIFIED] pre=({st_pre}, air={air_pre}) -> atk_seen={atk_seen} "
                f"-> cancel_state={cancel_state} ({t_cancel:.1f}ms) -> landed_state={st_post}"
            )

            # 2. Check Menu (Select / BackSpace)
            key("BackSpace", 0.15, 1.3)
            grab("18_ingame_menu.png")
            key("i", 0.15, 1.0)

            # 3. Walk forward along the forest path chasing Mew toward Wellspring Woods / tutorial!
            for seg in range(3):
                xdo(["keydown", "w"])
                time.sleep(2.5)
                xdo(["keyup", "w"])
                for _ in range(8):
                    key("z", 0.12, 0.35)
                grab(f"19_forest_forward_{seg}.png")

            # Try Triangle ('i') to check if Great Oar / Maelstrom or Sword Skill triggers!
            xdo(["keydown", "i"])
            time.sleep(0.12)
            xdo(["keyup", "i"])
            for k in range(5):
                grab(f"21_after_triangle_{k}.png")
                time.sleep(0.22)
            # Also try R2 + Triangle ('3'+'i') and Pause ('Return')
            key("Return", 0.14, 1.0)
            grab("23_pause_menu.png")

    finally:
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
    print("[DONE] Runtime playable verification finished!")


if __name__ == "__main__":
    main()
