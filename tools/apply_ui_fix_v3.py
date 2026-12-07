#!/usr/bin/env python3
"""
Musashi: Samurai Legend (SLUS-20983) — UI Fix V3 + Musashi's Room Camera Guard Patcher
Builds: MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso
Base:   MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso (NEVER modified!)

Preserves ALL prior patches verbatim (including original retail 0x01FC0000 heap limit,
0x00101EF4 reconstituteHeap, 0x0010805C m_pMallocPrev NULL-deref fix, Modern Camera,
Jump Cancel V1, Modern Sprint V1, Modern Respawn V1, UI Fix V1/V2, GAME-BOZZA credit).

Fixes in V3:
  1. P0 — CCamera::lookAt Zero-Length / NaN Degeneracy Guard (0x00115914 -> 0x003AB100, 60B):
     Prevents VU0 vrsqrt(0) from exploding the view matrix to +/-2^64 (0x5F7FFFFE) when
     CPathDataCamera evaluates eye == target (e.g. (10,20,-35) in Musashi's Room).
  2. P1 — Shop Row Buffer Overflow Fix (0x003C5CE4, 2B):
     Shortens single-xref padding string at 0x003C5CD8 (used exclusively by
     CShopNormal::setListWndText @ 0x0021B4B4) from 14 full-width spaces (28B) to
     6 full-width spaces (12B = 96px clearance), eliminating both the 64B stack overflow
     and the 384B left->right price buffer overflow (which produced W/X and row overlap).
  3. P1 — Equipment Purchase Confirmation RTL Stat Alignment (0x0021B940..0x0021B94C, 4 halfwords):
     Swaps strength<->defense (0x8<->0xA) and focus<->luck (0xC<->0xE) in
     CShopNormal::setConfirmWndText so safe_sprintf6 fills Arabic RTL stat lines accurately.
  4. P1 — Shop CTD Updates (SY0001.CTD & SY0900.CTD all disc copies):
     - Ownership label: 'يمتلك موساشي %d.' -> 'لديك: %d' (and '%x' in HoloCard shop).
     - Purchase confirmation: fixes reversed 'a#%' -> atomic '%#a', concise <115B layout.
  5. P2 — Elgie Rescue-Count Dialogue (SY1012.CTD, all 2 EN disc copies):
     Count-independent Arabic 'عدد المحتجزين في [الموقع]: [0xF950]%x[0xF941]' for all 5 locations.
  6. P2 — Checkpoint Reached Graphic (ALL 24 disc copies: 12 EF2230.EVT + 12 EF2230.RTM):
     Localizes embedded check01.tm2 (128x64 4bpp, 4224B) inside EF2230.EVT (+0x8E0) and
     EF2230.RTM to 'نقطة الحفظ' with royal-purple/violet neon glow & crisp alpha.
"""

import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS64, CS_MODE_LITTLE_ENDIAN

BUILD = Path(r"C:\Users\reva4\Desktop\game\build") if Path(r"C:\Users\reva4\Desktop\game\build").exists() else Path("/work")
sys.path.insert(0, str(BUILD / "tools"))
import musashi_arabic as ma
import musashi_archive as arc
import musashi_ctd as ctd
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = BUILD / "MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso"
OUT_ISO  = BUILD / "MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3.iso"
TRANS_ROOT = BUILD / "translations"
MANIFEST_PATH = TRANS_ROOT / "manifest.json"
OUT_SCREENS = BUILD / "research" / "ui_fix_v3" / "screens"

EXPECTED_BASE_SIZE = 1829896192
EXPECTED_BASE_SHA1 = "0544b8b2b0252d4f01712b9eb11dd35aecca677e"
ELF_ISO_OFFSET = 0x6BA41800
ELF_SIZE = 2983364
VA_TO_FILE = 0x000FF000

