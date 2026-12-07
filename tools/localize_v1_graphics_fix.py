#!/usr/bin/env python3
"""
MUSASHI: SAMURAI LEGEND (SLUS-20983)
RC7 + Modern Camera + Jump Cancel V1 — Exhaustive Graphics Fix & Loading Screen Quality Patch

Base ISO (immutable): /work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso
Baseline assets (clean retail): /roms/base/MUSASHI_SLUS-20983.iso
Output ISO: /work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso

Fixes:
  1. Loading Screen Quality (SY5000.RTM anim_001..003 [9 cells], SY0001.RTM rec 2 & 3 loading.tm2):
     - Eliminates blurry white shadow smear on SY0001:loading.tm2 and tiny jagged 14px text on SY5000.
     - Renders 4x supersampled IBMPlexSansArabic-Medium "جارٍ التحميل..." with crisp separated
       kasratan ('ٍ') directly matching Musashi's figure weight and vertical gradient indices [3->1].
  2. All 6 Stage/Location Intro Titles (st1..st6, 128x256 4bpp rot90, all disc copies):
     - MP10001:st1.tm2 (Wellspring Woods -> غابة الينبوع)
     - MP20001:st2.tm2 (Roquefort Mine -> منجم روكفور, matching royal/icy blue palette)
     - MP30001:st3.tm2 (Mount Terroir -> جبل تيروار)
     - MP40001:st4.tm2 (Picodon Jungle -> أدغال بيكودون)
     - MP50001:st5.tm2 (Mouna Temple -> معبد مونا)
     - MP60001/MP60024:st6.tm2 (Rampart Isle -> جزيرة الحصن)
  3. All 6 Great Arcana + All 24 Sword Skills (128x512 8bpp rot90):
     - PL0006 (Maelstrom -> الدوامة) across all 6 EN copies (restoring rec=1 JP to clean retail).
     - PL0011..PL0015 (Tremor Thrust -> الطعنة الزلزالية, Hydro/Pyro Blast, Hurlwind, Shadow Warrior)
       across all 12 disc copies each (previously only 1/12 was patched!).
     - PL0101..PL0147 (24 Sword Skills): fixes ALL 11 mis-mapped filenames AND patches BOTH rec=0
       and rec=1 English copies (leaving only PL0107 rec=0 JP kanji untouched).
  4. Missed UI / Arena / Boss Duplicate / Banner Textures:
     - MP70001.RTM (11 copies) + ME6000.RTM (6 copies): FIGHT!/YOU WIN!/YOU LOSE! -> قاتل!/انتصرت!/خسرت!
       using premultiplied-alpha glow rendering (fixes dark halo box artifacts on ME6000 too).
     - MP20013.RTM (2 copies): Scarlet Kraken -> الكراكن القرمزي
     - SY0001.RTM (rec 2 & 3) + ME2000.RTM (rec 0 & 1): menu00.tm2 (COMPLETED! -> تم!, Level Up!! -> مستوى جديد!)
     - soon.tm2 across MP40001/40002/40004/40008/40011 + SY4900/4901 (13 copies): COMING SOON!! -> قريباً!!
"""

import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
INPUT_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
OUTPUT_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX.iso")
MANIFEST = Path("/work/translations/manifest.json")
COMPARE_DIR = Path("/work/reports/GRAPHICS_FIX_COMPARE")
STAGED_DIR = Path("/work/staged_artwork_v1_fix")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_IBM_MED = "/work/fonts/IBMPlexSansArabic-Medium.ttf"

# Hashes identifying Japanese records that SLUS-20983 does NOT display (must remain untouched)
JP_PL0006_SHA1_PREFIX = "c9c156ba"  # img_data+clut_data base of 秘奥義 大魔刃
JP_PL0107_SHA1_PREFIX = "faeff4df"  # img_data+clut_data base of 秘剣回転斬り

STAGE_TITLES = [
    ("MP10001.RTM", "st1.tm2", "Wellspring Woods", "غابة الينبوع", 69, False),
    ("MP20001.RTM", "st2.tm2", "Roquefort Mine", "منجم روكفور", 69, True),
    ("MP30001.RTM", "st3.tm2", "Mount Terroir", "جبل تيروار", 62, False),
    ("MP40001.RTM", "st4.tm2", "Picodon Jungle", "أدغال بيكودون", 64, False),
    ("MP50001.RTM", "st5.tm2", "Mouna Temple", "معبد مونا", 60, False),
    ("MP60001.RTM", "st6.tm2", "Rampart Isle", "جزيرة الحصن", 54, False),
    ("MP60024.RTM", "st6.tm2", "Rampart Isle", "جزيرة الحصن", 54, False),
]

