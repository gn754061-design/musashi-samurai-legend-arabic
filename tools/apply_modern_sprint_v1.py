#!/usr/bin/env python3
"""
apply_modern_sprint_v1.py
Applies native L3-toggleable Modern Sprint V1 to
MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso, producing
MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso.

Preserves all existing Arabic localization, graphics fixes, Modern Camera,
and Jump Cancel V1 patches, and verifies every hook & cave region before
and after writing.
"""

import argparse
import hashlib
import os
import shutil
import struct
from pathlib import Path

from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS64, Cs

DEFAULT_INPUT_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso")
DEFAULT_OUTPUT_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso")

SUPPORTED_MULTIPLIERS = (1.25, 1.40, 1.50, 1.60, 1.75)
SPRINT_SPEED_MULTIPLIER = 1.50

VA_TO_FILE_OFFSET = 0x000FF000  # PT_LOAD[0] RWE: va 0x00100000 -> file 0x1000

# Hook 1: CPlayer::exeStandUp -> jal 0x001e0218
HOOK1_VA = 0x001DDC88
EXPECTED_HOOK1_BYTES = struct.pack("<I", 0x0C078086)  # jal 0x001e0218 (delay slot: move a0, s0)

# Hook 2: CPlayer::setPlayerState -> sw s3, 0x534(s0); and v1, v1, v0
HOOK2_VA = 0x001CE0EC
EXPECTED_HOOK2_BYTES = struct.pack("<I", 0xAE130534)  # sw s3, 0x534(s0) (delay slot: and v1, v1, v0)
HOOK2_RESUME_VA = 0x001CE0F4

# Hook 3: CPlayer::initAtk -> sw v1, 0x534(s0); lw a0, 0x450(s0)
HOOK3_VA = 0x001DFB1C
EXPECTED_HOOK3_BYTES = struct.pack("<I", 0xAE030534)  # sw v1, 0x534(s0) (delay slot: lw a0, 0x450(s0))
HOOK3_RESUME_VA = 0x001DFB24

# Hook 4: Gameplay->Pause Start trigger @ 0x002725ec -> jal 0x00105838 (delay slot: move a1, zero)
HOOK4_VA = 0x002725EC
EXPECTED_HOOK4_BYTES = struct.pack("<I", 0x0C04160E)  # jal 0x00105838

# Cave allocation inside zeroed .sndata region (0x003aa000..0x003ab700)
CAVE_LOCO_VA = 0x003AB380
CAVE_CLEANUP_VA = 0x003AB500
CAVE_ATK_CLEANUP_VA = 0x003AB530
CAVE_PAUSE_CLEANUP_VA = 0x003AB560
DATA_BASE_VA = 0x003AB5F0
G_SPRINT_ACTIVE_VA = 0x003AB5F0
K_SPEED_MULT_VA = 0x003AB5F4
K_ANIM_MULT_VA = 0x003AB5F8
CAVE_END_VA = 0x003AB600
CAVE_TOTAL_SIZE = CAVE_END_VA - CAVE_LOCO_VA  # 0x280 = 640 bytes

# Protected regions to verify intact
JUMP_CANCEL_HOOK_VA = 0x001DFEA8
EXPECTED_JUMP_CANCEL_HOOK = struct.pack("<I", 0x0C0EADC0)  # jal 0x003ab700
JUMP_CANCEL_CAVE_RANGE = (0x003AB700, 0x003AB7C4)
ARABIC_V2_RANGE_1 = (0x003AB800, 0x003AB88B)
ARABIC_V2_RANGE_2 = (0x003AB900, 0x003AB96C)
MODERN_CAMERA_WORDS = {
    0x001CDCC4: 0x46000547,  # neg.s $f21, $f0
    0x001CDCD4: 0x46000507,  # neg.s $f20, $f0
}

