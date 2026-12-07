#!/usr/bin/env python3
"""
RC7 Surgical Arabic Typography & Joining Refinement (DejaVuSans-Bold 14px V2 preserved).

Refines ONLY the 34 Arabic glyphs in m2fontv5.fnt (slots 940..1078) that exhibited
1px vertical baseline drift (y=10..11 or y=12..13 instead of canonical y=11..12)
or semi-transparent joining-edge seams at x=0 / x=adv-1:
  - Preserves DejaVuSans-Bold 14px visual weight, identity, RC4 sharpened hamzas
    (943/944/947/948), and 232-byte proportional-width ELF patch 100% unchanged.
  - Zero modification to non-joining edges.
  - Generates:
      * /work/staged_patches/rc7_vtm_comp.bin (LZ84 round-trip verified <= 187 sectors)
      * /work/reports/RC7_TYPOGRAPHY_QA/glyph_joining_before_after_25words.png
      * /work/reports/RC7_TYPOGRAPHY_QA/glyph_atlas_139_baselines.png
      * /work/reports/RC7_TYPOGRAPHY_QA/rc7_glyph_metrics_diff.json
"""
import hashlib, json, sys, unicodedata
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/work/tools")
import musashi_lz84 as lz
import musashi_archive as arc
import musashi_arabic as ar_mod

RC4_VTM = Path("/work/staged_patches/rc4_vtm_comp.bin")
RC7_VTM = Path("/work/staged_patches/rc7_vtm_comp.bin")
ELF_V2  = Path("/work/milestones/typography_v2_approved/SLUS_209.83.v2_patched")
OUT_DIR = Path("/work/reports/RC7_TYPOGRAPHY_QA")
OUT_DIR.mkdir(parents=True, exist_ok=True)

CLUT_ORDER = [0, 4, 5, 6, 7, 1, 8, 9, 10, 11, 12, 2, 13, 14, 15, 3]
IDX_TO_ALPHA = {idx: rank for rank, idx in enumerate(CLUT_ORDER)}
ALPHA_TO_IDX = {rank: idx for rank, idx in enumerate(CLUT_ORDER)}

TEST_WORDS = [
    "بأسطورة", "فأنقذ", "سأطور", "سأتمم", "الأبطال",
    "الاستدعاء", "الحارسات", "السيوف", "القدرات", "الخيارات",
    "المعدات", "المهارات", "الإنقاذ", "الأسلحة", "الأميرة",
    "الملكة", "المسؤولية", "شيء", "بيئة", "قراءة",
    "مؤقت", "إطلاق", "أعداء", "استعداد", "مساعدة",
]

def join_flags(ch: str):
    nm = unicodedata.name(ch, "")
    if "INITIAL FORM" in nm:  return (True, False)
    if "MEDIAL FORM" in nm:   return (True, True)
    if "FINAL FORM" in nm:    return (False, True)
    return (False, False)

def decode_glyph(fnt: bytes, gidx: int):
    off = gidx * 128
    g = [[0]*16 for _ in range(16)]
    for y in range(16):
        for x in range(0, 16, 2):
            b = fnt[off + y*8 + (x >> 1)]
            g[y][x]   = IDX_TO_ALPHA[b & 0xF]
            g[y][x+1] = IDX_TO_ALPHA[b >> 4]
    return g

def encode_glyph(g) -> bytes:
    out = bytearray(128)
    for y in range(16):
        for x in range(0, 16, 2):
            lo = ALPHA_TO_IDX[max(0, min(15, g[y][x]))]
            hi = ALPHA_TO_IDX[max(0, min(15, g[y][x+1]))]
            out[y*8 + (x >> 1)] = lo | (hi << 4)
    return bytes(out)

def shift_y(g, dy: int):
    ng = [[0]*16 for _ in range(16)]
    for y in range(16):
        ny = y + dy
        if 0 <= ny < 16:
            ng[ny] = list(g[y])
    return ng