ARCANA_BANNERS = [
    ("PL0006.RTM", "arcana_kai.tm2",  "Maelstrom",      "الدوامة"),
    ("PL0011.RTM", "arcana_ti.tm2",   "Tremor Thrust",  "الطعنة الزلزالية"),
    ("PL0012.RTM", "arcana_mizu.tm2", "Hydro Blast",    "انفجار الماء"),
    ("PL0013.RTM", "arcana_hi.tm2",   "Pyro Blast",     "انفجار النار"),
    ("PL0014.RTM", "arcana_kaze.tm2", "Hurlwind",       "عاصفة الريح"),
    ("PL0015.RTM", "arcana_sora.tm2", "Shadow Warrior", "محارب الظل"),
]

# Verified 1:1 from retail BASE_ISO PNG captures + SY0001.CTD:0607..0632 Abilities Menu
SKILL_BANNERS = [
    ("PL0101.RTM", "g_thrust.tm2",  "Paralyzing Palm",  "راحة الشلل"),
    ("PL0103.RTM", "renzoku.tm2",   "Chain Attack",     "الهجوم المتسلسل"),
    ("PL0105.RTM", "juumonji.tm2",  "Banishing Blade",  "النصل الطارد"),
    ("PL0107.RTM", "kaiten1.tm2",   "Three Sixty",      "الدوران الكامل"),
    ("PL0109.RTM", "tsuki1.tm2",    "Sonic Thrust",     "الطعنة الصوتية"),
    ("PL0111.RTM", "tsuki2.tm2",    "Infernal Strike",  "الضربة الجهنمية"),
    ("PL0113.RTM", "juumonji2.tm2", "X-Stream",         "التيار المتقاطع"),
    ("PL0115.RTM", "sanmai.tm2",    "Fish Fillet",      "تقطيع السمك"),
    ("PL0117.RTM", "mijin.tm2",     "Slice and Dice",   "التقطيع السريع"),
    ("PL0119.RTM", "juumonji3.tm2", "Celestial Strike", "الضربة السماوية"),
    ("PL0121.RTM", "slice.tm2",     "Leaping Tiger",    "النمر الوثّاب"),
    ("PL0123.RTM", "igeta.tm2",     "Double Cross",     "الضربة المزدوجة"),
    ("PL0125.RTM", "hikenzan.tm2",  "Karmic Circle",    "دائرة الكارما"),
    ("PL0127.RTM", "metta.tm2",     "Angry Hornet",     "الدبور الغاضب"),
    ("PL0129.RTM", "atk_up.tm2",    "Kiai",             "صيحة الكياي"),
    ("PL0131.RTM", "def_up.tm2",    "Zanshin",          "زانشين"),
    ("PL0133.RTM", "kaitenuke.tm2", "Twin Turbine",     "التوربين المزدوج"),
    ("PL0135.RTM", "ryuusei.tm2",   "Shooting Star",    "النجم الساقط"),
    ("PL0137.RTM", "muteki.tm2",    "Inner Refuge",     "الملاذ الداخلي"),
    ("PL0139.RTM", "kaiten2.tm2",   "Whirling Dervish", "الدرويش الدوّار"),
    ("PL0141.RTM", "jagring.tm2",   "Juggle",           "التلاعب الهوائي"),
    ("PL0143.RTM", "oiuti.tm2",     "Diving Falcon",    "انقضاض الصقر"),
    ("PL0145.RTM", "niten.tm2",     "Counterattack",    "الهجوم المضاد"),
    ("PL0147.RTM", "utusemi.tm2",   "Decoy",            "الطُعم"),
]


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def premul_quantize(pic: tm2.TIM2Picture, rgba_img: Image.Image) -> Image.Image:
    """Quantize RGBA onto pic's fixed CLUT using premultiplied-alpha distance (no dark halo bleed)."""
    assert rgba_img.size == (pic.width, pic.height), f"{rgba_img.size} != {(pic.width, pic.height)}"
    clut = pic.decode_clut_rgba()
    w, h = pic.width, pic.height
    rgba = rgba_img.convert("RGBA")
    px = rgba.load()

    p_clut = []
    zero_alpha_indices = [i for i, c in enumerate(clut) if c[3] == 0]
    for cr, cg, cb, ca in clut:
        f = ca / 255.0
        p_clut.append((cr * f, cg * f, cb * f, ca))

    cache = {}

    def nearest(c):
        if c in cache:
            return cache[c]
        r, g, b, a = c
        if a <= 3 and zero_alpha_indices:
            idx = zero_alpha_indices[0]
            cache[c] = idx
            return idx
        f = a / 255.0
        ar, ag, ab = r * f, g * f, b * f
        best_i = 0
        best_d = 1e18
        for i, (pcr, pcg, pcb, pca) in enumerate(p_clut):
            da = (a - pca) * 3.0
            d = (ar - pcr) ** 2 + (ag - pcg) ** 2 + (ab - pcb) ** 2 + da * da
            if d < best_d:
                best_d = d
                best_i = i
                if d == 0:
                    break
        cache[c] = best_i
        return best_i

    if pic.img_type == 4:
        out = bytearray((w * h) // 2)
        for y in range(h):
            row_off = (y * w) // 2
            for x in range(0, w, 2):
                c0 = nearest(px[x, y]) & 0x0F
                c1 = (nearest(px[x + 1, y]) & 0x0F) if x + 1 < w else 0
                out[row_off + (x // 2)] = c0 | (c1 << 4)
        pic.img_data = bytes(out)
    elif pic.img_type == 5:
        out = bytearray(w * h)
        for y in range(h):
            row_off = y * w
            for x in range(w):
                out[row_off + x] = nearest(px[x, y]) & 0xFF
        pic.img_data = bytes(out)
    else:
        pic.encode_from_rgba(rgba)
    return pic.decode_rgba()


def render_loading_mask_4x() -> Image.Image:
    """Render 128x44 crisp antialiased grayscale mask for 'جارٍ التحميل...' with separated kasratan."""
    S = 4
    cw, ch = 128 * S, 44 * S
    mask = Image.new("L", (cw, ch), 0)
    dm = ImageDraw.Draw(mask)
    txt = "جار التحميل..."
    sw = int(round(0.55 * S))
    cur_sz = 21 * S
    font = ImageFont.truetype(FONT_IBM_MED, cur_sz)
    bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw, direction="rtl", language="ar")
    while (bb[2] - bb[0]) > 114 * S and cur_sz > 10 * S:
        cur_sz -= 2
        font = ImageFont.truetype(FONT_IBM_MED, cur_sz)
        bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw, direction="rtl", language="ar")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (cw - tw) // 2 - bb[0]
    ty = (12 * S) - th // 2 - bb[1] + 2 * S
    if ty + bb[1] < 2 * S:
        ty = 2 * S - bb[1]
    dm.text((tx, ty), txt, font=font, fill=255, stroke_width=sw, stroke_fill=255, direction="rtl", language="ar")

    # Crisp separated kasratan ('ٍ') directly below 'ر' of "جار"
    bb_left = dm.textbbox((0, 0), " التحميل...", font=font, stroke_width=sw, direction="rtl", language="ar")
    w_left = bb_left[2] - bb_left[0]
    x_ra_center = tx + bb[0] + w_left + int(3.8 * S)
    bb_jar = dm.textbbox((0, 0), "جار", font=font, stroke_width=sw, direction="rtl", language="ar")
    ky = ty + bb_jar[3] + int(1.0 * S)
    t_bar = max(3, int(round(1.35 * S)))
    dx = int(round(2.4 * S))
    dy_slant = int(round(1.9 * S))
    dy_gap = int(round(2.6 * S))
    dm.line([(x_ra_center + dx, ky), (x_ra_center - dx, ky + dy_slant)], fill=255, width=t_bar)
    dm.line([(x_ra_center + dx, ky + dy_gap), (x_ra_center - dx, ky + dy_gap + dy_slant)], fill=255, width=t_bar)
    return mask.resize((128, 44), Image.Resampling.LANCZOS)


def edit_sy5000_anim(orig_rgba: Image.Image, clut: list, active_cells: list[tuple[int, int]], mask_1x: Image.Image) -> Image.Image:
    im = orig_rgba.copy()
    d = ImageDraw.Draw(im)
    pm = mask_1x.load()
    px = im.load()
    for cx, cy in active_cells:
        x0, y0 = cx * 128, cy * 128
        # Clear ONLY below max Musashi silhouette row (y>=74) -> keeps silhouette 100% untouched!
        d.rectangle([x0, y0 + 74, x0 + 127, y0 + 127], fill=(0, 0, 0, 0))
        y_start = 78
        for yy in range(44):
            gy = y_start + yy
            if gy >= 128:
                continue
            t = max(0.0, min(1.0, (104 - gy) / 22.0))
            cidx = max(1, min(3, int(round(1 + t * 2.0))))
            col = clut[cidx]
            for xx in range(128):
                if pm[xx, yy] >= 112:
                    px[x0 + xx, y0 + gy] = col
    return im


def edit_sy0001_loading(clut: list, mask_1x: Image.Image) -> Image.Image:
    out = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    pm, po = mask_1x.load(), out.load()
    ramp = clut[:9]
    for yy in range(44):
        gy = 86 + yy
        if gy >= 128:
            continue
        for xx in range(128):
            a = pm[xx, yy]
            if a > 12:
                po[xx, gy] = min(ramp, key=lambda c: abs(c[3] - a))
    return out


def edit_menu00_tm2(orig_rgba: Image.Image) -> Image.Image:
    im = orig_rgba.copy()
    d = ImageDraw.Draw(im)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))

    # 1. COMPLETED! -> تم! inside jagged crimson brush ribbon (x=0..96, y=0..28)
    d.rectangle([0, 0, 96, 28], fill=(0, 0, 0, 0))
    ribbon = [(5, 3), (92, 2), (95, 9), (90, 15), (94, 22), (88, 25), (3, 24), (1, 17), (5, 11)]
    d.polygon(ribbon, fill=(210, 32, 24, 255), outline=(55, 8, 8, 255))
    f1 = ImageFont.truetype(FONT_BOLD, 17)
    bb1 = tmp.textbbox((0, 0), "تم!", font=f1, stroke_width=1, direction="rtl", language="ar")
    tx1 = 8 + (80 - (bb1[2] - bb1[0])) // 2 - bb1[0]
    ty1 = 2 + (22 - (bb1[3] - bb1[1])) // 2 - bb1[1]
    d.text((tx1, ty1), "تم!", font=f1, fill=(255, 252, 248, 255), stroke_width=1, stroke_fill=(45, 5, 5, 255), direction="rtl", language="ar")

    # 2. Level Up!! -> مستوى جديد! (x=19..99, y=64..97)
    d.rectangle([19, 64, 99, 97], fill=(0, 0, 0, 0))
    sz = 16
    while sz > 9:
        f2 = ImageFont.truetype(FONT_BOLD, sz)
        bb2 = tmp.textbbox((0, 0), "مستوى جديد!", font=f2, stroke_width=1, direction="rtl", language="ar")
        if (bb2[2] - bb2[0]) <= 76 and (bb2[3] - bb2[1]) <= 31:
            break
        sz -= 1
    f2 = ImageFont.truetype(FONT_BOLD, sz)
    bb2 = tmp.textbbox((0, 0), "مستوى جديد!", font=f2, stroke_width=1, direction="rtl", language="ar")
    tx2 = 19 + (80 - (bb2[2] - bb2[0])) // 2 - bb2[0]
    ty2 = 64 + (33 - (bb2[3] - bb2[1])) // 2 - bb2[1]
    d.text((tx2, ty2), "مستوى جديد!", font=f2, fill=(255, 242, 125, 255), stroke_width=1, stroke_fill=(230, 95, 15, 255), direction="rtl", language="ar")
    return im