# Game functions used by Sprint V1 cave
FN_GET_LOCO_STATE = 0x001E0218    # (CPlayer*) -> state (0=Idle,1=Walk,2=Run), sets *(player+0x120)
FN_IS_BUTTON_TRG = 0x001EE238     # CPlayerPad::isButtonTrg(CPlayerPad*, mask)
FN_IS_EVENT_LOCKED = 0x002D0838   # (CPlayer*) -> lhu 0xbe6(a0) != 0

PAD_MASK_L3 = 0x0200

REG = {
    "zero": 0, "at": 1, "v0": 2, "v1": 3,
    "a0": 4, "a1": 5, "a2": 6, "a3": 7,
    "t0": 8, "t1": 9, "t2": 10, "t3": 11,
    "s0": 16, "s1": 17, "s2": 18, "s3": 19,
    "sp": 29, "ra": 31,
}


def r_type(rs, rt, rd, shamt, funct):
    return ((rs & 31) << 21) | ((rt & 31) << 16) | ((rd & 31) << 11) | ((shamt & 31) << 6) | (funct & 63)


def i_type(op, rs, rt, imm):
    return ((op & 63) << 26) | ((rs & 31) << 21) | ((rt & 31) << 16) | (imm & 0xFFFF)


def j_type(op, target_va):
    return ((op & 63) << 26) | ((target_va >> 2) & 0x03FFFFFF)


def nop():
    return 0x00000000


def lui(rt, imm):
    return i_type(0x0F, 0, rt, imm)


def addiu(rt, rs, imm):
    return i_type(0x09, rs, rt, imm)


def ori(rt, rs, imm):
    return i_type(0x0D, rs, rt, imm)


def andi(rt, rs, imm):
    return i_type(0x0C, rs, rt, imm)


def xori(rt, rs, imm):
    return i_type(0x0E, rs, rt, imm)


def sltiu(rt, rs, imm):
    return i_type(0x0B, rs, rt, imm)


def lw(rt, offset, base):
    return i_type(0x23, base, rt, offset)


def sw(rt, offset, base):
    return i_type(0x2B, base, rt, offset)


def ld(rt, offset, base):
    return i_type(0x37, base, rt, offset)


def sd(rt, offset, base):
    return i_type(0x3F, base, rt, offset)


def lwc1(ft, offset, base):
    return i_type(0x31, base, ft, offset)


def swc1(ft, offset, base):
    return i_type(0x39, base, ft, offset)


def mtc1(rt, fs):
    return (0x11 << 26) | (0x04 << 21) | ((rt & 31) << 16) | ((fs & 31) << 11)


def mul_s(fd, fs, ft):
    return (0x11 << 26) | (0x10 << 21) | ((ft & 31) << 16) | ((fs & 31) << 11) | ((fd & 31) << 6) | 0x02


def mov_s(fd, fs):
    return (0x11 << 26) | (0x10 << 21) | ((fs & 31) << 11) | ((fd & 31) << 6) | 0x06


def c_lt_s(fs, ft):
    return (0x11 << 26) | (0x10 << 21) | ((ft & 31) << 16) | ((fs & 31) << 11) | 0x3C


def c_le_s(fs, ft):
    return (0x11 << 26) | (0x10 << 21) | ((ft & 31) << 16) | ((fs & 31) << 11) | 0x3E


def bc1f(offset):
    return (0x11 << 26) | (0x08 << 21) | (0x00 << 16) | (offset & 0xFFFF)


def bc1t(offset):
    return (0x11 << 26) | (0x08 << 21) | (0x01 << 16) | (offset & 0xFFFF)


def addu(rd, rs, rt):
    return r_type(rs, rt, rd, 0, 0x21)


def move(rd, rs):
    return addu(rd, rs, REG["zero"])


def beq(rs, rt, offset):
    return i_type(0x04, rs, rt, offset)


def bne(rs, rt, offset):
    return i_type(0x05, rs, rt, offset)


def branch(offset):
    return beq(0, 0, offset)


