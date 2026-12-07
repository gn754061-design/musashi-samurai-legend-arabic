#!/usr/bin/env python3
"""
Build Isolated Diagnostic Candidate: MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso
Derived strictly from MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA_HEAP_FIX.iso.
Changes ONLY 2 instructions (8 bytes) restoring original retail heap limit 0x01FC0000:
  - 0x00107048 (CMemMan::_initHeap+0x10):      lui $v0, 0x01FF -> lui $v0, 0x01FC
  - 0x001084AC (CMemMan::freeAllSpadRam+0x34): lui $a1, 0x01FF -> lui $a1, 0x01FC
Retains 100% of everything else (48-byte 0x0010805C NULL fix, 0x00101EF4 recovery call,
Arabic localization, GAME-BOZZA credit, Modern Camera, Jump Cancel, Sprint, Respawn, UI Fixes).
"""

import hashlib
import shutil
import struct
from pathlib import Path
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN

BASE_ISO = Path(r"C:\Users\reva4\Desktop\game\build\MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA_HEAP_FIX.iso")
OUT_ISO  = Path(r"C:\Users\reva4\Desktop\game\build\MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso")

ELF_LBA = 881795
ELF_SZ  = 2983364


def va_to_off(va: int) -> int:
    return (va - 0x00100000) + 0x1000


def sha_pair(p: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with p.open("rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h1.update(b)
            h256.update(b)
    return h1.hexdigest(), h256.hexdigest()


def main():
    assert BASE_ISO.exists(), f"Missing base ISO: {BASE_ISO}"
    with BASE_ISO.open("rb") as f:
        f.seek(ELF_LBA * 0x800)
        elf = bytearray(f.read(ELF_SZ))

    # Verify exact current instructions at 0x00107048 and 0x001084AC
    w1 = struct.unpack_from("<I", elf, va_to_off(0x00107048))[0]
    w2 = struct.unpack_from("<I", elf, va_to_off(0x001084AC))[0]
    w_hook = struct.unpack_from("<I", elf, va_to_off(0x0010805C))[0]
    w_oom  = struct.unpack_from("<I", elf, va_to_off(0x00101EF4))[0]
    assert w1 == 0x3C0201FF, f"Unexpected 0x00107048: 0x{w1:08X}"
    assert w2 == 0x3C0501FF, f"Unexpected 0x001084AC: 0x{w2:08X}"
    assert w_hook == 0x080EAE68, f"Missing NULL fix hook: 0x{w_hook:08X}"
    assert w_oom  == 0x0C041FE0, f"Missing OOM jal 0x107F80: 0x{w_oom:08X}"

    # Restore ONLY the two heap-limit constants to 0x01FC0000
    struct.pack_into("<I", elf, va_to_off(0x00107048), 0x3C0201FC)
    struct.pack_into("<I", elf, va_to_off(0x001084AC), 0x3C0501FC)

    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    for va in (0x00107048, 0x001084AC, 0x00101EF4, 0x0010805C):
        ins = list(md.disasm(bytes(elf[va_to_off(va):va_to_off(va)+4]), va))[0]
        print(f"  0x{va:08X}: {ins.mnemonic:8s} {ins.op_str}")

    shutil.copyfile(BASE_ISO, OUT_ISO)
    with OUT_ISO.open("r+b") as f:
        f.seek(ELF_LBA * 0x800)
        f.write(elf)

    s1, s256 = sha_pair(OUT_ISO)
    print(f"[DONE] Diagnostic ISO: {OUT_ISO}")
    print(f"  Size:   {OUT_ISO.stat().st_size:,} bytes")
    print(f"  SHA-1:  {s1}")
    print(f"  SHA-256:{s256}")


if __name__ == "__main__":
    main()