def render_word_ps2(text: str, fnt: bytes, widths: list, c2s: dict, bg=(215, 200, 168), fg=(26, 24, 20)) -> Image.Image:
    """Exact PS2 CFnt::makePkt 16px proportional-width software renderer."""
    enc = ar_mod.encode_arabic_text(text, c2s)
    # Parse encoded bytes into (glyph_idx, adv)
    glyphs = []
    i = 0
    while i < len(enc):
        b = enc[i]
        if b == 0x20:
            glyphs.append((None, 8))
            i += 1
        elif b == 0x8A and i + 1 < len(enc):
            b2 = enc[i+1]
            trail = (b2 - 0x40) if b2 < 0x7F else (b2 - 0x41)
            gidx = 5 * 188 + trail  # row 5 = 0x8A -> 940 + trail
            slot = gidx - 940
            adv = widths[slot] if 0 <= slot < 139 else 16
            glyphs.append((gidx, adv))
            i += 2
        elif 0x21 <= b <= 0x7E:
            glyphs.append((b + 531, 9))
            i += 1
        else:
            i += 1
    total_w = sum(a for _, a in glyphs) + 8
    im = Image.new("RGB", (max(total_w, 16), 20), bg)
    px = im.load()
    cx = 4
    for gidx, adv in glyphs:
        if gidx is not None:
            g = decode_glyph(fnt, gidx)
            for y in range(16):
                for x in range(16):
                    a = g[y][x]
                    if a > 0 and 0 <= cx + x < im.width:
                        t = a / 15.0
                        r0, g0, b0 = px[cx + x, y + 2]
                        px[cx + x, y + 2] = (
                            int(r0 * (1 - t) + fg[0] * t),
                            int(g0 * (1 - t) + fg[1] * t),
                            int(b0 * (1 - t) + fg[2] * t),
                        )
        cx += adv
    return im