def render_stage_256x128(arabic_text: str, mid_y: int, blue_mode: bool = False) -> Image.Image:
    w, h = 256, 128
    if blue_mode:
        glow_col = (3, 67, 232)
        stroke_col = (17, 77, 233)
        core_col = (108, 153, 253)
    else:
        glow_col = (234, 225, 6)
        stroke_col = (241, 238, 108)
        core_col = (255, 254, 252)

    S = 2
    cw, ch = w * S, h * S
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    sz = 42 * S
    sw = 2 * S
    while sz > 18 * S:
        fnt = ImageFont.truetype(FONT_BOLD, sz)
        bb = tmp.textbbox((0, 0), arabic_text, font=fnt, stroke_width=sw, direction="rtl", language="ar")
        if (bb[2] - bb[0]) <= 228 * S and (bb[3] - bb[1]) <= 46 * S:
            break
        sz -= 2
    fnt = ImageFont.truetype(FONT_BOLD, sz)
    bb = tmp.textbbox((0, 0), arabic_text, font=fnt, stroke_width=sw, direction="rtl", language="ar")
    tx = (cw - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (mid_y * S - (bb[3] - bb[1]) // 2) - bb[1]

    # Alpha-only glow mask (zero RGB black bleed!)
    gmask = Image.new("L", (cw, ch), 0)
    dg = ImageDraw.Draw(gmask)
    dg.text((tx, ty), arabic_text, font=fnt, fill=255, stroke_width=int(round(3.6 * S)), stroke_fill=255, direction="rtl", language="ar")
    gmask = gmask.filter(ImageFilter.GaussianBlur(radius=2.8 * S))
    glow_rgba = Image.new("RGBA", (cw, ch), (*glow_col, 0))
    glow_rgba.putalpha(gmask)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    df.text((tx, ty), arabic_text, font=fnt, fill=(*core_col, 255), stroke_width=int(round(1.2 * S)), stroke_fill=(*stroke_col, 255), direction="rtl", language="ar")
    df.text((tx, ty), arabic_text, font=fnt, fill=(*core_col, 255), stroke_width=0, direction="rtl", language="ar")
    return Image.alpha_composite(glow_rgba, fg).resize((w, h), Image.Resampling.LANCZOS)


def render_skill_glow_512x128(text: str, glow_rgb=(250, 78, 1), stroke_rgb=(250, 78, 1), fg_rgb=(255, 255, 255), max_sz=80, blur_r=6.0, glow_qstep=1) -> Image.Image:
    w, h = 512, 128
    S = 2
    cw, ch = w * S, h * S
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    sz = max_sz * S
    while sz > 16 * S:
        fnt = ImageFont.truetype(FONT_BOLD, sz)
        bb = tmp.textbbox((0, 0), text, font=fnt, stroke_width=2 * S, direction="rtl", language="ar")
        if (bb[2] - bb[0]) <= (w - 44) * S and (bb[3] - bb[1]) <= (h - 34) * S:
            break
        sz -= 2
    fnt = ImageFont.truetype(FONT_BOLD, sz)
    bb = tmp.textbbox((0, 0), text, font=fnt, stroke_width=2 * S, direction="rtl", language="ar")
    tx = (cw - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (ch - (bb[3] - bb[1])) // 2 - bb[1]

    gmask = Image.new("L", (cw, ch), 0)
    dg = ImageDraw.Draw(gmask)
    dg.text((tx, ty), text, font=fnt, fill=255, stroke_width=7 * S, stroke_fill=255, direction="rtl", language="ar")
    gmask = gmask.filter(ImageFilter.GaussianBlur(radius=blur_r * S))
    glow_img = Image.new("RGBA", (cw, ch), (*glow_rgb, 0))
    glow_img.putalpha(gmask)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    df.text((tx, ty), text, font=fnt, fill=(*fg_rgb, 255), stroke_width=3 * S, stroke_fill=(*stroke_rgb, 255), direction="rtl", language="ar")
    df.text((tx, ty), text, font=fnt, fill=(*fg_rgb, 255), stroke_width=0, direction="rtl", language="ar")
    res = Image.alpha_composite(glow_img, fg).resize((w, h), Image.Resampling.LANCZOS)
    if glow_qstep > 1:
        # Snap semi-transparent glow alpha to qstep levels for better LZ84 256-byte-window compressibility
        px = res.load()
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if 0 < a < 245:
                    a = (a // glow_qstep) * glow_qstep
                    px[x, y] = (r, g, b, a)
    return res


def render_boss_banner_384x64(title: str) -> Image.Image:
    w, h = 384, 64
    S = 2
    cw, ch = w * S, h * S
    tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
    sz = 34 * S
    while sz > 14 * S:
        fnt = ImageFont.truetype(FONT_BOLD, sz)
        bb = tmp.textbbox((0, 0), title, font=fnt, stroke_width=2 * S, direction="rtl", language="ar")
        if (bb[2] - bb[0]) <= (w - 28) * S and (bb[3] - bb[1]) <= (h - 14) * S:
            break
        sz -= 2
    fnt = ImageFont.truetype(FONT_BOLD, sz)
    bb = tmp.textbbox((0, 0), title, font=fnt, stroke_width=2 * S, direction="rtl", language="ar")
    tx = (cw - (bb[2] - bb[0])) // 2 - bb[0]
    ty = (ch - (bb[3] - bb[1])) // 2 - bb[1]

    smask = Image.new("L", (cw, ch), 0)
    ds = ImageDraw.Draw(smask)
    ds.text((tx, ty), title, font=fnt, fill=255, stroke_width=6 * S, stroke_fill=255, direction="rtl", language="ar")
    smask = smask.filter(ImageFilter.GaussianBlur(radius=3.5 * S))
    shadow = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    shadow.putalpha(smask)

    fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    df.text((tx, ty), title, font=fnt, fill=(255, 255, 255, 255), stroke_width=2 * S, stroke_fill=(0, 0, 0, 255), direction="rtl", language="ar")
    return Image.alpha_composite(shadow, fg).resize((w, h), Image.Resampling.LANCZOS)


def make_contact_sheet(panels: list[tuple[str, Image.Image, Image.Image]], out_path: Path, thumb_size=(256, 64), scale_small=False):
    tw, th = thumb_size
    cw = tw * 2 + 24
    ch = th + 28
    sheet = Image.new("RGB", (cw, len(panels) * ch + 8), (18, 22, 30))
    d = ImageDraw.Draw(sheet)
    for i, (label, orig, new) in enumerate(panels):
        y0 = i * ch + 4
        d.text((8, y0), label, fill=(255, 235, 120))
        if orig.height > orig.width * 2:
            orig = orig.rotate(90, expand=True)
            new = new.rotate(90, expand=True)
        o_r = orig.resize((tw, th), Image.Resampling.NEAREST if scale_small else Image.Resampling.LANCZOS)
        n_r = new.resize((tw, th), Image.Resampling.NEAREST if scale_small else Image.Resampling.LANCZOS)
        b1 = Image.new("RGBA", (tw, th), (12, 14, 18, 255)); b1.alpha_composite(o_r)
        b2 = Image.new("RGBA", (tw, th), (12, 14, 18, 255)); b2.alpha_composite(n_r)
        sheet.paste(b1.convert("RGB"), (8, y0 + 18))
        sheet.paste(b2.convert("RGB"), (tw + 16, y0 + 18))
    sheet.save(out_path)


def main():
    COMPARE_DIR.mkdir(parents=True, exist_ok=True)
    STAGED_DIR.mkdir(parents=True, exist_ok=True)
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_name = {}
    for r in man["all_records"]:
        by_name.setdefault(r["name"], []).append(r)

    mask_1x = render_loading_mask_4x()

    # Build archive -> list of (match_fn, handlers_dict)
    # Using BASE_ISO to extract clean baseline .RTM data per record!
    write_plan = []  # list of dict(rec=..., payload=..., desc=...)
    claimed_sectors = {}

    stage_panels = []
    arcana_panels = []
    skill_panels = []
    misc_panels = []
    loading_panels = []

    with BASE_ISO.open("rb") as fb:
        # Helper to process unique baseline variants of an archive
        def patch_archive(rtm_name: str, subfile_builders: dict, variant_filter=None, panel_sink=None, label_prefix=""):
            recs = by_name[rtm_name]
            # Group by raw_sha1 of BASE_ISO record so each unique variant is encoded once
            by_variant = {}
            for r in recs:
                raw = read_rec(fb, r)
                h = hashlib.sha1(raw).hexdigest()
                if variant_filter is not None and not variant_filter(r, raw, h):
                    # Note for PL0006 JP rec=1: restore clean BASE_ISO payload so buggy RC5 الإعصار العظيم is cleaned up!
                    if rtm_name == "PL0006.RTM" and r["record_index"] == 1:
                        fb.seek(r["abs_lba"] * 0x800)
                        orig_disk_payload = fb.read(r["sector_count"] * 0x800)
                        write_plan.append({"rec": r, "payload": orig_disk_payload, "desc": f"{rtm_name} rec=1 restore JP"})
                    continue
                by_variant.setdefault(h, {"raw": raw, "recs": []})["recs"].append(r)

            for h, group in by_variant.items():
                raw = group["raw"]
                rep_rec = group["recs"][0]
                pkg = arc.PackageArchive.parse(raw)
                modified = 0
                for e in pkg.entries:
                    if e.name in subfile_builders:
                        tf = tm2.TIM2File.parse(e.data)
                        p0 = tf.pictures[0]
                        orig_rgba = p0.decode_rgba()
                        fn = subfile_builders[e.name]
                        new_rgba = fn(p0, orig_rgba)
                        # Only re-quantize via premul_quantize if fn didn't already snap exactly, or always snap cleanly:
                        dec_after = premul_quantize(p0, new_rgba)
                        new_b = tf.serialize()
                        assert len(new_b) == len(e.data), f"Size mismatch {rtm_name}:{e.name}"
                        e.data = new_b
                        modified += 1
                        if panel_sink is not None and not any(x[0].startswith(f"{label_prefix}{rtm_name}:{e.name}") for x in panel_sink):
                            panel_sink.append((f"{label_prefix}{rtm_name}:{e.name}", orig_rgba, dec_after))
                assert modified == len(subfile_builders), f"{rtm_name}: matched {modified} != {len(subfile_builders)}"
                new_raw = pkg.serialize(pad_to_orig=True)
                assert len(new_raw) == len(raw)

                # Group by (is_compressed, sector_count) inside variant
                by_shape = {}
                for rr in group["recs"]:
                    by_shape.setdefault((rr["is_compressed"], rr["sector_count"]), []).append(rr)
                for (is_comp, scnt), s_recs in by_shape.items():
                    if is_comp:
                        payload = lz.compress_rcf_sectors(new_raw, target_sectors=scnt)
                        assert lz.decompress_rcf_sectors(payload)[: len(new_raw)] == new_raw, f"LZ84 mismatch {rtm_name}"
                    else:
                        assert len(new_raw) <= scnt * 0x800, f"Uncompressed overflow {rtm_name}"
                        payload = new_raw.ljust(scnt * 0x800, b"\x00")
                    for rr in s_recs:
                        write_plan.append({"rec": rr, "payload": payload, "desc": f"{rtm_name} {list(subfile_builders)}"})

        # 1. SY5000.RTM (Loading Animation 9 cells)
        patch_archive(
            "SY5000.RTM",
            {
                "anim_001.tm2": lambda p, im: edit_sy5000_anim(im, p.decode_clut_rgba(), [(0, 0), (1, 0), (0, 1), (1, 1)], mask_1x),
                "anim_002.tm2": lambda p, im: edit_sy5000_anim(im, p.decode_clut_rgba(), [(0, 0), (1, 0), (0, 1)], mask_1x),
                "anim_003.tm2": lambda p, im: edit_sy5000_anim(im, p.decode_clut_rgba(), [(0, 0), (1, 0)], mask_1x),
            },
            panel_sink=loading_panels,
        )

        # 2. SY0001.RTM (BOTH rec=2 & rec=3 loading.tm2 + menu00.tm2)
        patch_archive(
            "SY0001.RTM",
            {
                "loading.tm2": lambda p, im: edit_sy0001_loading(p.decode_clut_rgba(), mask_1x),
                "menu00.tm2": lambda p, im: edit_menu00_tm2(im),
            },
            panel_sink=loading_panels,
        )

        # 3. ME2000.RTM (BOTH rec=0 & rec=1 menu00.tm2)
        patch_archive("ME2000.RTM", {"menu00.tm2": lambda p, im: edit_menu00_tm2(im)}, panel_sink=misc_panels)

        # 4. Arena overlays: MP70001.RTM (all 11 copies) + ME6000.RTM (all 6 copies clean rebuild)
        arena_builders = {
            "fight.tm2": lambda p, im: render_skill_glow_512x128("قاتل!", (250, 78, 1), (250, 78, 1), (255, 255, 255), 82).transpose(Image.Transpose.ROTATE_270),
            "win.tm2":   lambda p, im: render_skill_glow_512x128("انتصرت!", (250, 78, 1), (250, 78, 1), (255, 255, 255), 76).transpose(Image.Transpose.ROTATE_270),
            "lose.tm2":  lambda p, im: render_skill_glow_512x128("خسرت!", (180, 20, 0), (90, 0, 0), (233, 0, 0), 82).transpose(Image.Transpose.ROTATE_270),
        }
        patch_archive("MP70001.RTM", arena_builders, panel_sink=misc_panels)
        patch_archive("ME6000.RTM", arena_builders, panel_sink=misc_panels)

        # 5. MP20013.RTM (Scarlet Kraken missed duplicate)
        patch_archive(
            "MP20013.RTM",
            {"kraken.tm2": lambda p, im: render_boss_banner_384x64("الكراكن القرمزي").transpose(Image.Transpose.ROTATE_270)},
            panel_sink=misc_panels,
        )

        # 6. Stages (st1..st6) + soon.tm2 (note MP40001.RTM contains BOTH st4.tm2 AND soon.tm2!)
        soon_builder = {"soon.tm2": lambda p, im: render_skill_glow_512x128("قريباً!!", (253, 92, 0), (253, 92, 0), (255, 255, 255), 78).transpose(Image.Transpose.ROTATE_270)}
        for aname, sname, en_title, ar_title, mid_y, bmode in STAGE_TITLES:
            builders = {
                sname: (lambda a=ar_title, m=mid_y, b=bmode: (lambda p, im: render_stage_256x128(a, m, b).transpose(Image.Transpose.ROTATE_270)))()
            }
            if aname == "MP40001.RTM":
                builders.update(soon_builder)
            patch_archive(aname, builders, panel_sink=stage_panels, label_prefix=f"[{en_title}] ")

        for aname in ("MP40002.RTM", "MP40004.RTM", "MP40008.RTM", "MP40011.RTM", "SY4900.RTM", "SY4901.RTM"):
            patch_archive(aname, soon_builder, panel_sink=misc_panels)

        # 7. Great Arcana (PL0006 EN-only filter, PL0011..PL0015 all copies)
        def arcana_filter(rtm_name):
            if rtm_name != "PL0006.RTM":
                return None
            def _flt(r, raw, h):
                pkg = arc.PackageArchive.parse(raw)
                for e in pkg.entries:
                    if e.name == "arcana_kai.tm2":
                        p0 = tm2.TIM2File.parse(e.data).pictures[0]
                        sub_h = hashlib.sha1(p0.img_data + p0.clut_data).hexdigest()
                        return not sub_h.startswith(JP_PL0006_SHA1_PREFIX)
                return False
            return _flt

        for rtm_name, sub_name, en_name, ar_name in ARCANA_BANNERS:
            patch_archive(
                rtm_name,
                {sub_name: (lambda a=ar_name: (lambda p, im: render_skill_glow_512x128(a, (250, 78, 1), (250, 78, 1), (255, 255, 255), 78).transpose(Image.Transpose.ROTATE_270)))()},
                variant_filter=arcana_filter(rtm_name),
                panel_sink=arcana_panels,
                label_prefix=f"[{en_name}] ",
            )

        # 8. Combat Techniques (24 skills: BOTH rec=0 and rec=1 EN copies; skip PL0107 JP rec=0)
        def skill_filter(rtm_name, sub_name):
            if rtm_name != "PL0107.RTM":
                return None
            def _flt(r, raw, h):
                pkg = arc.PackageArchive.parse(raw)
                for e in pkg.entries:
                    if e.name == sub_name:
                        p0 = tm2.TIM2File.parse(e.data).pictures[0]
                        sub_h = hashlib.sha1(p0.img_data + p0.clut_data).hexdigest()
                        return not sub_h.startswith(JP_PL0107_SHA1_PREFIX)
                return False
            return _flt

        for rtm_name, sub_name, en_name, ar_name in SKILL_BANNERS:
            msz, blr, qs = (60, 4.4, 24) if rtm_name == "PL0129.RTM" else (78, 6.0, 1)
            patch_archive(
                rtm_name,
                {sub_name: (lambda a=ar_name, m=msz, br=blr, q=qs: (lambda p, im: render_skill_glow_512x128(a, (250, 78, 1), (250, 78, 1), (255, 255, 255), m, br, q).transpose(Image.Transpose.ROTATE_270)))()},
                variant_filter=skill_filter(rtm_name, sub_name),
                panel_sink=skill_panels,
                label_prefix=f"[{en_name}] ",
            )

    # Verify ZERO overlapping sectors across entire write plan
    for witem in write_plan:
        r = witem["rec"]
        payload = witem["payload"]
        assert len(payload) == r["sector_count"] * 0x800, f"Payload size mismatch on {witem['desc']}"
        for s in range(r["abs_lba"], r["abs_lba"] + r["sector_count"]):
            if s in claimed_sectors:
                raise RuntimeError(f"Sector overlap at LBA 0x{s:x}: {claimed_sectors[s]} vs {witem['desc']}")
            claimed_sectors[s] = witem["desc"]

    print(f"[PASS] All {len(write_plan)} record payloads built & LZ84-verified ({len(claimed_sectors)} total sectors, 0 overlaps)!")

    # Generate comparison sheets for full visual QA
    make_contact_sheet(loading_panels, COMPARE_DIR / "compare_loading_and_sys.png", (256, 256), scale_small=False)
    make_contact_sheet(stage_panels, COMPARE_DIR / "compare_stages_st1_to_st6.png", (256, 128), scale_small=False)
    make_contact_sheet(arcana_panels, COMPARE_DIR / "compare_arcana_6.png", (256, 64), scale_small=False)
    make_contact_sheet(skill_panels[:12], COMPARE_DIR / "compare_skills_part1.png", (256, 64), scale_small=False)
    make_contact_sheet(skill_panels[12:], COMPARE_DIR / "compare_skills_part2.png", (256, 64), scale_small=False)
    make_contact_sheet(misc_panels, COMPARE_DIR / "compare_arena_boss_menu_soon.png", (256, 96), scale_small=False)
    print(f"[PASS] Wrote 6 comparison sheets to {COMPARE_DIR}")

    # Copy MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso -> OUTPUT_ISO safely
    assert INPUT_ISO.exists()
    print(f"Copying {INPUT_ISO.name} -> {OUTPUT_ISO.name}...")
    shutil.copyfile(INPUT_ISO, OUTPUT_ISO)
    os.chmod(OUTPUT_ISO, 0o644)

    with OUTPUT_ISO.open("r+b") as f_out:
        for witem in write_plan:
            f_out.seek(witem["rec"]["abs_lba"] * 0x800)
            f_out.write(witem["payload"])

    # Verify ELF Jump Cancel V1 + Modern Camera + V2 Arabic hooks remained 100% byte-identical vs INPUT_ISO
    with INPUT_ISO.open("rb") as fi, OUTPUT_ISO.open("rb") as fo:
        fi.seek(0)
        # Check first 4MB (ISO filesystem + SLUS_209.83 ELF!) is byte-for-byte identical
        head_in = fi.read(4 * 1024 * 1024)
        head_out = fo.read(4 * 1024 * 1024)
        assert head_in == head_out, "First 4MB (ISO headers + ELF) changed unexpectedly!"
    print("[PASS] Verified first 4MB (ISO9660 + SLUS_209.83 ELF: Jump Cancel V1 + Modern Camera + V2 hooks) 100% intact!")

    # Compute final SHA-1 and SHA-256
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with OUTPUT_ISO.open("rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h1.update(b)
            h256.update(b)
    print(f"[DONE] {OUTPUT_ISO}")
    print(f"       Size   : {OUTPUT_ISO.stat().st_size:,} bytes")
    print(f"       SHA-1  : {h1.hexdigest()}")
    print(f"       SHA-256: {h256.hexdigest()}")


if __name__ == "__main__":
    main()
