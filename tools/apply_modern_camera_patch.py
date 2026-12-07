#!/usr/bin/env python3
"""
Deterministic Native PS2 Modern Camera Controls Patch for Musashi: Samurai Legend (SLUS-20983).

Modifies ONLY the two manual right-stick camera axis instructions inside
CPlayer::exeCamRStick (VA 0x001cdc88):
  - VA 0x001cdcc4 (ELF file offset 0x000cecc4): mov.s $f21, $f0 (0x46000546) -> neg.s $f21, $f0 (0x46000547)
  - VA 0x001cdcd4 (ELF file offset 0x000cecd4): mov.s $f20, $f0 (0x46000506) -> neg.s $f20, $f0 (0x46000507)

Properties:
  - Total modified bytes: 2 bytes (2 single-bit MIPS FPU opcode changes: funct 0x06 -> 0x07)
  - Zero code caves, zero memory expansion, zero conflict with the 232-byte Arabic V2 ELF patch
  - Affects EXCLUSIVELY manual right-stick camera control (CPlayer::exeCamRStick);
    preserves left stick, dead-zone (abs.s > 0.1f), sensitivity, smoothing, clamping,
    lock-on, cutscenes, menus, HoloCard viewer, and CPlayerPad::getPadInfo untouched.
"""
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

EXPECTED_V2_ELF_SHA256 = "f36be48127b7816f"  # verified prefix of SLUS_209.83.v2_patched
ELF_LBA = 881795

PATCHES = [
    {
        "name": "Horizontal manual camera axis (m_rStickX -> $f21)",
        "func": "CPlayer::exeCamRStick",
        "va": 0x001CDCC4,
        "elf_off": 0x000CECC4,
        "orig_word": 0x46000546,  # mov.s $f21, $f0
        "new_word":  0x46000547,  # neg.s $f21, $f0
        "orig_asm": "mov.s $f21, $f0",
        "new_asm":  "neg.s $f21, $f0",
    },
    {
        "name": "Vertical manual camera axis (m_rStickY -> $f20)",
        "func": "CPlayer::exeCamRStick",
        "va": 0x001CDCD4,
        "elf_off": 0x000CECD4,
        "orig_word": 0x46000506,  # mov.s $f20, $f0
        "new_word":  0x46000507,  # neg.s $f20, $f0
        "orig_asm": "mov.s $f20, $f0",
        "new_asm":  "neg.s $f20, $f0",
    },
]

def patch_elf_bytes(elf_bytes: bytes) -> bytes:
    buf = bytearray(elf_bytes)
    for p in PATCHES:
        cur = struct.unpack_from("<I", buf, p["elf_off"])[0]
        if cur == p["new_word"]:
            raise RuntimeError(f"ELF already patched at VA 0x{p['va']:08x} (refusing double-patch)!")
        if cur != p["orig_word"]:
            raise ValueError(
                f"Unexpected instruction at VA 0x{p['va']:08x}: got 0x{cur:08x}, expected 0x{p['orig_word']:08x}"
            )
        struct.pack_into("<I", buf, p["elf_off"], p["new_word"])
    return bytes(buf)

def main():
    src_elf = Path("/work/milestones/typography_v2_approved/SLUS_209.83.v2_patched")
    dst_elf = Path("/work/staged_patches/SLUS_209.83.rc4_modern_camera")
    src_bytes = src_elf.read_bytes()
    src_sha256 = hashlib.sha256(src_bytes).hexdigest()
    assert src_sha256.startswith(EXPECTED_V2_ELF_SHA256), f"Unexpected source ELF SHA-256: {src_sha256}"

    patched_bytes = patch_elf_bytes(src_bytes)
    dst_elf.write_bytes(patched_bytes)
    dst_sha256 = hashlib.sha256(patched_bytes).hexdigest()

    # Verify exact 2-byte diff
    diffs = [(i, src_bytes[i], patched_bytes[i]) for i in range(len(src_bytes)) if src_bytes[i] != patched_bytes[i]]
    assert len(diffs) == 2, f"Expected exactly 2 changed bytes, got {len(diffs)}"
    print(f"[PASS] Patched ELF -> {dst_elf} ({len(patched_bytes)}B, exactly 2 bytes modified: {[(hex(o), hex(a), hex(b)) for o,a,b in diffs]})")
    print(f"  Source ELF SHA-256:  {src_sha256}")
    print(f"  Patched ELF SHA-256: {dst_sha256}")

    # Build experimental test ISO from validated MUSASHI_RC4.iso (never modifying MUSASHI_RC4.iso!)
    rc4_iso = Path("/work/MUSASHI_RC4.iso")
    out_iso = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/work/MUSASHI_AR_MODERN_CAMERA_TEST.iso")
    assert out_iso.name not in (
        "MUSASHI_SLUS-20983.iso", "MUSASHI_CANARY.iso", "MUSASHI_ORIGINAL_FONT_V2.iso",
        "MUSASHI_FULL_ARABIC.iso", "MUSASHI_RC1.iso", "MUSASHI_RC2.iso", "MUSASHI_RC3.iso", "MUSASHI_RC4.iso"
    ), f"Refusing to overwrite protected ISO: {out_iso}"

    print(f"Building {out_iso} from validated MUSASHI_RC4.iso + 2-byte native camera patch...")
    shutil.copyfile(rc4_iso, out_iso)
    with out_iso.open("r+b") as f:
        elf_iso_off = ELF_LBA * 0x800
        # Verify original instruction words in ISO before writing
        for p in PATCHES:
            f.seek(elf_iso_off + p["elf_off"])
            cur = struct.unpack("<I", f.read(4))[0]
            assert cur == p["orig_word"], f"ISO ELF mismatch at 0x{p['va']:08x}: 0x{cur:08x}"
            f.seek(elf_iso_off + p["elf_off"])
            f.write(struct.pack("<I", p["new_word"]))
    print(f"[PASS] Built {out_iso} ({out_iso.stat().st_size}B, exact 2-byte diff vs MUSASHI_RC4.iso)")

if __name__ == "__main__":
    main()