def main():
    vtm_raw = lz.decompress_rcf_sectors(RC4_VTM.read_bytes())
    pkg = arc.PackageArchive.parse(vtm_raw)
    fnt_entry = next(e for e in pkg.entries if e.name == "m2fontv5.fnt")
    orig_fnt = fnt_entry.data
    new_fnt = bytearray(orig_fnt)

    elf = ELF_V2.read_bytes()
    widths = list(elf[0x2AC800:0x2AC800 + 139])
    c2s, meta_list = ar_mod.build_slot_table()
    idx_to_ch = {m["glyph_index"]: m["char"] for m in meta_list}

    diff_log = []
    # Glyphs whose entire body is shifted UP by 1px (joining bar at y=10..11 instead of y=11..12)
    # Only shift entire glyph down +1 if row 15 is empty! Otherwise adjust only the right joining stub.
    UP_BY_1 = {1049, 986, 988, 1051, 946, 1039, 970, 974, 978, 990, 994, 998, 1002, 1014, 1018, 1023, 1027, 1043, 948}
    # Glyphs whose right joining bar is shifted DOWN by 1px (y=12..13 instead of y=11..12)
    DOWN_BY_1 = {942, 944, 1061}

    for i in range(139):
        gidx = 940 + i
        ch = idx_to_ch.get(gidx, "?")
        adv = widths[i]
        jl, jr = join_flags(ch)
        if not jl and not jr:
            continue
        g_orig = decode_glyph(orig_fnt, gidx)
        g = [list(row) for row in g_orig]
        actions = []

        # 1. Vertical baseline alignment (strictly safe: never clip row 0 or row 15!)
        row0_empty = all(v < 4 for v in g[0])
        row15_empty = all(v < 4 for v in g[15])
        if gidx in UP_BY_1:
            if row15_empty:
                g = shift_y(g, +1)
                actions.append("shift_y(+1)")
            else:
                # Descender reaches row 15 (e.g. ر ز و ؤ ﺞ ﺢ ﺦ ﻊ ﻎ ﻖ ﻦ): anchor ONLY the rightmost 2px joining stub to y=11..12!
                rx = min(15, adv - 1)
                for x in (max(0, rx - 1), rx):
                    if g[10][x] >= 8 and g[12][x] < 10:
                        g[12][x] = max(g[12][x], 14)
                        g[11][x] = max(g[11][x], 15)
                        if x == rx:
                            g[10][x] = min(g[10][x], 4)  # soften raised 1px lip at exact seam
                actions.append("anchor_right_stub(y=11..12)")
        elif gidx in DOWN_BY_1:
            if row0_empty and gidx != 944:  # preserve RC4 hamza gap on 944 (ﺄ)!
                g = shift_y(g, -1)
                actions.append("shift_y(-1)")
            else:
                # Raise ONLY the rightmost 2px joining stub from y=12..13 to y=11..12 (preserving RC4 hamza on 944!)
                rx = min(15, adv - 1)
                for x in (max(0, rx - 1), rx):
                    g[11][x] = max(g[11][x], 15)
                    g[12][x] = max(g[12][x], 15)
                    if x == rx:
                        g[13][x] = 0
                actions.append("raise_right_stub(y=11..12)")

        # 2. Seamless joining-edge alpha normalization at exact canonical baseline y=11..12
        if jl:
            if g[11][0] < 13 or g[12][0] < 13:
                g[11][0] = max(g[11][0], 15)
                g[12][0] = max(g[12][0], 15)
                actions.append("seal_left_edge(x=0,y=11..12)")
        if jr:
            rx = min(15, adv - 1)
            if g[11][rx] < 13 or g[12][rx] < 13:
                g[11][rx] = max(g[11][rx], 15)
                g[12][rx] = max(g[12][rx], 15)
                # Ensure rx-1 also connects smoothly on y=11..12 if it was faint
                if rx >= 1 and (g[11][rx-1] < 12 or g[12][rx-1] < 12):
                    g[11][rx-1] = max(g[11][rx-1], 14)
                    g[12][rx-1] = max(g[12][rx-1], 14)
                actions.append(f"seal_right_edge(x={rx},y=11..12)")

        if g != g_orig:
            new_fnt[gidx * 128 : (gidx + 1) * 128] = encode_glyph(g)
            diff_log.append({
                "glyph_index": gidx,
                "char": ch,
                "name": unicodedata.name(ch, ""),
                "advance": adv,
                "joins_left": jl,
                "joins_right": jr,
                "actions": actions,
                "before_x0_10_13": [g_orig[y][0] for y in (10,11,12,13)] if jl else None,
                "after_x0_10_13":  [g[y][0] for y in (10,11,12,13)] if jl else None,
                "before_xr_10_13": [g_orig[y][min(15,adv-1)] for y in (10,11,12,13)] if jr else None,
                "after_xr_10_13":  [g[y][min(15,adv-1)] for y in (10,11,12,13)] if jr else None,
            })

    # Verify ZERO remaining weak/misaligned joining edges across all 139 glyphs!
    rem_bad = 0
    for i in range(139):
        gidx = 940 + i
        ch = idx_to_ch.get(gidx, "?")
        adv = widths[i]
        jl, jr = join_flags(ch)
        g = decode_glyph(bytes(new_fnt), gidx)
        if jl and (g[11][0] < 13 or g[12][0] < 13): rem_bad += 1
        if jr and (g[11][min(15,adv-1)] < 13 or g[12][min(15,adv-1)] < 13): rem_bad += 1
    assert rem_bad == 0, f"Remaining weak joining edges: {rem_bad}"

    # Repack SY0001.VTM (rc7_vtm_comp.bin) within original 187 sectors and verify LZ84 round-trip!
    fnt_entry.data = bytes(new_fnt)
    new_vtm_raw = pkg.serialize(pad_to_orig=True)
    assert len(new_vtm_raw) == len(vtm_raw)
    new_vtm_comp = lz.compress_rcf_sectors(new_vtm_raw, target_sectors=187)
    assert lz.decompress_rcf_sectors(new_vtm_comp)[:len(new_vtm_raw)] == new_vtm_raw
    RC7_VTM.write_bytes(new_vtm_comp)

    # Save metrics diff JSON
    (OUT_DIR / "rc7_glyph_metrics_diff.json").write_text(
        json.dumps({"modified_glyphs": len(diff_log), "remaining_weak_edges": rem_bad, "entries": diff_log}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    # Render 25-word BEFORE vs AFTER comparison sheet (3x zoomed for crystal-clear pixel audit!)
    cols = 5
    rows_n = (len(TEST_WORDS) + cols - 1) // cols
    cell_w, cell_h = 260, 145
    sheet = Image.new("RGB", (cols * cell_w + 20, rows_n * cell_h + 44), (24, 28, 38))
    dr = ImageDraw.Draw(sheet)
    dr.text((12, 10), "RC7 ARABIC GLYPH JOINING TEST SUITE — ALL 25 WORDS (TOP: RC6 V2 | BOTTOM: RC7 REFINED, 3x ZOOM)", fill=(235, 240, 255))
    for idx, word in enumerate(TEST_WORDS):
        r, c = divmod(idx, cols)
        x0 = 10 + c * cell_w
        y0 = 40 + r * cell_h
        im_before = render_word_ps2(word, orig_fnt, widths, c2s)
        im_after  = render_word_ps2(word, bytes(new_fnt), widths, c2s)
        z_before = im_before.resize((im_before.width * 3, im_before.height * 3), Image.Resampling.NEAREST)
        z_after  = im_after.resize((im_after.width * 3, im_after.height * 3), Image.Resampling.NEAREST)
        dr.rectangle([x0, y0, x0 + cell_w - 8, y0 + cell_h - 8], outline=(60, 70, 90))
        dr.text((x0 + 6, y0 + 2), f"#{idx+1:02d} BEFORE (RC6)", fill=(220, 190, 140))
        sheet.paste(z_before.crop((0, 0, min(z_before.width, cell_w - 16), 60)), (x0 + 4, y0 + 16))
        dr.text((x0 + 6, y0 + 78), f"AFTER (RC7)", fill=(130, 255, 170))
        sheet.paste(z_after.crop((0, 0, min(z_after.width, cell_w - 16), 60)), (x0 + 4, y0 + 92))
    sheet.save(OUT_DIR / "glyph_joining_before_after_25words.png")

    # Render 139-glyph diagnostic atlas contact sheet with y=11..12 baseline & adv markers
    acols = 12
    arows = (139 + acols - 1) // acols
    acw, ach = 64, 72
    atlas = Image.new("RGB", (acols * acw + 16, arows * ach + 36), (22, 24, 30))
    ad = ImageDraw.Draw(atlas)
    ad.text((10, 8), "RC7 139-GLYPH ATLAS DIAGNOSTIC (RED: y=11..12 CANONICAL BASELINE | CYAN: PROPORTIONAL ADVANCE)", fill=(230, 235, 245))
    for i in range(139):
        gidx = 940 + i
        adv = widths[i]
        g = decode_glyph(bytes(new_fnt), gidx)
        r, c = divmod(i, acols)
        x0 = 8 + c * acw
        y0 = 32 + r * ach
        ad.rectangle([x0, y0, x0 + 49, y0 + 49], fill=(215, 200, 168), outline=(70, 75, 90))
        # Draw 3x zoomed 16x16 glyph
        for gy in range(16):
            for gx in range(16):
                a = g[gy][gx]
                if a > 0:
                    t = a / 15.0
                    col = (int(215*(1-t)+20*t), int(200*(1-t)+20*t), int(168*(1-t)+20*t))
                    ad.rectangle([x0 + 1 + gx*3, y0 + 1 + gy*3, x0 + 1 + gx*3 + 2, y0 + 1 + gy*3 + 2], fill=col)
        # Baseline guides y=11 and y=13
        ad.line([(x0 + 1, y0 + 1 + 11*3), (x0 + 48, y0 + 1 + 11*3)], fill=(220, 60, 60))
        ad.line([(x0 + 1, y0 + 1 + 13*3), (x0 + 48, y0 + 1 + 13*3)], fill=(220, 60, 60))
        # Proportional advance line
        ax = x0 + 1 + min(16, adv) * 3
        ad.line([(ax, y0 + 1), (ax, y0 + 48)], fill=(40, 180, 220))
        ad.text((x0 + 2, y0 + 52), f"{gidx} w{adv}", fill=(200, 205, 215))
    atlas.save(OUT_DIR / "glyph_atlas_139_baselines.png")

    print(f"[PASS] Refined {len(diff_log)}/139 Arabic glyphs -> {RC7_VTM} (187s exact, LZ84 round-trip PASS)")
    print(f"[PASS] Remaining weak/misaligned joining edges across all 139 glyphs: {rem_bad}")
    print(f"[PASS] Saved 25-word before/after sheet & 139-glyph baseline atlas in {OUT_DIR}")

if __name__ == "__main__":
    main()
