#!/usr/bin/env python3
"""
Musashi: Samurai Legend (SLUS-20983) — Surgical Fix for CMemMan::reconstituteHeap() NULL-Dereference Crash
Root cause (from PCSX2 emulog.txt TLB Miss at 0x00108060/0x001080B8/0x001080D0):
  When CMemMan::reconstituteHeap() coalesces consecutive free blocks reaching m_pMallocPtr
  at a fresh zero-filled high-water mark, 0x0010805C executes `lw $t0, 8($t0)` on m_pMallocPtr
  (reading 0x00000000 instead of m_pLastAlloc at 0x002D915C), causing an infinite NULL-deref loop.

Fix:
  - Hook 0x0010805C (`j 0x003AB9A0`, delay slot 0x00108060 `addiu $a1, $a1, 0x10` unchanged).
  - Cave at 0x003AB9A0..0x003AB9CF (48 bytes in free .sndata cave):
    If $t0 == m_pMallocPtr (-0x6EA8($s2)), load $t0 = m_pLastAlloc (-0x6EA4($s2));
    otherwise load $t0 = 8($t0). Guard against $t0 == NULL -> jump safely to 0x001080DC.
"""

import hashlib
import shutil
import struct
import sys
from pathlib import Path
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_LITTLE_ENDIAN

BASE_ISO = Path(r"C:\Users\reva4\Desktop\game\build\MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA.iso")
OUT_ISO  = Path(r"C:\Users\reva4\Desktop\game\build\MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2_GAME_BOZZA_HEAP_FIX.iso")

ELF_LBA = 881795
ELF_SZ  = 2983364


def va_to_elf_off(va: int) -> int:
    return (va - 0x00100000) + 0x1000


def enc_j(target: int) -> int:
    return 0x08000000 | ((target >> 2) & 0x03FFFFFF)


def enc_lw(rt: int, rs: int, imm: int) -> int:
    return (0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def enc_bne(rs: int, rt: int, offset_insns: int) -> int:
    return (0x05 << 26) | (rs << 21) | (rt << 16) | (offset_insns & 0xFFFF)


def enc_beq(rs: int, rt: int, offset_insns: int) -> int:
    return (0x04 << 26) | (rs << 21) | (rt << 16) | (offset_insns & 0xFFFF)


def sha_pair(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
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

    # Verify original instruction at 0x0010805C is `lw $t0, 8($t0)` (0x8D080008)
    orig_w = struct.unpack_from("<I", elf, va_to_elf_off(0x0010805C))[0]
    assert orig_w == 0x8D080008, f"Unexpected word at 0x0010805C: 0x{orig_w:08X}"

    # Verify cave 0x003AB9A0..0x003AB9D0 is all zeros
    cave_off = va_to_elf_off(0x003AB9A0)
    assert all(b == 0 for b in elf[cave_off : cave_off + 0x30]), "Cave 0x003AB9A0 is not empty!"

    # Registers: $zero=0, $v0=2, $t0=8, $s2=18
    cave_words = [
        enc_lw(2, 18, -0x6EA8),   # 0x003AB9A0: lw   $v0, -0x6EA8($s2)  ; m_pMallocPtr
        enc_bne(8, 2, 3),         # 0x003AB9A4: bne  $t0, $v0, 0x003AB9B4
        0x00000000,               # 0x003AB9A8: nop
        enc_beq(0, 0, 2),         # 0x003AB9AC: b    0x003AB9B8
        enc_lw(8, 18, -0x6EA4),   # 0x003AB9B0: lw   $t0, -0x6EA4($s2)  ; m_pLastAlloc (delay slot!)
        enc_lw(8, 8, 8),          # 0x003AB9B4: lw   $t0, 8($t0)        ; normal block->prev
        enc_beq(8, 0, 3),         # 0x003AB9B8: beqz $t0, 0x003AB9C8    ; NULL guard
        0x00000000,               # 0x003AB9BC: nop
        enc_j(0x00108064),        # 0x003AB9C0: j    0x00108064         ; resume loop (0x108060 already ran!)
        0x00000000,               # 0x003AB9C4: nop
        enc_j(0x001080DC),        # 0x003AB9C8: j    0x001080DC         ; safe abort on NULL
        0x00000000,               # 0x003AB9CC: nop
    ]

    struct.pack_into("<I", elf, va_to_elf_off(0x0010805C), enc_j(0x003AB9A0))
    for i, w in enumerate(cave_words):
        struct.pack_into("<I", elf, cave_off + i * 4, w)

    # Disassemble & verify with Capstone
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_LITTLE_ENDIAN)
    print("=== Patched Hook @ 0x00108058..0x00108068 ===")
    for ins in md.disasm(bytes(elf[va_to_elf_off(0x00108058):va_to_elf_off(0x00108068)]), 0x00108058):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:8s} {ins.op_str}")
    print("\n=== Patched Cave @ 0x003AB9A0..0x003AB9D0 ===")
    for ins in md.disasm(bytes(elf[cave_off:cave_off + 48]), 0x003AB9A0):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:8s} {ins.op_str}")

    print(f"\nCopying {BASE_ISO.name} -> {OUT_ISO.name} ...")
    shutil.copyfile(BASE_ISO, OUT_ISO)
    with OUT_ISO.open("r+b") as f:
        f.seek(ELF_LBA * 0x800)
        f.write(elf)

    s1, s256 = sha_pair(OUT_ISO)
    print(f"[DONE] Output ISO: {OUT_ISO}")
    print(f"  Size:   {OUT_ISO.stat().st_size:,} bytes")
    print(f"  SHA-1:  {s1}")
    print(f"  SHA-256:{s256}")


if __name__ == "__main__":
    main()