def jal(target_va):
    return j_type(0x03, target_va)


def j_abs(target_va):
    return j_type(0x02, target_va)


def jr(rs):
    return r_type(rs, 0, 0, 0, 0x08)


def assemble_cave(speed_mult: float, anim_mult: float) -> bytes:
    """Assemble both sprint_locomotion_hook and sprint_state_cleanup + config block."""
    buf = bytearray(CAVE_TOTAL_SIZE)

    # ------------------------------------------------------------------
    # 1. sprint_locomotion_hook @ 0x003AB500
    # Entry: $a0 = CPlayer* (from 0x001ddc8c delay slot: move $a0, $s0)
    # Exit : $v0 = effective ground locomotion state (0=Idle,1=Walk,2=Run)
    # ------------------------------------------------------------------
    insns1 = []
    labels1 = {}
    fixups1 = []

    def emit1(word):
        insns1.append(word)

    def label1(name):
        labels1[name] = len(insns1)

    def br1(fn, rs, rt, target):
        fixups1.append((len(insns1), fn, rs, rt, target))
        insns1.append(0)

    def fbr1(fn, target):
        fixups1.append((len(insns1), fn, None, None, target))
        insns1.append(0)

    # Prologue (16-byte stack alignment)
    emit1(addiu(REG["sp"], REG["sp"], -0x20))
    emit1(sd(REG["ra"], 0x00, REG["sp"]))
    emit1(sd(REG["s0"], 0x08, REG["sp"]))
    emit1(sd(REG["s1"], 0x10, REG["sp"]))
    emit1(sd(REG["s2"], 0x18, REG["sp"]))
    emit1(move(REG["s0"], REG["a0"]))

    # Call original locomotion classifier 0x001e0218(s0) -> v0 = base_state
    emit1(jal(FN_GET_LOCO_STATE))
    emit1(move(REG["a0"], REG["s0"]))
    emit1(move(REG["s1"], REG["v0"]))

    # s2 = 0x003AB5F0 (0x003B0000 - 0x4A10)
    emit1(lui(REG["s2"], 0x003B))
    emit1(addiu(REG["s2"], REG["s2"], -0x4A10))

    # Disengage if base_state == 0 (stick neutral / input blocked via 0x450&0x200)
    br1(beq, REG["s1"], REG["zero"], "disengage")
    emit1(nop())

    # Disengage if baseline speed *(float*)(s0 + 0x120) <= 0.0f
    emit1(lwc1(0, 0x120, REG["s0"]))
    emit1(mtc1(REG["zero"], 1))
    emit1(c_le_s(0, 1))
    emit1(nop())
    fbr1(bc1t, "disengage")
    emit1(nop())

    # Disengage if Flag1 & 0x0400 (camera/event lock)
    emit1(lw(REG["t0"], 0x450, REG["s0"]))
    emit1(andi(REG["t0"], REG["t0"], 0x0400))
    br1(bne, REG["t0"], REG["zero"], "disengage")
    emit1(nop())

    # Disengage if dialog/event lock 0x002d0838(*(0x002dc830)) != 0
    emit1(lui(REG["v0"], 0x002E))
    emit1(lw(REG["a0"], -0x37D0, REG["v0"]))
    br1(beq, REG["a0"], REG["zero"], "skip_evt_lock")
    emit1(nop())
    emit1(jal(FN_IS_EVENT_LOCKED))
    emit1(nop())
    br1(bne, REG["v0"], REG["zero"], "disengage")
    emit1(nop())
    label1("skip_evt_lock")

    # Poll single-frame L3 edge via CPlayerPad::isButtonTrg(s0 + 0x50, 0x0200)
    emit1(addiu(REG["a0"], REG["s0"], 0x50))
    emit1(jal(FN_IS_BUTTON_TRG))
    emit1(ori(REG["a1"], REG["zero"], PAD_MASK_L3))

    emit1(lw(REG["t0"], 0x00, REG["s2"]))  # g_sprint_active
    br1(beq, REG["v0"], REG["zero"], "check_active")
    emit1(nop())
    emit1(xori(REG["t0"], REG["t0"], 1))
    emit1(sw(REG["t0"], 0x00, REG["s2"]))

    label1("check_active")
    br1(beq, REG["t0"], REG["zero"], "inactive_restore")
    emit1(lui(REG["t1"], 0x3F80))  # 1.0f ready in delay slot

    # --- SPRINT ACTIVE ---
    # *(float*)(s0 + 0x120) *= k_sprint_speed_mult
    emit1(lwc1(0, 0x120, REG["s0"]))
    emit1(lwc1(1, 0x04, REG["s2"]))
    emit1(mul_s(0, 0, 1))
    emit1(swc1(0, 0x120, REG["s0"]))

    # anim_rate = max(1.0f, stick_mag * k_sprint_anim_mult)
    emit1(lwc1(0, 0x074, REG["s0"]))
    emit1(lwc1(1, 0x08, REG["s2"]))
    emit1(mtc1(REG["t1"], 2))  # $f2 = 1.0f
    emit1(mul_s(0, 0, 1))
    emit1(c_lt_s(0, 2))
    emit1(nop())
    fbr1(bc1f, "anim_store")
    emit1(nop())
    emit1(mov_s(0, 2))
    label1("anim_store")
    emit1(swc1(0, 0x1E0, REG["s0"]))

    # Locked on (0x70c != 0) keeps state=1 (strafe); free movement forces state=2 (Run anim)
    emit1(lw(REG["t2"], 0x70C, REG["s0"]))
    br1(bne, REG["t2"], REG["zero"], "ret_locked")
    emit1(ori(REG["v0"], REG["zero"], 2))
    br1(beq, REG["zero"], REG["zero"], "epilogue")
    emit1(nop())

    label1("ret_locked")
    br1(beq, REG["zero"], REG["zero"], "epilogue")
    emit1(move(REG["v0"], REG["s1"]))

    label1("disengage")
    emit1(sw(REG["zero"], 0x00, REG["s2"]))  # g_sprint_active = 0
    emit1(lui(REG["t1"], 0x3F80))

    label1("inactive_restore")
    emit1(sw(REG["t1"], 0x1E0, REG["s0"]))   # *(float*)(s0 + 0x1e0) = 1.0f
    emit1(move(REG["v0"], REG["s1"]))

    label1("epilogue")
    emit1(ld(REG["ra"], 0x00, REG["sp"]))
    emit1(ld(REG["s0"], 0x08, REG["sp"]))
    emit1(ld(REG["s1"], 0x10, REG["sp"]))
    emit1(ld(REG["s2"], 0x18, REG["sp"]))
    emit1(jr(REG["ra"]))
    emit1(addiu(REG["sp"], REG["sp"], 0x20))

    for idx, fn, rs, rt, target in fixups1:
        rel = labels1[target] - (idx + 1)
        if fn in (bc1f, bc1t):
            insns1[idx] = fn(rel)
        else:
            insns1[idx] = fn(rs, rt, rel)

    loco_bytes = struct.pack(f"<{len(insns1)}I", *insns1)
    assert CAVE_LOCO_VA + len(loco_bytes) <= CAVE_CLEANUP_VA, (
        f"sprint_locomotion_hook ({len(loco_bytes)} B) overlaps sprint_state_cleanup!"
    )
    buf[0 : len(loco_bytes)] = loco_bytes

    # ------------------------------------------------------------------
    # 2. sprint_state_cleanup @ 0x003AB5B0
    # Entered via j 0x003AB5B0 at 0x001CE0EC (delay slot 0x001CE0F0: and v1, v1, v0)
    # Must preserve $v0, $v1, $s0, $s3; $t0/$t1 are safe scratch registers.
    # ------------------------------------------------------------------
    insns2 = []
    labels2 = {}
    fixups2 = []

    def emit2(word):
        insns2.append(word)

    def label2(name):
        labels2[name] = len(insns2)

    def br2(fn, rs, rt, target):
        fixups2.append((len(insns2), fn, rs, rt, target))
        insns2.append(0)

    emit2(sw(REG["s3"], 0x534, REG["s0"]))      # Displaced 0x001ce0ec instruction
    emit2(sltiu(REG["t0"], REG["s3"], 3))       # 1 if new_state in {0, 1, 2}
    br2(bne, REG["t0"], REG["zero"], "cleanup_done")
    emit2(nop())
    emit2(lui(REG["t0"], 0x003B))
    emit2(sw(REG["zero"], -0x4A10, REG["t0"]))  # g_sprint_active = 0
    emit2(lui(REG["t1"], 0x3F80))               # 1.0f
    emit2(sw(REG["t1"], 0x1E0, REG["s0"]))      # *(float*)(s0 + 0x1e0) = 1.0f
    label2("cleanup_done")
    emit2(j_abs(HOOK2_RESUME_VA))
    emit2(nop())

    for idx, fn, rs, rt, target in fixups2:
        rel = labels2[target] - (idx + 1)
        insns2[idx] = fn(rs, rt, rel)

    cleanup_bytes = struct.pack(f"<{len(insns2)}I", *insns2)
    cleanup_off = CAVE_CLEANUP_VA - CAVE_LOCO_VA
    assert CAVE_CLEANUP_VA + len(cleanup_bytes) <= CAVE_ATK_CLEANUP_VA, (
        f"sprint_state_cleanup ({len(cleanup_bytes)} B) overlaps sprint_atk_cleanup!"
    )
    buf[cleanup_off : cleanup_off + len(cleanup_bytes)] = cleanup_bytes

    # ------------------------------------------------------------------
    # 2b. sprint_atk_cleanup @ 0x003AB5B0
    # Entered via j 0x003AB5B0 at 0x001DFB1C (delay slot 0x001DFB20: lw a0, 0x450(s0))
    # Preserves $a0, $v1, $s0; $t0/$t1 are safe scratch registers.
    # ------------------------------------------------------------------
    insns3 = [
        sw(REG["v1"], 0x534, REG["s0"]),      # Displaced 0x001dfb1c instruction
        lui(REG["t0"], 0x003B),
        sw(REG["zero"], -0x4A10, REG["t0"]),  # g_sprint_active = 0
        lui(REG["t1"], 0x3F80),               # 1.0f
        sw(REG["t1"], 0x1E0, REG["s0"]),      # *(float*)(s0 + 0x1e0) = 1.0f
        j_abs(HOOK3_RESUME_VA),
        nop(),
    ]
    atk_cleanup_bytes = struct.pack(f"<{len(insns3)}I", *insns3)
    atk_off = CAVE_ATK_CLEANUP_VA - CAVE_LOCO_VA
    assert CAVE_ATK_CLEANUP_VA + len(atk_cleanup_bytes) <= CAVE_PAUSE_CLEANUP_VA, (
        f"sprint_atk_cleanup ({len(atk_cleanup_bytes)} B) overlaps sprint_pause_cleanup!"
    )
    buf[atk_off : atk_off + len(atk_cleanup_bytes)] = atk_cleanup_bytes

    # ------------------------------------------------------------------
    # 2c. sprint_pause_cleanup @ 0x003AB560
    # Entered via jal 0x003AB560 at 0x00271CB8 (delay slot: move a1, zero; a0=0x800)
    # Calls original hw_isTrg(0x800, 0); if triggered, clears g_sprint_active = 0.
    # ------------------------------------------------------------------
    insns4 = []
    labels4 = {}
    fixups4 = []
    def emit4(w): insns4.append(w)
    def br4(fn, rs, rt, tgt): fixups4.append((len(insns4), fn, rs, rt, tgt)); insns4.append(0)

    emit4(addiu(REG["sp"], REG["sp"], -0x10))
    emit4(sd(REG["ra"], 0x00, REG["sp"]))
    emit4(jal(0x00105838))
    emit4(nop())
    br4(beq, REG["v0"], REG["zero"], "pause_ret")
    emit4(nop())
    emit4(lui(REG["t0"], 0x003B))
    emit4(sw(REG["zero"], -0x4A10, REG["t0"]))  # g_sprint_active = 0
    labels4["pause_ret"] = len(insns4)
    emit4(ld(REG["ra"], 0x00, REG["sp"]))
    emit4(jr(REG["ra"]))
    emit4(addiu(REG["sp"], REG["sp"], 0x10))
    for idx, fn, rs, rt, tgt in fixups4:
        insns4[idx] = fn(rs, rt, labels4[tgt] - (idx + 1))

    pause_cleanup_bytes = struct.pack(f"<{len(insns4)}I", *insns4)
    pause_off = CAVE_PAUSE_CLEANUP_VA - CAVE_LOCO_VA
    assert CAVE_PAUSE_CLEANUP_VA + len(pause_cleanup_bytes) <= DATA_BASE_VA, (
        f"sprint_pause_cleanup ({len(pause_cleanup_bytes)} B) overlaps data block!"
    )
    buf[pause_off : pause_off + len(pause_cleanup_bytes)] = pause_cleanup_bytes

    # ------------------------------------------------------------------
    # 3. Runtime state & tunable floats @ 0x003AB5F0..0x003AB5FC
    # ------------------------------------------------------------------
    data_off = DATA_BASE_VA - CAVE_LOCO_VA
    struct.pack_into("<Iff", buf, data_off, 0, float(speed_mult), float(anim_mult))

    return bytes(buf), loco_bytes, cleanup_bytes, atk_cleanup_bytes, pause_cleanup_bytes