# MIPS encoders
def NOP(): return 0x00000000
def J(t): return (0x02 << 26) | ((t >> 2) & 0x03FFFFFF)
def JAL(t): return (0x03 << 26) | ((t >> 2) & 0x03FFFFFF)
def JR(rs): return (rs << 21) | 0x08
def LUI(rt, imm): return (0x0F << 26) | (rt << 16) | (imm & 0xFFFF)
def ORI(rt, rs, imm): return (0x0D << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def SW(rt, imm, rs): return (0x2B << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)
def LWC1(ft, imm, rs): return (0x31 << 26) | (rs << 21) | (ft << 16) | (imm & 0xFFFF)
def MTC1(rt, fs): return (0x11 << 26) | (0x04 << 21) | (rt << 16) | (fs << 11)
def MUL_S(fd, fs, ft): return (0x11 << 26) | (0x10 << 21) | (ft << 16) | (fs << 11) | (fd << 6) | 0x02
def ADD_S(fd, fs, ft): return (0x11 << 26) | (0x10 << 21) | (ft << 16) | (fs << 11) | (fd << 6) | 0x00
def C_LE_S(fs, ft): return (0x11 << 26) | (0x10 << 21) | (ft << 16) | (fs << 11) | 0x36
def BC1T(pc, target): return (0x11 << 26) | (0x08 << 21) | (0x01 << 16) | (((target - (pc + 4)) >> 2) & 0xFFFF)

def build_lookat_guard(base=0x003AB100):
    """
    Input: $a0 = $a1 = &dir (3 floats: dx, dy, dz).
    If ordered (1e-6f <= dx^2 + dy^2 + dz^2), tail-call 0x00117450 (vec_normalize).
    Else (len_sq < 1e-6f or NaN), write unit forward (0.0f, 0.0f, 1.0f) and return.
    Clobbers only $at, $f0-$f3.
    """
    ZERO, AT, A0, RA = 0, 1, 4, 31
    normal_va = base + 0x3C
    ins = [
        LWC1(0, 0, A0),               # 0x00: lwc1 $f0, 0($a0)   (dx)
        LWC1(1, 4, A0),               # 0x04: lwc1 $f1, 4($a0)   (dy)
        LWC1(2, 8, A0),               # 0x08: lwc1 $f2, 8($a0)   (dz)
        MUL_S(0, 0, 0),               # 0x0C: mul.s $f0, $f0, $f0 (dx^2)
        MUL_S(1, 1, 1),               # 0x10: mul.s $f1, $f1, $f1 (dy^2)
        MUL_S(2, 2, 2),               # 0x14: mul.s $f2, $f2, $f2 (dz^2)
        ADD_S(0, 0, 1),               # 0x18: add.s $f0, $f0, $f1
        ADD_S(0, 0, 2),               # 0x1C: add.s $f0, $f0, $f2 (len_sq)
        LUI(AT, 0x3586),              # 0x20: lui $at, 0x3586    (1e-6f = 0x358637BD)
        ORI(AT, AT, 0x37BD),          # 0x24: ori $at, $at, 0x37BD
        MTC1(AT, 3),                  # 0x28: mtc1 $at, $f3
        NOP(),                        # 0x2C: nop
        C_LE_S(3, 0),                 # 0x30: c.le.s $f3, $f0    (ordered 1e-6 <= len_sq)
        NOP(),                        # 0x34: nop
        BC1T(base + 0x38, normal_va), # 0x38: bc1t normal_va
        # Delay slot (safe to load 0x3F800000 into $at either way):
        LUI(AT, 0x3F80),              # 0x3C? WAIT: branch is at +0x38, delay slot is +0x3C!
    ]
    # Recompute exact offsets cleanly!
    normal_va = base + 0x54
    ins = [
        LWC1(0, 0, A0),               # 0x00
        LWC1(1, 4, A0),               # 0x04
        LWC1(2, 8, A0),               # 0x08
        MUL_S(0, 0, 0),               # 0x0C
        MUL_S(1, 1, 1),               # 0x10
        MUL_S(2, 2, 2),               # 0x14
        ADD_S(0, 0, 1),               # 0x18
        ADD_S(0, 0, 2),               # 0x1C
        LUI(AT, 0x3586),              # 0x20
        ORI(AT, AT, 0x37BD),          # 0x24
        MTC1(AT, 3),                  # 0x28
        NOP(),                        # 0x2C
        C_LE_S(3, 0),                 # 0x30
        NOP(),                        # 0x34
        BC1T(base + 0x38, normal_va), # 0x38
        LUI(AT, 0x3F80),              # 0x3C (delay slot: $at = 1.0f)
        # Degenerate path (0x40..0x50): write (0, 0, 1) and return
        SW(ZERO, 0, A0),              # 0x40: dir.x = 0.0f
        SW(ZERO, 4, A0),              # 0x44: dir.y = 0.0f
        SW(AT,   8, A0),              # 0x48: dir.z = 1.0f
        JR(RA),                       # 0x4C: return
        NOP(),                        # 0x50: delay slot
        # Normal path (0x54..0x58): tail-call original vec_normalize
        J(0x00117450),                # 0x54: j 0x00117450
        NOP(),                        # 0x58: delay slot
    ]
    return ins

def find_arabic_font():
    candidates = [
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\seguisb.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    raise FileNotFoundError("No Arabic-capable bold TTF font found")

def render_checkpoint_arabic(w=128, h=64) -> Image.Image:
    """Render crisp Arabic 'نقطة الحفظ' with royal-purple/blue neon glow matching retail Checkpoint Reached."""
    font_path = find_arabic_font()
    text = "نقطة الحفظ"
    # Use PIL with libraqm if available, else reshape with arabic_reshaper + python-bidi
    try:
        tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        # Test libraqm support
        f_test = ImageFont.truetype(font_path, 24)
        tmp.textbbox((0, 0), text, font=f_test, direction="rtl", language="ar")
        use_raqm = True
    except Exception:
        use_raqm = False

    disp_text = text
    if not use_raqm:
        import arabic_reshaper
        from bidi.algorithm import get_display
        disp_text = get_display(arabic_reshaper.reshape(text))

    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    sz = 34
    while sz > 12:
        font = ImageFont.truetype(font_path, sz)
        kw = {"direction": "rtl", "language": "ar"} if use_raqm else {}
        bb = tmp.textbbox((0, 0), disp_text, font=font, stroke_width=1, **kw)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= w - 18 and th <= h - 18:
            break
        sz -= 1
    font = ImageFont.truetype(font_path, sz)
    kw = {"direction": "rtl", "language": "ar"} if use_raqm else {}
    bb = tmp.textbbox((0, 0), disp_text, font=font, stroke_width=1, **kw)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (w - tw) // 2 - bb[0]
    ty = (h - th) // 2 - bb[1]

    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    # Outer violet/indigo neon glow matching media_1796616907415
    glow1 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow1).text((tx, ty), disp_text, font=font, fill=(95, 55, 255, 235),
                               stroke_width=5, stroke_fill=(95, 55, 255, 235), **kw)
    glow1 = glow1.filter(ImageFilter.GaussianBlur(radius=3.5))
    canvas = Image.alpha_composite(canvas, glow1)

    glow2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow2).text((tx, ty), disp_text, font=font, fill=(140, 110, 255, 255),
                               stroke_width=2, stroke_fill=(140, 110, 255, 255), **kw)
    glow2 = glow2.filter(ImageFilter.GaussianBlur(radius=1.2))
    canvas = Image.alpha_composite(canvas, glow2)

    # Crisp pure white foreground
    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(fg).text((tx, ty), disp_text, font=font, fill=(255, 255, 255, 255),
                            stroke_width=1, stroke_fill=(220, 210, 255, 255), **kw)
    return Image.alpha_composite(canvas, fg)

