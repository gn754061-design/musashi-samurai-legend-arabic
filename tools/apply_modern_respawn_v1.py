#!/usr/bin/env python3
"""
Musashi: Samurai Legend (SLUS-20983) — Modern Respawn V1 Patcher
Builds MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso
from the verified Sprint V1 base ISO without modifying the base ISO.

Architecture: Native Area-Entry Smart Checkpoint Expansion (Approach A+B Hybrid)
  - Hook 1 (0x0024EF3C -> 0x003AB000): Expands CGame::preSetupAtel auto-anchor to all
    safe Area 1..6 sub-areas and story boss rooms (excluding Area 0 Town/Duel, Area 7
    Arena, RideAndSlash Area 1 Scene 3/17, and already-anchored scenes so physical
    EF2230 Checkpoint Crystals and retry counters are never clobbered).
  - Hook 2 (0x0024E798 -> 0x003AB080): Preserves rolled-back CGameWork(1, 0) (prev_scene)
    on non-crystal Area 1..6 retakes (except 0x7F/0x80 Town departures) so sub-area ATEL
    scripts spawn Musashi cleanly at the exact entrance door, and clears Modern Sprint V1
    g_sprint_active (0x003AB5F0 = 0) on every retake.
"""

import hashlib
import shutil
import struct
import sys
from pathlib import Path
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS64, CS_MODE_LITTLE_ENDIAN

BASE_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso")
OUT_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso")

EXPECTED_BASE_SIZE = 1829896192
EXPECTED_BASE_SHA1 = "f958c0655954b1fa5a19ec5dbffe7c6b64e0220b"

ELF_ISO_OFFSET = 0x6BA41800
ELF_SIZE = 2983364
VA_TO_FILE = 0x000FF000

# MIPS register numbers
ZERO = 0
V0, V1 = 2, 3
A0, A1, A2, A3 = 4, 5, 6, 7
T0, T1, T2 = 8, 9, 10
S0, S1, S2, S3, S4 = 16, 17, 18, 19, 20

