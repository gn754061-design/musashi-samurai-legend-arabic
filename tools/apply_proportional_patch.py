#!/usr/bin/env python3
"""
Restore the exact original Pilot Arabic font (DejaVuSans-Bold, size=14, native
non-supersampled 4bpp quantization) with proportional horizontal placement and
build the minimal 26-instruction proportional-width ELF patch for SLUS_209.83.

ELF Patch Map (zero memory expansion, zero segment header changes):
  - 0x003ab800 (file 0x2ac800, 139 bytes): arabicWidthTable[0..138] for glyphs 940..1078
  - 0x003ab900 (file 0x2ac900,  56 bytes): hook_makePkt_adv (called from 0x0010a3a0)
  - 0x003ab940 (file 0x2ac940,  44 bytes): hook_getSize_adv (called from 0x0010a9d4)
"""

import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_arabic as ar
import musashi_lz84 as lz
import musashi_archive as arc
import musashi_ctd as ctd
import musashi_layout as lay

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
ORIG_ELF = Path("/work/iso_extract/SLUS_209.83")
OUT_ISO = Path("/work/MUSASHI_ORIGINAL_FONT_V2.iso")
OUT_DIR = Path("/work/v2_proportional")
OUT_DIR.mkdir(parents=True, exist_ok=True)

PILOT_FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
PILOT_FONT_SIZE = 14
ELF_ISO_LBA = 881795  # verified from iso9660_inventory.json (/SLUS_209.83;1)