def find_json_by_prefix(prefix: str) -> Path:
    hits = list(TRANS_ROOT.rglob(f"{prefix}*.json"))
    assert len(hits) == 1, f"Expected 1 JSON for {prefix}, got {hits}"
    return hits[0]

def sha_file(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while True:
            ch = f.read(4 * 1024 * 1024)
            if not ch: break
            h1.update(ch); h256.update(ch)
    return h1.hexdigest(), h256.hexdigest()

def main():
    assert BASE_ISO.exists(), f"Base ISO not found: {BASE_ISO}"
    assert BASE_ISO.stat().st_size == EXPECTED_BASE_SIZE, "Unexpected base ISO size"
    print(f"[1/6] Copying base ISO -> {OUT_ISO.name} ...")
    shutil.copyfile(BASE_ISO, OUT_ISO)

    # 2. Patch SLUS_209.83
    with OUT_ISO.open("r+b") as iso:
        iso.seek(ELF_ISO_OFFSET)
        elf = bytearray(iso.read(ELF_SIZE))

        # Verify ALL preserved prior patches (including original 0x01FC0000 heap boundary!)
        preserved = {
            "Original Heap Limit 1 (0x01FC0000)": (0x00107048, 0x3C0201FC),
            "Original Heap Limit 2 (0x01FC0000)": (0x001084AC, 0x3C0501FC),
            "Heap Recovery Call (0x00101EF4)":    (0x00101EF4, 0x0C041FE0),
            "Heap Prev-Null Fix (0x0010805C)":    (0x0010805C, 0x080EAE68),
            "UI Fix V1 Timer Fix":                (0x0010A9CC, 0x080EAE59),
            "UI Fix V2 Arena Buf":                (0x002060D0, 0x24060040),
            "Modern Camera 1":                    (0x001CDCC4, 0x46000547),
            "Modern Camera 2":                    (0x001CDCD4, 0x46000507),
            "Jump Cancel V1":                     (0x001DFEA8, 0x0C0EADC0),
            "Modern Sprint V1":                   (0x001DDC88, 0x0C0EACE0),
            "Modern Respawn V1 H1":               (0x0024EF3C, 0x080EAC00),
            "Modern Respawn V1 H2":               (0x0024E798, 0x080EAC20),
            "Arabic V2 Font Table":               (0x003AB800, 0x05080908),
        }
        for name, (va, exp) in preserved.items():
            got = struct.unpack_from("<I", elf, va - VA_TO_FILE)[0]
            assert got == exp, f"Preservation check FAILED for {name} @ 0x{va:08X}: got 0x{got:08X}, exp 0x{exp:08X}"
        print("[2/6] All 13 prior patches verified intact (including original 0x01FC0000 heap limit).")

        # Patch A (P0): CCamera::lookAt zero-length/NaN guard (0x00115914 -> 0x003AB100)
        orig_lookat = struct.unpack_from("<I", elf, 0x00115914 - VA_TO_FILE)[0]
        assert orig_lookat == JAL(0x00117450), f"Unexpected 0x00115914: 0x{orig_lookat:08X}"
        cave_ins = build_lookat_guard(0x003AB100)
        cave_off = 0x003AB100 - VA_TO_FILE
        assert all(b == 0 for b in elf[cave_off : cave_off + len(cave_ins)*4]), "Cave 0x003AB100 not zero!"
        for i, w in enumerate(cave_ins):
            struct.pack_into("<I", elf, cave_off + i*4, w)
        struct.pack_into("<I", elf, 0x00115914 - VA_TO_FILE, JAL(0x003AB100))

        # Patch B (P1): Shorten single-xref shop padding string 0x003C5CD8 from 14 -> 6 full-width spaces
        pad_off = 0x003C5CD8 - VA_TO_FILE
        assert elf[pad_off : pad_off + 28] == b"\x81@" * 14, "Unexpected shop padding string at 0x003C5CD8"
        elf[pad_off + 12] = 0x00
        elf[pad_off + 13] = 0x00

        # Patch C (P1): Swap strength<->defense (0x8<->0xA) and focus<->luck (0xC<->0xE) in CShopNormal::setConfirmWndText
        stat_swaps = [
            (0x0021B940, 0x844A000E, 0x844A000C),  # lh $t2, 0xe($v0) -> 0xc($v0) (Arg5 = focus)
            (0x0021B944, 0x84470008, 0x8447000A),  # lh $a3, 0x8($v0) -> 0xa($v0) (Arg2 = defense)
            (0x0021B948, 0x8448000A, 0x84480008),  # lh $t0, 0xa($v0) -> 0x8($v0) (Arg3 = strength)
            (0x0021B94C, 0x8449000C, 0x8449000E),  # lh $t1, 0xc($v0) -> 0xe($v0) (Arg4 = luck)
        ]
        for va, exp, new_w in stat_swaps:
            got = struct.unpack_from("<I", elf, va - VA_TO_FILE)[0]
            assert got == exp, f"Unexpected stat load @ 0x{va:08X}: got 0x{got:08X}, exp 0x{exp:08X}"
            struct.pack_into("<I", elf, va - VA_TO_FILE, new_w)

        iso.seek(ELF_ISO_OFFSET)
        iso.write(elf)

        # Disassemble P0 cave for verification log
        md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 | CS_MODE_LITTLE_ENDIAN)
        print("[3/6] Patched SLUS_209.83 (P0 CCamera::lookAt guard @ 0x003AB100, P1 shop pad 0x003C5CE4, P1 stat swap 0x0021B940..4C).")
        for i in range(len(cave_ins)):
            va = 0x003AB100 + i*4
            ins = list(md.disasm(struct.pack("<I", cave_ins[i]), va))
            print(f"      0x{va:08X}: {ins[0].mnemonic:<8s} {ins[0].op_str}" if ins else f"      0x{va:08X}: 0x{cave_ins[i]:08X}")

        # 3. Patch CTDs (SY0001.CTD, SY0900.CTD, SY1012.CTD) across ALL replicated disc copies!
        char_to_slot, _ = ma.build_slot_table()

        ctd_updates = {
            find_json_by_prefix("G000_SY0001_CTD"): {
                "ct00000.ctd": {
                    832:  ("لديك: %d", False),
                    836:  ("\n%#a\nمقابل [0xF2F4]%d؟", False),
                    1103: ("\nسعر %#a: [0xF2F4]%d\nقوة %+d، دفاع %+d\nتركيز %+d، حظ %+d", False),
                }
            },
            find_json_by_prefix("G000_SY0900_CTD"): {
                "ct100011.ctd": {
                    14: ("لديك: %x", False),
                }
            },
            find_json_by_prefix("G000_SY1012_CTD"): {
                "ct001110.ctd": {
                    7:  ("أليجي:\nعدد المحتجزين في غابة الينبوع\nأو برج النيبوليوم: [0xF950]%x[0xF941]", True),
                    8:  ("أليجي:\nعدد المحتجزين في\nمنجم روكفور: [0xF950]%x[0xF941]", True),
                    9:  ("أليجي:\nعدد المحتجزين في\nجبل تيروار: [0xF950]%x[0xF941]", True),
                    10: ("أليجي:\nعدد المحتجزين في\nأدغال بيكودون: [0xF950]%x[0xF941]", True),
                    11: ("أليجي:\nعدد المحتجزين في\nمعبد مونا: [0xF950]%x[0xF941]", True),
                }
            },
        }

        print("[4/6] Updating SY0001.CTD, SY0900.CTD, and SY1012.CTD across all disc copies...")
        for jp, sub_updates in ctd_updates.items():
            j = json.loads(jp.read_text(encoding="utf-8"))
            for sf in j["subfiles"]:
                sfn = sf["subfile"]
                if sfn in sub_updates:
                    for e in sf["entries"]:
                        if e["index"] in sub_updates[sfn]:
                            e["arabic"] = sub_updates[sfn][e["index"]][0]
            jp.write_text(json.dumps(j, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            for loc in j["disc_locations"]:
                rec_off = loc["member_lba"] * 0x800 + loc["record_index"] * 48
                iso.seek(rec_off + 16)
                cur_lsz, _id, _unk, _type, cur_scnt, cur_rel_lba, cur_comp = struct.unpack("<IIIIIII", iso.read(28))
                live_off = (loc["member_lba"] + cur_rel_lba) * 0x800
                iso.seek(live_off)
                comp = iso.read(cur_scnt * 0x800)
                raw = lz.decompress_rcf_sectors(comp) if cur_comp else comp[:cur_lsz]
                pkg = arc.PackageArchive.parse(raw)
                for pe in pkg.entries:
                    if pe.name in sub_updates:
                        c = ctd.CTDFile.parse(pe.data)
                        for idx, (new_ar, ralign) in sub_updates[pe.name].items():
                            enc = ma.encode_arabic_text(new_ar, char_to_slot, right_align_multiline=ralign)
                            if "%#a" in new_ar:
                                assert b"%#a" in enc, f"Atomic %#a broken in {pe.name}[{idx}]: {enc!r}"
                                assert b"a#" not in enc, f"Reversed a# found in {pe.name}[{idx}]: {enc!r}"
                            if idx == 1103:
                                assert len(enc) <= 90, f"ct00000[1103] too long ({len(enc)}B): {enc!r}"
                            c.strings_raw[idx] = enc
                            if loc == j["disc_locations"][0]:
                                print(f"      {jp.name}:{pe.name}[{idx}] ({len(enc)}B): {enc!r}")
                        pe.data = c.serialize(preserve_trailing_pad=True)
                new_raw = pkg.serialize(align=16, pad_to_orig=True)
                if cur_comp:
                    new_comp = lz.compress_rcf_sectors(new_raw, cur_scnt)
                    assert len(new_comp) == cur_scnt * 0x800
                    iso.seek(live_off)
                    iso.write(new_comp)
                else:
                    assert len(new_raw) <= cur_scnt * 0x800
                    iso.seek(live_off)
                    iso.write(new_raw.ljust(cur_scnt * 0x800, b"\x00"))
                if len(new_raw) != cur_lsz:
                    iso.seek(rec_off + 16)
                    iso.write(struct.pack("<I", len(new_raw)))
            print(f"      Fanned out {jp.name} -> {len(j['disc_locations'])} disc copies.")

        # 4. Localize Checkpoint Reached (check01.tm2) across ALL 12 EF2230.EVT + ALL 12 EF2230.RTM!
        man = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        evt_recs = [r for r in man["all_records"] if r["name"] == "EF2230.EVT"]
        rtm_recs = [r for r in man["all_records"] if r["name"] == "EF2230.RTM"]
        assert len(evt_recs) == 12 and len(rtm_recs) == 12

        # Read template check01.tm2 from first EF2230.EVT @ +0x8E0
        iso.seek(evt_recs[0]["iso_offset"])
        evt0 = bytearray(iso.read(evt_recs[0]["logical_size"]))
        assert evt0[0x8E0:0x8E4] == b"TIM2", "Expected TIM2 at EF2230.EVT+0x8E0"
        orig_tm2_bytes = bytes(evt0[0x8E0 : 0x8E0 + 4224])
        orig_sig = orig_tm2_bytes[0x400:0x440]

        tf = tm2.TIM2File.parse(orig_tm2_bytes)
        ar_img = render_checkpoint_arabic(128, 64)
        OUT_SCREENS.mkdir(parents=True, exist_ok=True)
        ar_img.save(OUT_SCREENS / "checkpoint_v3_arabic_rendered.png")
        tf.pictures[0].encode_from_rgba(ar_img)
        new_tm2_bytes = tf.serialize()
        assert len(new_tm2_bytes) == 4224, f"Expected 4224B TIM2, got {len(new_tm2_bytes)}"
        # Verify round-trip decode
        tm2.TIM2File.parse(new_tm2_bytes).pictures[0].decode_rgba().save(OUT_SCREENS / "checkpoint_v3_arabic_roundtrip.png")

        # Write into ALL 12 EF2230.EVT (+0x8E0)
        for r in evt_recs:
            iso.seek(r["iso_offset"] + 0x8E0)
            assert iso.read(4) == b"TIM2", f"Missing TIM2 in {r['group']} m{r['member_id']} EF2230.EVT"
            iso.seek(r["iso_offset"] + 0x8E0)
            iso.write(new_tm2_bytes)

        # Also update ALL 12 EF2230.RTM (check01.tm2) so RTM and EVT are 100% consistent!
        for r in rtm_recs:
            iso.seek(r["iso_offset"])
            raw = iso.read(r["logical_size"])
            pkg = arc.PackageArchive.parse(raw)
            assert pkg.entries[0].name == "check01.tm2"
            pkg.entries[0].data = new_tm2_bytes
            new_raw = pkg.serialize(align=16, pad_to_orig=True)
            assert len(new_raw) <= r["sector_count"] * 0x800
            iso.seek(r["iso_offset"])
            iso.write(new_raw.ljust(r["sector_count"] * 0x800, b"\x00"))
        print("[5/6] Localized check01.tm2 ('نقطة الحفظ') across ALL 24 disc copies (12 EF2230.EVT + 12 EF2230.RTM).")

    # Verify ZERO original English Checkpoint Reached signatures remain in OUT_ISO!
    rem_hits = 0
    with OUT_ISO.open("rb") as f:
        while True:
            buf = f.read(16 * 1024 * 1024)
            if not buf: break
            if orig_sig in buf:
                rem_hits += 1
    assert rem_hits == 0, f"Found {rem_hits} remaining English Checkpoint Reached chunks!"

    s1, s256 = sha_file(OUT_ISO)
    print(f"[6/6] Built & verified {OUT_ISO.name}!")
    print(f"      Size:    {OUT_ISO.stat().st_size:,d} bytes")
    print(f"      SHA-1:   {s1}")
    print(f"      SHA-256: {s256}")
    print(f"      Remaining English Checkpoint Reached chunks: {rem_hits}")

if __name__ == "__main__":
    main()