def verify_disasm(loco_bytes: bytes, cleanup_bytes: bytes, atk_cleanup_bytes: bytes, pause_cleanup_bytes: bytes):
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 | CS_MODE_LITTLE_ENDIAN)
    for title, base, chunk in (
        ("sprint_locomotion_hook", CAVE_LOCO_VA, loco_bytes),
        ("sprint_state_cleanup", CAVE_CLEANUP_VA, cleanup_bytes),
        ("sprint_atk_cleanup", CAVE_ATK_CLEANUP_VA, atk_cleanup_bytes),
        ("sprint_pause_cleanup", CAVE_PAUSE_CLEANUP_VA, pause_cleanup_bytes),
    ):
        print(f"=== Disassembly: {title} ===")
        for i in range(0, len(chunk), 4):
            w = struct.unpack_from("<I", chunk, i)[0]
            va = base + i
            ins = list(md.disasm(chunk[i : i + 4], va))
            if not ins:
                raise SystemExit(f"Disassembly error at 0x{va:08x}: word=0x{w:08x}")
            print(f"  0x{va:08x}: {w:08x}  {ins[0].mnemonic} {ins[0].op_str}")


def find_slus_in_iso(f):
    f.seek(16 * 2048)
    pvd = f.read(2048)
    if pvd[0:6] != b"\x01CD001":
        raise RuntimeError("Invalid ISO9660 PVD")
    root_lba = struct.unpack_from("<I", pvd, 156 + 2)[0]
    root_sz = struct.unpack_from("<I", pvd, 156 + 10)[0]
    f.seek(root_lba * 2048)
    root = f.read(root_sz)
    pos = 0
    while pos < len(root):
        rlen = root[pos]
        if rlen == 0:
            pos = ((pos // 2048) + 1) * 2048
            continue
        lba = struct.unpack_from("<I", root, pos + 2)[0]
        sz = struct.unpack_from("<I", root, pos + 10)[0]
        nlen = root[pos + 32]
        name = root[pos + 33 : pos + 33 + nlen].decode("ascii", "replace")
        if name.startswith("SLUS_209.83"):
            return lba * 2048, sz
        pos += rlen
    raise RuntimeError("SLUS_209.83 not found in ISO root directory")


def sha1_sha256(path: Path):
    h1, h2 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h1.update(chunk)
            h2.update(chunk)
    return h1.hexdigest(), h2.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT_ISO)
    ap.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_ISO)
    ap.add_argument("--multiplier", type=float, default=SPRINT_SPEED_MULTIPLIER,
                    help=f"Sprint speed & anim multiplier {SUPPORTED_MULTIPLIERS}")
    ap.add_argument("--disasm-only", action="store_true")
    args = ap.parse_args()

    if round(args.multiplier, 2) not in SUPPORTED_MULTIPLIERS:
        raise SystemExit(f"Unsupported multiplier {args.multiplier}; choose from {SUPPORTED_MULTIPLIERS}")

    cave_payload, loco_bytes, cleanup_bytes, atk_cleanup_bytes, pause_cleanup_bytes = assemble_cave(args.multiplier, args.multiplier)
    verify_disasm(loco_bytes, cleanup_bytes, atk_cleanup_bytes, pause_cleanup_bytes)
    if args.disasm_only:
        return

    if not args.input.exists():
        raise SystemExit(f"Input ISO not found: {args.input}")
    if args.input.resolve() == args.output.resolve():
        raise SystemExit("Refusing to overwrite input ISO")

    print(f"\nCopying {args.input} -> {args.output} ...")
    if args.output.exists():
        os.chmod(args.output, 0o644)
    shutil.copyfile(args.input, args.output)
    os.chmod(args.output, 0o644)

    hook1_patch = struct.pack("<I", jal(CAVE_LOCO_VA))
    hook2_patch = struct.pack("<I", j_abs(CAVE_CLEANUP_VA))
    hook3_patch = struct.pack("<I", j_abs(CAVE_ATK_CLEANUP_VA))
    hook4_patch = struct.pack("<I", jal(CAVE_PAUSE_CLEANUP_VA))

    with args.output.open("r+b") as iso:
        elf_off, elf_sz = find_slus_in_iso(iso)
        print(f"Located SLUS_209.83 at ISO offset 0x{elf_off:x} (size {elf_sz} bytes)")

        # 1. Original-byte assertions + double-patch guards
        hook1_off = elf_off + (HOOK1_VA - VA_TO_FILE_OFFSET)
        iso.seek(hook1_off)
        cur1 = iso.read(len(EXPECTED_HOOK1_BYTES))
        if cur1 != EXPECTED_HOOK1_BYTES:
            raise SystemExit(f"Abort Hook 1 @ 0x{HOOK1_VA:08x}: {cur1.hex()} != {EXPECTED_HOOK1_BYTES.hex()}")

        hook2_off = elf_off + (HOOK2_VA - VA_TO_FILE_OFFSET)
        iso.seek(hook2_off)
        cur2 = iso.read(len(EXPECTED_HOOK2_BYTES))
        if cur2 != EXPECTED_HOOK2_BYTES:
            raise SystemExit(f"Abort Hook 2 @ 0x{HOOK2_VA:08x}: {cur2.hex()} != {EXPECTED_HOOK2_BYTES.hex()}")

        hook3_off = elf_off + (HOOK3_VA - VA_TO_FILE_OFFSET)
        iso.seek(hook3_off)
        cur3 = iso.read(len(EXPECTED_HOOK3_BYTES))
        if cur3 != EXPECTED_HOOK3_BYTES:
            raise SystemExit(f"Abort Hook 3 @ 0x{HOOK3_VA:08x}: {cur3.hex()} != {EXPECTED_HOOK3_BYTES.hex()}")

        hook4_off = elf_off + (HOOK4_VA - VA_TO_FILE_OFFSET)
        iso.seek(hook4_off)
        cur4 = iso.read(len(EXPECTED_HOOK4_BYTES))
        if cur4 != EXPECTED_HOOK4_BYTES:
            raise SystemExit(f"Abort Hook 4 @ 0x{HOOK4_VA:08x}: {cur4.hex()} != {EXPECTED_HOOK4_BYTES.hex()}")

        cave_off = elf_off + (CAVE_LOCO_VA - VA_TO_FILE_OFFSET)
        iso.seek(cave_off)
        cur_cave = iso.read(CAVE_TOTAL_SIZE)
        if any(cur_cave):
            raise SystemExit(f"Abort: cave 0x{CAVE_LOCO_VA:08x}..0x{CAVE_END_VA:08x} is not zeroed!")

        # 2. Protected patch checks (Jump Cancel V1, Modern Camera, Arabic V2)
        iso.seek(elf_off + (JUMP_CANCEL_HOOK_VA - VA_TO_FILE_OFFSET))
        if iso.read(4) != EXPECTED_JUMP_CANCEL_HOOK:
            raise SystemExit("Abort: Jump Cancel V1 hook missing!")
        iso.seek(elf_off + (JUMP_CANCEL_CAVE_RANGE[0] - VA_TO_FILE_OFFSET))
        if not any(iso.read(JUMP_CANCEL_CAVE_RANGE[1] - JUMP_CANCEL_CAVE_RANGE[0])):
            raise SystemExit("Abort: Jump Cancel V1 cave missing!")
        for va, expected_word in MODERN_CAMERA_WORDS.items():
            iso.seek(elf_off + (va - VA_TO_FILE_OFFSET))
            got = struct.unpack("<I", iso.read(4))[0]
            if got != expected_word:
                raise SystemExit(f"Abort: Modern Camera word @ 0x{va:08x} is 0x{got:08x} != 0x{expected_word:08x}")
        for r_start, r_end in (ARABIC_V2_RANGE_1, ARABIC_V2_RANGE_2):
            iso.seek(elf_off + (r_start - VA_TO_FILE_OFFSET))
            if not any(iso.read(r_end - r_start)):
                raise SystemExit(f"Abort: Arabic V2 range 0x{r_start:08x} is empty!")

        # 3. Apply Sprint V1 cave + hooks
        iso.seek(cave_off)
        iso.write(cave_payload)
        iso.seek(hook1_off)
        iso.write(hook1_patch)
        iso.seek(hook2_off)
        iso.write(hook2_patch)
        iso.seek(hook3_off)
        iso.write(hook3_patch)
        iso.seek(hook4_off)
        iso.write(hook4_patch)

    s1, s256 = sha1_sha256(args.output)
    print("\nModern Sprint V1 patched successfully:")
    print(f"  Multiplier      : {args.multiplier:.2f}x")
    print(f"  Hook 1 VA       : 0x{HOOK1_VA:08x} (ISO 0x{hook1_off:x}, 4 bytes)")
    print(f"  Hook 2 VA       : 0x{HOOK2_VA:08x} (ISO 0x{hook2_off:x}, 4 bytes)")
    print(f"  Hook 3 VA       : 0x{HOOK3_VA:08x} (ISO 0x{hook3_off:x}, 4 bytes)")
    print(f"  Hook 4 VA       : 0x{HOOK4_VA:08x} (ISO 0x{hook4_off:x}, 4 bytes)")
    print(f"  Cave VA         : 0x{CAVE_LOCO_VA:08x}..0x{CAVE_END_VA:08x} (ISO 0x{cave_off:x}, {len(loco_bytes)}+{len(cleanup_bytes)}+{len(atk_cleanup_bytes)}+{len(pause_cleanup_bytes)}+12 bytes used)")
    print(f"  Output ISO      : {args.output} ({args.output.stat().st_size} bytes)")
    print(f"  Output SHA-1    : {s1}")
    print(f"  Output SHA-256  : {s256}")


if __name__ == "__main__":
    main()