def render_original_pilot_glyph_proportional(ch: str, kind: str) -> tuple[bytes, int, dict]:
    """
    Exact original Pilot rasterizer (DejaVuSans-Bold, size=14, NO supersampling,
    NO aspect squashing, exact CFntMan::fntClut ALPHA_RAMP) with proportional
    left-anchored placement so x += adv joins connected glyphs pixel-to-pixel
    and eliminates excess whitespace around narrow non-joining letters.
    """
    font = ImageFont.truetype(PILOT_FONT_PATH, PILOT_FONT_SIZE)
    canvas = Image.new("L", (32, 32), 0)
    draw = ImageDraw.Draw(canvas)
    draw.text((8, 1), ch, fill=255, font=font)
    bbox = canvas.getbbox()
    out_img = Image.new("L", (16, 16), 0)
    adv = 8
    ink_bbox = [0, 0, 0, 0]

    if bbox is not None:
        x0, y0, x1, y1 = bbox
        w, h = x1 - x0, y1 - y0
        crop = canvas.crop((x0, y0, x1, y1))
        if w > 16 or h > 16:
            scale = min(16.0 / w, 16.0 / h)
            w, h = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
            crop = crop.resize((w, h), Image.Resampling.LANCZOS)
        dy = max(0, min(16 - h, y0 - 1))

        # Proportional horizontal placement inside 16x16 cell (preserving exact original pixels!):
        # Visual LTR order: [final] -> [medial] -> [initial]
        #   - initial: connects LEFT at x=0 -> dx=0, adv = min(16, w + 1) (1px clean right margin)
        #   - medial:  connects LEFT at x=0 and RIGHT at x=adv-1 -> dx=0, adv = max(4, min(16, w))
        #   - final:   connects RIGHT at x=adv-1 -> dx=1 (1px left margin), adv = min(16, w + 1)
        #   - isolated/symbol: dx=1, adv = max(5, min(16, w + 2))
        if kind == "initial":
            dx = 0
            adv = max(5, min(16, w + 1))
        elif kind == "medial":
            dx = 0
            adv = max(4, min(16, w))
        elif kind == "final":
            dx = 1 if (w + 1) <= 16 else 0
            adv = max(5, min(16, dx + w))
        else:
            dx = 1 if (w + 2) <= 16 else 0
            adv = max(5, min(16, w + 2))

        out_img.paste(crop, (dx, dy))

        # Ensure exact 1px edge contact ONLY at x=0 (initial/medial) and x=adv-1 (final/medial)
        px = out_img.load()
        if kind in ("initial", "medial"):
            for sx in range(adv):
                inked = [sy for sy in range(6, 13) if px[sx, sy] >= 100]
                if inked:
                    for sy in inked:
                        for tx in range(0, sx):
                            px[tx, sy] = max(px[tx, sy], px[sx, sy])
                    break
        if kind in ("final", "medial"):
            for sx in range(adv - 1, -1, -1):
                inked = [sy for sy in range(6, 13) if px[sx, sy] >= 100]
                if inked:
                    for sy in inked:
                        for tx in range(sx + 1, adv):
                            px[tx, sy] = max(px[tx, sy], px[sx, sy])
                    break

        obb = out_img.getbbox()
        if obb:
            ink_bbox = list(obb)

    px = out_img.load()
    g = bytearray(128)
    for y in range(16):
        for x in range(0, 16, 2):
            n0 = ar.ALPHA_RAMP[min(15, (px[x, y] * 15 + 127) // 255)]
            n1 = ar.ALPHA_RAMP[min(15, (px[x + 1, y] * 15 + 127) // 255)]
            g[y * 8 + (x >> 1)] = (n1 << 4) | n0

    return bytes(g), adv, {"advance_px": adv, "ink_bbox": ink_bbox}


# --- MIPS R5900 (PS2 EE) Assembler helpers ---
REG = {
    "zero": 0, "at": 1, "v0": 2, "v1": 3,
    "a0": 4, "a1": 5, "a2": 6, "a3": 7,
    "s0": 16, "s1": 17,
}

def enc_addiu(rt, rs, imm): return (0x09 << 26) | (REG[rs] << 21) | (REG[rt] << 16) | (imm & 0xFFFF)
def enc_sltiu(rt, rs, imm): return (0x0B << 26) | (REG[rs] << 21) | (REG[rt] << 16) | (imm & 0xFFFF)
def enc_beqz(rs, offset_words): return (0x04 << 26) | (REG[rs] << 21) | (offset_words & 0xFFFF)
def enc_lui(rt, imm): return (0x0F << 26) | (REG[rt] << 16) | (imm & 0xFFFF)
def enc_addu(rd, rs, rt): return (REG[rs] << 21) | (REG[rt] << 16) | (REG[rd] << 11) | 0x21
def enc_lbu(rt, imm, rs): return (0x24 << 26) | (REG[rs] << 21) | (REG[rt] << 16) | (imm & 0xFFFF)
def enc_lw(rt, imm, rs): return (0x23 << 26) | (REG[rs] << 21) | (REG[rt] << 16) | (imm & 0xFFFF)
def enc_sw(rt, imm, rs): return (0x2B << 26) | (REG[rs] << 21) | (REG[rt] << 16) | (imm & 0xFFFF)
def enc_mult3(rd, rs, rt): return (REG[rs] << 21) | (REG[rt] << 16) | (REG[rd] << 11) | 0x18  # EE 3-op mult
def enc_srl(rd, rt, sa): return (REG[rt] << 16) | (REG[rd] << 11) | ((sa & 0x1F) << 6) | 0x02
def enc_j(target_va): return (0x02 << 26) | ((target_va >> 2) & 0x03FFFFFF)
def enc_nop(): return 0


def patch_elf(orig_elf_bytes: bytes, width_table: bytes) -> bytes:
    assert len(width_table) == 139
    elf = bytearray(orig_elf_bytes)

    def va_to_off(va: int) -> int:
        # Single LOAD segment: VirtAddr 0x00100000 -> FileOff 0x001000
        return va - 0x00100000 + 0x001000

    # Verify target cave 0x003ab800..0x003ab980 is 100% zero
    assert all(b == 0 for b in elf[va_to_off(0x003AB800) : va_to_off(0x003AB980)]), "Cave not zero!"

    # Verify exact original instructions at both hook sites
    orig_10a3a0 = struct.unpack_from("<4I", elf, va_to_off(0x0010A3A0))
    assert orig_10a3a0 == (0x8E220064, 0x8E230038, 0x00431021, 0xAE220064), f"Unexpected 10a3a0: {[hex(x) for x in orig_10a3a0]}"
    orig_10a9d4 = struct.unpack_from("<2I", elf, va_to_off(0x0010A9D4))
    assert orig_10a9d4 == (0x8E020038, 0x02228821), f"Unexpected 10a9d4: {[hex(x) for x in orig_10a9d4]}"

    # 1. Write 139-byte Arabic width table at VA 0x003ab800
    elf[va_to_off(0x003AB800) : va_to_off(0x003AB800) + 139] = width_table

    # 2. Write hook_makePkt_adv at VA 0x003ab900 (14 instructions = 56 bytes)
    # Entry: s0 = glyph_index, s1 = CFnt*, v1 = this->m_fontSize
    hook1 = [
        enc_addiu("v0", "s0", -940),       # 3ab900: v0 = s0 - 940
        enc_sltiu("a0", "v0", 139),        # 3ab904: a0 = (v0 < 139)
        enc_beqz("a0", 7),                 # 3ab908: if !a0 -> 3ab90c + 7*4 = 3ab928
        enc_lui("a0", 0x003B),             # 3ab90c: (delay) a0 = 0x003b0000
        enc_addiu("a0", "a0", -0x4800),    # 3ab910: a0 = 0x003ab800
        enc_addu("a0", "a0", "v0"),        # 3ab914: a0 = &table[s0 - 940]
        enc_lbu("a0", 0, "a0"),            # 3ab918: a0 = width_px
        enc_mult3("v1", "a0", "v1"),       # 3ab91c: v1 = width_px * m_fontSize
        enc_srl("v1", "v1", 4),            # 3ab920: v1 >>= 4
        enc_nop(),                         # 3ab924: pad
        enc_lw("v0", 100, "s1"),           # 3ab928: v0 = this->m_curX
        enc_addu("v0", "v0", "v1"),        # 3ab92c: v0 += advance
        enc_j(0x0010A3B0),                 # 3ab930: return to CFnt::makePkt
        enc_sw("v0", 100, "s1"),           # 3ab934: (delay) this->m_curX = v0
    ]
    struct.pack_into(f"<{len(hook1)}I", elf, va_to_off(0x003AB900), *hook1)

    # Patch CFnt::makePkt @ 0x0010a3a0
    struct.pack_into(
        "<4I", elf, va_to_off(0x0010A3A0),
        enc_j(0x003AB900),
        enc_lw("v1", 56, "s1"),            # delay slot: v1 = this->m_fontSize
        enc_nop(),
        enc_nop(),
    )

    # 3. Write hook_getSize_adv at VA 0x003ab940 (11 instructions = 44 bytes)
    # Entry: v1 = glyph_index, s0 = CFnt*, s1 = cur_line_width, v0 = this->m_fontSize
    hook2 = [
        enc_addiu("v1", "v1", -940),       # 3ab940: v1 = glyph_index - 940
        enc_sltiu("a0", "v1", 139),        # 3ab944: a0 = (v1 < 139)
        enc_beqz("a0", 6),                 # 3ab948: if !a0 -> 3ab94c + 6*4 = 3ab964
        enc_lui("a0", 0x003B),             # 3ab94c: (delay) a0 = 0x003b0000
        enc_addiu("a0", "a0", -0x4800),    # 3ab950: a0 = 0x003ab800
        enc_addu("a0", "a0", "v1"),        # 3ab954: a0 = &table[v1]
        enc_lbu("a0", 0, "a0"),            # 3ab958: a0 = width_px
        enc_mult3("v0", "a0", "v0"),       # 3ab95c: v0 = width_px * m_fontSize
        enc_srl("v0", "v0", 4),            # 3ab960: v0 >>= 4
        enc_j(0x0010A9DC),                 # 3ab964: return to CFnt::getSize
        enc_addu("s1", "s1", "v0"),        # 3ab968: (delay) s1 += advance
    ]
    struct.pack_into(f"<{len(hook2)}I", elf, va_to_off(0x003AB940), *hook2)

    # Patch CFnt::getSize @ 0x0010a9d4
    struct.pack_into(
        "<2I", elf, va_to_off(0x0010A9D4),
        enc_j(0x003AB940),
        enc_lw("v0", 56, "s0"),            # delay slot: v0 = this->m_fontSize
    )
    return bytes(elf)


def encode_arabic_proportional(text: str, char_to_slot: dict, width_by_glyph: dict, wtable: bytes) -> bytes:
    """Encode Arabic text with right-alignment measured using TRUE proportional widths!"""
    raw = ar.encode_arabic_text(text, char_to_slot, right_align_multiline=False, wtable=wtable)
    lines = raw.split(b"\n")
    if len(lines) <= 1:
        return raw

    def measure_prop(ln: bytes) -> int:
        tot = 0
        i = 0
        n = len(ln)
        while i < n:
            b = ln[i]
            if b >= 0xF0 and i + 1 < n:
                i += 2
            elif b >= 0x80 and i + 1 < n:
                b2 = ln[i + 1]
                trail = (b2 - 0x40) if b2 < 0x7F else (b2 - 0x41)
                row = ((b + 127) & 0xFF) if b < 0x84 else ((b + 123) & 0xFF)
                gidx = row * 188 + trail
                tot += width_by_glyph.get(gidx, 16)
                i += 2
            elif b == 0x20:
                tot += 8
                i += 1
            elif 0x21 <= b <= 0x7E:
                tot += wtable[b - 0x20] if (b - 0x20) < len(wtable) else 8
                i += 1
            else:
                i += 1
        return tot

    widths = [measure_prop(ln) for ln in lines]
    max_w = max(widths)
    aligned = []
    for ln, w in zip(lines, widths):
        if w > 0 and w < max_w:
            pad = (max_w - w + 4) // 8
            aligned.append((b" " * pad) + ln)
        else:
            aligned.append(ln)
    return b"\n".join(aligned)


def main():
    char_to_slot, slot_list = ar.build_slot_table()
    wtable = lay.get_proportional_width_table()

    # 1. Build proportional original-Pilot VTM + 139-byte width table
    with BASE_ISO.open("rb") as f:
        f.seek(0x29DB4 * 0x800)
        orig_vtm_raw = lz.decompress_rcf_sectors(f.read(0xBB * 0x800))

    vtm_mod = bytearray(orig_vtm_raw)
    FNT_OFF = 0x2F40
    width_bytes = bytearray(139)
    width_by_glyph = {}
    metrics_doc = []

    for idx, info in enumerate(slot_list):
        g, adv, m = render_original_pilot_glyph_proportional(info["char"], info["kind"])
        gidx = info["glyph_index"]
        vtm_mod[FNT_OFF + gidx * 128 : FNT_OFF + (gidx + 1) * 128] = g
        width_bytes[idx] = adv
        width_by_glyph[gidx] = adv
        metrics_doc.append({**info, **m})

    vtm_comp = lz.compress_rcf_sectors(bytes(vtm_mod), target_sectors=0xBB)
    assert lz.decompress_rcf_sectors(vtm_comp) == bytes(vtm_mod)
    (OUT_DIR / "v2_vtm_comp.bin").write_bytes(vtm_comp)
    (OUT_DIR / "pilot_proportional_metrics.json").write_text(json.dumps(metrics_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[PASS] Original Pilot font (DejaVuSans-Bold 14) proportional bank built: avg_adv={sum(width_bytes)/139:.2f}px, VTM sha1={hashlib.sha1(vtm_comp).hexdigest()[:12]}")

    # 2. Patch SLUS_209.83 ELF
    orig_elf = ORIG_ELF.read_bytes()
    patched_elf = patch_elf(orig_elf, bytes(width_bytes))
    (OUT_DIR / "SLUS_209.83.patched").write_bytes(patched_elf)
    print(f"[PASS] Patched SLUS_209.83 ({len(patched_elf)} bytes, sha1={hashlib.sha1(patched_elf).hexdigest()[:12]})")

    # 3. Rebuild pilot CTDs with TRUE proportional right-alignment!
    TRANS = Path("/work/translations")
    index = json.loads((TRANS / "index.json").read_text())
    ctd_patches = []
    with BASE_ISO.open("rb") as iso:
        for item in index:
            doc = json.loads((TRANS / item["file"]).read_text(encoding="utf-8"))
            mod_cnt = sum(1 for sf in doc["subfiles"] for e in sf["entries"] if e.get("arabic", "").strip())
            if mod_cnt == 0:
                continue
            loc0 = doc["disc_locations"][0]
            iso.seek(loc0["iso_offset"])
            orig_c = iso.read(loc0["sector_count"] * 0x800)
            orig_r = lz.decompress_rcf_sectors(orig_c) if loc0["is_compressed"] else orig_c[: loc0["logical_size"]]
            pkg = arc.PackageArchive.parse(orig_r)
            sf_map = {sf["subfile"]: sf for sf in doc["subfiles"]}
            for entry in pkg.entries:
                sf = sf_map[entry.name]
                parsed = ctd.CTDFile.parse(entry.data)
                for e in sf["entries"]:
                    ar_t = e.get("arabic", "").strip()
                    if not ar_t:
                        continue
                    parsed.strings_raw[e["index"]] = encode_arabic_proportional(ar_t, char_to_slot, width_by_glyph, wtable)
                new_sub = parsed.serialize(preserve_trailing_pad=False)
                if len(new_sub) < len(entry.data):
                    new_sub += b"\x00" * (len(entry.data) - len(new_sub))
                entry.data = new_sub
            new_r = pkg.serialize(pad_to_orig=True)
            new_lsize = len(new_r)
            if doc["is_compressed"]:
                new_p = lz.compress_rcf_sectors(new_r, target_sectors=doc["sector_count"])
                assert lz.decompress_rcf_sectors(new_p) == new_r
            else:
                assert new_lsize <= doc["sector_count"] * 0x800
                new_p = new_r.ljust(doc["sector_count"] * 0x800, b"\x00")
            ctd_patches.append((doc, new_p, new_lsize))

    # 4. Build /work/MUSASHI_ORIGINAL_FONT_V2.iso cleanly from base ISO
    print(f"Building {OUT_ISO} from read-only base ISO...")
    shutil.copyfile(BASE_ISO, OUT_ISO)
    with OUT_ISO.open("r+b") as f:
        # Write patched SLUS_209.83 at LBA 881795 (verify original matches first!)
        f.seek(ELF_ISO_LBA * 0x800)
        assert f.read(len(orig_elf)) == orig_elf, "ISO ELF LBA mismatch!"
        f.seek(ELF_ISO_LBA * 0x800)
        f.write(patched_elf)
        # Write proportional Pilot SY0001.VTM at LBA 0x29db4
        f.seek(0x29DB4 * 0x800)
        f.write(vtm_comp)
        # Write all pilot CTDs + CRcf logical_size updates
        for doc, new_p, new_lsize in ctd_patches:
            for loc in doc["disc_locations"]:
                f.seek(loc["iso_offset"])
                f.write(new_p)
                if new_lsize != doc["logical_size"]:
                    rec_off = loc["member_lba"] * 0x800 + loc["record_index"] * 48
                    f.seek(rec_off + 16)
                    f.write(struct.pack("<I", new_lsize))

    print(f"[PASS] Built {OUT_ISO} ({OUT_ISO.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
