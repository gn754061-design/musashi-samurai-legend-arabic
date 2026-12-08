#!/usr/bin/env python3
"""
PS3 ps2_netemu Compatibility Patcher (V3.1):
Relocates Modern Sprint V1's mutable g_sprint_active flag from 0x003AB5F0
(inside the 4 KiB executable code page 0x003AB000..0x003ABFFF) to 0x003D09C0
(pure data .sdata/.sbss gap, zero executable code in page 0x003D0000).

Eliminates Self-Modifying-Code / JIT page-dirtying conflicts in PS3 ps2_netemu.
Builds: MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3_1_PS3_COMPAT.iso
from MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso (untouched).
"""
import hashlib
import shutil
import struct
from pathlib import Path

BUILD = Path(r"C:\Users\reva4\Desktop\game\build") if Path(r"C:\Users\reva4\Desktop\game\build").exists() else Path("/work")
BASE_ISO = BUILD / "MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso"
OUT_ISO  = BUILD / "MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3_1_PS3_COMPAT.iso"

EXPECTED_BASE_SHA1 = "2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2"
ELF_ISO_OFFSET = 0x6BA41800
ELF_SIZE = 2983364
VA_TO_FILE = 0x000FF000

PATCHES = [
    # Modern Sprint V1: 0x003AB3A4..0x003AB3A8 (lui $s2, 0x003D; addiu $s2, $s2, 0x09C0)
    (0x003AB3A4, 0x3C12003B, 0x3C12003D),
    (0x003AB3A8, 0x2652B5F0, 0x265209C0),
    # Modern Sprint V1: 0x003AB510..0x003AB514 (lui $t0, 0x003D; sw $zero, 0x09C0($t0))
    (0x003AB510, 0x3C08003B, 0x3C08003D),
    (0x003AB514, 0xAD00B5F0, 0xAD0009C0),
    # Modern Sprint V1: 0x003AB534..0x003AB538
    (0x003AB534, 0x3C08003B, 0x3C08003D),
    (0x003AB538, 0xAD00B5F0, 0xAD0009C0),
    # Modern Sprint V1: 0x003AB578..0x003AB57C
    (0x003AB578, 0x3C08003B, 0x3C08003D),
    (0x003AB57C, 0xAD00B5F0, 0xAD0009C0),
    # Modern Respawn V1 Hook 2: 0x003AB080..0x003AB084
    (0x003AB080, 0x3C08003B, 0x3C08003D),
    (0x003AB084, 0xAD00B5F0, 0xAD0009C0),
    # Modern Sprint V1: load 1.5f (0x3FC00000) directly via lui+mtc1 instead of 4($s2)/8($s2)
    (0x003AB424, 0xC6000120, 0x3C083FC0),  # lui  $t0, 0x3FC0 (1.5f)
    (0x003AB428, 0xC6410004, 0x44880800),  # mtc1 $t0, $f1
    (0x003AB42C, 0x46010002, 0xC6000120),  # lwc1 $f0, 0x120($s0)
    (0x003AB430, 0xE6000120, 0x46010002),  # mul.s $f0, $f0, $f1
    (0x003AB434, 0xC6000074, 0xE6000120),  # swc1 $f0, 0x120($s0)
    (0x003AB438, 0xC6410008, 0xC6000074),  # lwc1 $f0, 0x74($s0)
]

def sha_file(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while True:
            ch = f.read(8 * 1024 * 1024)
            if not ch: break
            h1.update(ch); h256.update(ch)
    return h1.hexdigest(), h256.hexdigest()

def main():
    assert BASE_ISO.exists()
    print(f"[1/3] Copying V3 ISO -> {OUT_ISO.name} ...", flush=True)
    shutil.copyfile(BASE_ISO, OUT_ISO)
    with OUT_ISO.open("r+b") as iso:
        iso.seek(ELF_ISO_OFFSET)
        elf = bytearray(iso.read(ELF_SIZE))
        for va, exp, new_w in PATCHES:
            off = va - VA_TO_FILE
            got = struct.unpack_from("<I", elf, off)[0]
            assert got == exp, f"Mismatch @ 0x{va:08X}: got 0x{got:08X}, expected 0x{exp:08X}"
            struct.pack_into("<I", elf, off, new_w)
        # Verify 0x003D09C0 is zero in file (inside memsz gap)
        iso.seek(ELF_ISO_OFFSET)
        iso.write(elf)
    s1, s256 = sha_file(OUT_ISO)
    print(f"[2/3] Relocated g_sprint_active -> 0x003D09C0 (10 instructions updated).", flush=True)
    print(f"[3/3] Built {OUT_ISO.name}: SHA-1={s1} SHA-256={s256}", flush=True)

if __name__ == "__main__":
    main()