# MIPS instruction encoders
def NOP(): return 0x00000000
def J(target): return (0x02 << 26) | ((target >> 2) & 0x03FFFFFF)
def JAL(target): return (0x03 << 26) | ((target >> 2) & 0x03FFFFFF)
def BEQ(rs, rt, pc, target): return (0x04 << 26) | (rs << 21) | (rt << 16) | (((target - (pc + 4)) >> 2) & 0xFFFF)
def BNE(rs, rt, pc, target): return (0x05 << 26) | (rs << 21) | (rt << 16) | (((target - (pc + 4)) >> 2) & 0xFFFF)
def BLEZ(rs, pc, target): return (0x06 << 26) | (rs << 21) | (((target - (pc + 4)) >> 2) & 0xFFFF)
def ADDIU(rt, rs, imm): return (0x09 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def SLTI(rt, rs, imm): return (0x0A << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def LUI(rt, imm): return (0x0F << 26) | (rt << 16) | (imm & 0xFFFF)
def LH(rt, imm, rs): return (0x21 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def LW(rt, imm, rs): return (0x23 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def SW(rt, imm, rs): return (0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def SRL(rd, rt, sa): return (rt << 16) | (rd << 11) | (sa << 6) | 0x02
def MOVE(rd, rs): return (rs << 21) | (ZERO << 16) | (rd << 11) | 0x2D  # daddu rd, rs, zero

def build_cave_hook1(base=0x003AB000):
    do_anchor = base + 0x40
    skip_anchor = base + 0x48
    ins = [
        BNE(S1, ZERO, base + 0x00, do_anchor),      # 0x00: bnez $s1, do_anchor
        LH(T0, 0xEE, S0),                           # 0x04: lh $t0, 0xee($s0) (cur_area)
        BLEZ(T0, base + 0x08, skip_anchor),         # 0x08: blez $t0, skip_anchor (Area 0)
        SLTI(T1, T0, 7),                            # 0x0C: slti $t1, $t0, 7
        BEQ(T1, ZERO, base + 0x10, skip_anchor),    # 0x10: beqz $t1, skip_anchor (Area >= 7)
        LW(T1, 0xEC, S0),                           # 0x14: lw $t1, 0xec($s0) (cur_area_scene)
        LW(T2, 0xF0, S0),                           # 0x18: lw $t2, 0xf0($s0) (anchor_area_scene)
        BEQ(T1, T2, base + 0x1C, skip_anchor),      # 0x1C: beq $t1, $t2, skip_anchor (same scene)
        LH(T2, 0xEC, S0),                           # 0x20: lh $t2, 0xec($s0) (cur_scene)
        ADDIU(V0, ZERO, 1),                         # 0x24: li $v0, 1
        BNE(T0, V0, base + 0x28, do_anchor),        # 0x28: bne $t0, 1, do_anchor
        ADDIU(V0, ZERO, 3),                         # 0x2C: li $v0, 3 (RideAndSlash 1)
        BEQ(T2, V0, base + 0x30, skip_anchor),      # 0x30: beq $t2, 3, skip_anchor
        ADDIU(V0, ZERO, 17),                        # 0x34: li $v0, 17 (RideAndSlash 2)
        BEQ(T2, V0, base + 0x38, skip_anchor),      # 0x38: beq $t2, 17, skip_anchor
        NOP(),                                      # 0x3C: nop
        # do_anchor (0x40):
        J(0x0024EF44),                              # 0x40: j 0x0024EF44 (CGame::setAnchor(0))
        NOP(),                                      # 0x44: nop
        # skip_anchor (0x48):
        J(0x0024EF4C),                              # 0x48: j 0x0024EF4C (skip setAnchor)
        NOP(),                                      # 0x4C: nop
    ]
    return ins

def build_cave_hook2(base=0x003AB080):
    vanilla_zero = base + 0x44
    crystal_retake = base + 0x4C
    ins = [
        LUI(T0, 0x003B),                            # 0x00: lui $t0, 0x003B
        SW(ZERO, -0x4A10, T0),                      # 0x04: sw $zero, -0x4A10($t0) -> 0x003AB5F0 = 0
        BNE(V0, ZERO, base + 0x08, crystal_retake), # 0x08: bnez $v0, crystal_retake
        SRL(T0, S4, 16),                            # 0x0C: srl $t0, $s4, 16 (next_area)
        BLEZ(T0, base + 0x10, vanilla_zero),        # 0x10: blez $t0, vanilla_zero (Area 0)
        SLTI(T1, T0, 7),                            # 0x14: slti $t1, $t0, 7
        BEQ(T1, ZERO, base + 0x18, vanilla_zero),   # 0x18: beqz $t1, vanilla_zero (Area >= 7)
        ADDIU(A0, ZERO, 1),                         # 0x1C: li $a0, 1
        JAL(0x00252908),                            # 0x20: jal CGameWork::getInt(1, 0)
        MOVE(A1, ZERO),                             # 0x24: move $a1, $zero
        ADDIU(T0, ZERO, 0x7F),                      # 0x28: li $t0, 0x7F (Town)
        BEQ(V0, T0, base + 0x2C, vanilla_zero),     # 0x2C: beq $v0, 0x7F, vanilla_zero
        ADDIU(T0, ZERO, 0x80),                      # 0x30: li $t0, 0x80 (Town)
        BEQ(V0, T0, base + 0x34, vanilla_zero),     # 0x34: beq $v0, 0x80, vanilla_zero
        NOP(),                                      # 0x38: nop
        J(0x0024E7B0),                              # 0x3C: j 0x0024E7B0 (setInt(1, 0, $a2))
        MOVE(A2, V0),                               # 0x40: move $a2, $v0 (preserved prev_scene!)
        # vanilla_zero (0x44):
        J(0x0024E7B0),                              # 0x44: j 0x0024E7B0
        MOVE(A2, S0),                               # 0x48: move $a2, $s0 (0)
        # crystal_retake (0x4C):
        J(0x0024E7A0),                              # 0x4C: j 0x0024E7A0 (crystal VFX + 0)
        NOP(),                                      # 0x50: nop
    ]
    return ins

def sha_file(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk: break
            h1.update(chunk)
            h256.update(chunk)
    return h1.hexdigest(), h256.hexdigest()

def main():
    assert BASE_ISO.exists(), f"Base ISO not found: {BASE_ISO}"
    assert BASE_ISO.stat().st_size == EXPECTED_BASE_SIZE, "Unexpected base ISO size"
    print(f"[1/5] Copying base ISO -> {OUT_ISO.name} ...")
    shutil.copyfile(BASE_ISO, OUT_ISO)

    with OUT_ISO.open("r+b") as f:
        f.seek(ELF_ISO_OFFSET)
        elf = bytearray(f.read(ELF_SIZE))

        # Verify preserved features
        preserved = {
            "Modern Camera 1": (0x001CDCC4, 0x46000547),
            "Modern Camera 2": (0x001CDCD4, 0x46000507),
            "Jump Cancel V1":  (0x001DFEA8, 0x0C0EADC0),
            "Sprint V1 Hook1": (0x001DDC88, 0x0C0EACE0),
            "Sprint V1 Hook2": (0x001CE0EC, 0x080EAD40),
            "Sprint V1 Hook3": (0x001DFB1C, 0x080EAD4C),
            "Sprint V1 Hook4": (0x002725EC, 0x0C0EAD58),
            "Sprint V1 Cave":  (0x003AB380, 0x27BDFFE0),
            "Jump Cancel Cave":(0x003AB700, 0x27BDFFF0),
            "Arabic V2 Cave":  (0x003AB800, 0x05080908),
        }
        for name, (va, exp) in preserved.items():
            got = struct.unpack_from("<I", elf, va - VA_TO_FILE)[0]
            assert got == exp, f"Preservation check failed for {name} @ 0x{va:08X}: got 0x{got:08X}, expected 0x{exp:08X}"
        print("[2/5] All existing patches verified intact (Arabic V2, Modern Camera, Jump Cancel V1, Modern Sprint V1).")

        # Verify cave 0x003AB000..0x003AB1FF is all-zero
        cave_slice = elf[0x003AB000 - VA_TO_FILE : 0x003AB200 - VA_TO_FILE]
        assert all(b == 0 for b in cave_slice), "Code cave 0x003AB000..0x003AB1FF is NOT zero!"

        # Verify exact original bytes at hook sites
        orig_h1 = struct.unpack_from("<II", elf, 0x0024EF3C - VA_TO_FILE)
        assert orig_h1 == (0x12200004, 0x3C02002E), f"Unexpected Hook 1 orig bytes: {tuple(hex(x) for x in orig_h1)}"
        orig_h2 = struct.unpack_from("<II", elf, 0x0024E798 - VA_TO_FILE)
        assert orig_h2 == (0x10400005, 0x0200302D), f"Unexpected Hook 2 orig bytes: {tuple(hex(x) for x in orig_h2)}"
        print("[3/5] Original hook bytes and zeroed cave verified.")

        # Apply Hook 1, Hook 2, and Caves
        struct.pack_into("<II", elf, 0x0024EF3C - VA_TO_FILE, J(0x003AB000), NOP())
        struct.pack_into("<II", elf, 0x0024E798 - VA_TO_FILE, J(0x003AB080), NOP())

        c1 = build_cave_hook1(0x003AB000)
        for i, w in enumerate(c1):
            struct.pack_into("<I", elf, (0x003AB000 + i * 4) - VA_TO_FILE, w)

        c2 = build_cave_hook2(0x003AB080)
        for i, w in enumerate(c2):
            struct.pack_into("<I", elf, (0x003AB080 + i * 4) - VA_TO_FILE, w)

        # Write patched ELF back to ISO
        f.seek(ELF_ISO_OFFSET)
        f.write(elf)

    # Disassemble & print verification
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 | CS_MODE_LITTLE_ENDIAN)
    print("\n[4/5] Capstone Disassembly Verification:")
    for title, start, count in [
        ("Hook 1 Site (CGame::preSetupAtel)", 0x0024EF3C, 2),
        ("Hook 2 Site (CGame::setAreaScene)", 0x0024E798, 2),
        ("Cave 1 (0x003AB000)", 0x003AB000, len(c1)),
        ("Cave 2 (0x003AB080)", 0x003AB080, len(c2)),
    ]:
        print(f"  --- {title} ---")
        for i in range(count):
            va = start + i * 4
            w = bytes(elf[va - VA_TO_FILE : va - VA_TO_FILE + 4])
            ins = list(md.disasm(w, va))[0]
            print(f"    0x{va:08X}: {struct.unpack('<I', w)[0]:08X}  {ins.mnemonic:8s} {ins.op_str}")

    sha1, sha256 = sha_file(OUT_ISO)
    print(f"\n[5/5] Output ISO Built Successfully!")
    print(f"  Path   : {OUT_ISO}")
    print(f"  Size   : {OUT_ISO.stat().st_size:,} bytes")
    print(f"  SHA-1  : {sha1}")
    print(f"  SHA-256: {sha256}")
    print(f"  Patched: 16 bytes in .text + {len(c1)*4 + len(c2)*4} bytes in .sndata cave (Total {16 + len(c1)*4 + len(c2)*4} bytes)")

if __name__ == "__main__":
    main()
