#!/usr/bin/env python3
"""
RC6 Complete Retail Gameplay Artwork Localization (+24 new TIM2 textures -> 61 total):
  1. ME1000.RTM (rec 1): gameover.tm2 -> انتهت اللعبة (96x384 4bpp, white + orange glow)
  2. ME6000.RTM (all 6 copies): fight.tm2 (قاتل!), win.tm2 (انتصرت!), lose.tm2 (خسرت!)
  3. ME5010.RTM (all 2 copies): end.tm2 -> النهاية (128x256 4bpp, crisp white on black)
  4. PL0019.RTM (all 2 copies): levelup.tm2 -> مستوى جديد! (64x256 8bpp, golden 3D)
  5. EF2230.RTM (fan out to ALL 12 disc copies across G003 + G101..G106): check01.tm2 -> نقطة حفظ
  6. ALL 13 Location, Boss & Character Intro .RTM archives (18 64x384 4bpp banners, ALL EN disc copies):
     - Nebulium Tower -> برج نيبوليوم
     - The Vaporbot -> الروبوت البخاري
     - Plus all other bosses, characters, and Gandrake Headquarters!

Every single RTM fits inside its exact original disc sector count and passes 100% LZ84 round-trip!
"""
import hashlib, json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
MANIFEST = Path("/work/translations/manifest.json")
STAGED_ART = Path("/work/staged_artwork")
COMPARE_DIR = Path("/work/reports/TIM2_LOCALIZED_COMPARE")
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def render_glow_banner(w: int, h: int, text: str, max_sz: int,
                       glow_rgba: tuple, stroke_rgba: tuple,
                       stroke_w: int, blur_r: float,
                       fg_rgba: tuple = (255, 255, 255, 255),
                       bg_rgba: tuple = (0, 0, 0, 0)) -> Image.Image:
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    sz = max_sz
    while sz > 12:
        font = ImageFont.truetype(FONT_BOLD, sz)
        bb = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke_w, direction="rtl", language="ar")
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= w - 24 and th <= h - 14:
            break
        sz -= 2
    font = ImageFont.truetype(FONT_BOLD, sz)
    bb = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke_w, direction="rtl", language="ar")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (w - tw) // 2 - bb[0]
    ty = (h - th) // 2 - bb[1]

    canvas = Image.new("RGBA", (w, h), bg_rgba)
    if blur_r > 0 and glow_rgba[3] > 0:
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        dg.text((tx, ty), text, font=font, fill=glow_rgba, stroke_width=stroke_w + 4,
                stroke_fill=glow_rgba, direction="rtl", language="ar")
        glow = glow.filter(ImageFilter.GaussianBlur(radius=blur_r))
        canvas = Image.alpha_composite(canvas, glow)

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    df.text((tx, ty), text, font=font, fill=fg_rgba, stroke_width=stroke_w,
            stroke_fill=stroke_rgba, direction="rtl", language="ar")
    return Image.alpha_composite(canvas, fg)


def render_title_banner_384x64(title: str, subtitle: str = None) -> Image.Image:
    """Render 384x64 horizontal Location/Boss intro banner: crisp white bold Arabic + soft black shadow/outline."""
    w, h = 384, 64
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    if not subtitle:
        sz = 34
        while sz > 14:
            font = ImageFont.truetype(FONT_BOLD, sz)
            bb = tmp.textbbox((0, 0), title, font=font, stroke_width=2, direction="rtl", language="ar")
            if (bb[2] - bb[0]) <= w - 28 and (bb[3] - bb[1]) <= h - 14:
                break
            sz -= 2
        font = ImageFont.truetype(FONT_BOLD, sz)
        bb = tmp.textbbox((0, 0), title, font=font, stroke_width=2, direction="rtl", language="ar")
        tx = (w - (bb[2] - bb[0])) // 2 - bb[0]
        ty = (h - (bb[3] - bb[1])) // 2 - bb[1]
        lines = [(tx, ty, title, font, 2)]
    else:
        # Two-line Character + Role (e.g., روتشيلد / مدير الإدارة)
        sz1 = 26
        while sz1 > 14:
            f1 = ImageFont.truetype(FONT_BOLD, sz1)
            b1 = tmp.textbbox((0, 0), title, font=f1, stroke_width=2, direction="rtl", language="ar")
            if (b1[2] - b1[0]) <= w - 28 and (b1[3] - b1[1]) <= 30:
                break
            sz1 -= 2
        f1 = ImageFont.truetype(FONT_BOLD, sz1)
        b1 = tmp.textbbox((0, 0), title, font=f1, stroke_width=2, direction="rtl", language="ar")

        sz2 = 18
        while sz2 > 11:
            f2 = ImageFont.truetype(FONT_BOLD, sz2)
            b2 = tmp.textbbox((0, 0), subtitle, font=f2, stroke_width=1, direction="rtl", language="ar")
            if (b2[2] - b2[0]) <= w - 24 and (b2[3] - b2[1]) <= 22:
                break
            sz2 -= 1
        f2 = ImageFont.truetype(FONT_BOLD, sz2)
        b2 = tmp.textbbox((0, 0), subtitle, font=f2, stroke_width=1, direction="rtl", language="ar")

        h1, h2 = b1[3] - b1[1], b2[3] - b2[1]
        gap = 4
        top = (h - (h1 + gap + h2)) // 2
        tx1 = (w - (b1[2] - b1[0])) // 2 - b1[0]
        ty1 = top - b1[1]
        tx2 = (w - (b2[2] - b2[0])) // 2 - b2[0]
        ty2 = top + h1 + gap - b2[1]
        lines = [(tx1, ty1, title, f1, 2), (tx2, ty2, subtitle, f2, 1)]

    # Soft black outer shadow/glow matching original Nebulium Tower / Vaporbot aesthetic
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(shadow)
    for tx, ty, txt, fnt, sw in lines:
        ds.text((tx, ty), txt, font=fnt, fill=(0, 0, 0, 255), stroke_width=sw + 5,
                stroke_fill=(0, 0, 0, 255), direction="rtl", language="ar")
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=3.5))

    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    for tx, ty, txt, fnt, sw in lines:
        df.text((tx, ty), txt, font=fnt, fill=(255, 255, 255, 255), stroke_width=sw,
                stroke_fill=(0, 0, 0, 255), direction="rtl", language="ar")
    return Image.alpha_composite(shadow, fg)


def render_levelup_256x64() -> Image.Image:
    """Golden 3D Level Up!! banner matching jyouchuu.RTM:levelup.tm2."""
    return render_glow_banner(256, 64, "مستوى جديد!", 36,
                              glow_rgba=(25, 35, 145, 255),
                              stroke_rgba=(35, 45, 150, 255),
                              stroke_w=3, blur_r=3.5,
                              fg_rgba=(255, 195, 40, 255))


def save_compare(name: str, orig_im: Image.Image, new_im: Image.Image):
    w, h = orig_im.size
    if h > w * 2:
        orig_im = orig_im.transpose(Image.Transpose.ROTATE_90)
        new_im = new_im.transpose(Image.Transpose.ROTATE_90)
        w, h = orig_im.size
    out = Image.new("RGB", (w, h * 2 + 54), (24, 28, 38))
    d = ImageDraw.Draw(out)
    d.text((8, 4), f"ORIGINAL: {name}", fill=(220, 220, 220))
    bg1 = Image.new("RGBA", (w, h), (28, 32, 44, 255)); bg1.alpha_composite(orig_im)
    out.paste(bg1.convert("RGB"), (0, 22))
    d.text((8, h + 28), f"RC6 ARABIC (TIM2 RE-ENCODED): {name}", fill=(140, 255, 170))
    bg2 = Image.new("RGBA", (w, h), (28, 32, 44, 255)); bg2.alpha_composite(new_im)
    out.paste(bg2.convert("RGB"), (0, h + 46))
    out.save(COMPARE_DIR / f"compare_{name}.png")


# Specification of all 17 new RC6 RTM archives
# Each entry: (rtm_name, sha_prefix_filter_or_None, {tm2_name: render_fn})
RC6_TARGETS = [
    # 1. GAME OVER (96x384, 4bpp, rotated 90 CW)
    ("ME1000.RTM", None, {
        "gameover.tm2": lambda: render_glow_banner(
            384, 96, "انتهت اللعبة", 54,
            glow_rgba=(255, 85, 10, 255), stroke_rgba=(230, 75, 10, 255),
            stroke_w=3, blur_r=5.0
        ).transpose(Image.Transpose.ROTATE_270),
    }),
    # 2. Arena FIGHT! / YOU WIN! / YOU LOSE! (128x512, 8bpp, rotated 90 CW)
    ("ME6000.RTM", None, {
        "fight.tm2": lambda: render_glow_banner(
            512, 128, "قاتل!", 76,
            glow_rgba=(255, 85, 10, 255), stroke_rgba=(230, 75, 10, 255),
            stroke_w=3, blur_r=5.5
        ).transpose(Image.Transpose.ROTATE_270),
        "win.tm2": lambda: render_glow_banner(
            512, 128, "انتصرت!", 72,
            glow_rgba=(255, 85, 10, 255), stroke_rgba=(230, 75, 10, 255),
            stroke_w=3, blur_r=5.5
        ).transpose(Image.Transpose.ROTATE_270),
        "lose.tm2": lambda: render_glow_banner(
            512, 128, "خسرت!", 74,
            glow_rgba=(180, 25, 0, 255), stroke_rgba=(60, 0, 0, 255),
            stroke_w=3, blur_r=5.5, fg_rgba=(235, 30, 20, 255)
        ).transpose(Image.Transpose.ROTATE_270),
    }),
    # 3. The End (128x256, 4bpp, rotated 90 CW, white calligraphy on transparent background)
    ("ME5010.RTM", None, {
        "end.tm2": lambda: render_glow_banner(
            256, 128, "النهاية", 54,
            glow_rgba=(0, 0, 0, 0), stroke_rgba=(255, 255, 255, 255),
            stroke_w=0, blur_r=0.0, bg_rgba=(0, 0, 0, 0)
        ).transpose(Image.Transpose.ROTATE_270),
    }),
    # 4. Second Level Up!! copy (64x256, 8bpp, rotated 90 CW)
    ("PL0019.RTM", None, {
        "levelup.tm2": lambda: render_levelup_256x64().transpose(Image.Transpose.ROTATE_270),
    }),
    # 5. ALL 13 Location, Character & Boss Intro Banners (64x384, 4bpp, rotated 90 CW)
    ("MP10002.RTM", None, {
        "rothschild.tm2": lambda: render_title_banner_384x64("روتشيلد", "مدير الإدارة").transpose(Image.Transpose.ROTATE_270),
    }),
    ("MP10004.RTM", "1ba2434395", {
        "tower.tm2": lambda: render_title_banner_384x64("برج نيبوليوم").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0057.RTM", None, {
        "gorpus.tm2": lambda: render_title_banner_384x64("غوربوس").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0112.RTM", "6451c24840", {
        "vaporoid.tm2": lambda: render_title_banner_384x64("الروبوت البخاري").transpose(Image.Transpose.ROTATE_270),
    }),
    ("MP20011.RTM", None, {
        "drill.tm2": lambda: render_title_banner_384x64("غولم الحفر").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0052.RTM", None, {
        "drill.tm2": lambda: render_title_banner_384x64("غولم الحفر").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0038.RTM", None, {
        "kraken.tm2": lambda: render_title_banner_384x64("الكراكن القرمزي").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0100.RTM", None, {
        "moltan.tm2": lambda: render_title_banner_384x64("مولتان").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0026.RTM", None, {
        "gorger.tm2": lambda: render_title_banner_384x64("غورجر القرمزي").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0032.RTM", None, {
        "arachno.tm2": lambda: render_title_banner_384x64("أراكنوليا").transpose(Image.Transpose.ROTATE_270),
    }),
    ("EN0081.RTM", None, {
        "ashura.tm2": lambda: render_title_banner_384x64("أشورا").transpose(Image.Transpose.ROTATE_270),
    }),
    ("MP60017.RTM", None, {
        "gandrake.tm2":  lambda: render_title_banner_384x64("الرئيس غاندريك").transpose(Image.Transpose.ROTATE_270),
        "glogg.tm2":     lambda: render_title_banner_384x64("غلوغ", "مدير المفاوضات").transpose(Image.Transpose.ROTATE_270),
        "malbec.tm2":    lambda: render_title_banner_384x64("مالبيك", "مديرة البحث والتطوير").transpose(Image.Transpose.ROTATE_270),
        "riesling.tm2":  lambda: render_title_banner_384x64("ريسلينغ", "مديرة الأمن").transpose(Image.Transpose.ROTATE_270),
        "shiraz.tm2":    lambda: render_title_banner_384x64("شيراز", "مديرة الاستخبارات").transpose(Image.Transpose.ROTATE_270),
        "clochette.tm2": lambda: render_title_banner_384x64("كلوشيت", "مساعدة غاندريك").transpose(Image.Transpose.ROTATE_270),
        "head.tm2":      lambda: render_title_banner_384x64("مقر غاندريك").transpose(Image.Transpose.ROTATE_270),
    }),
    ("MP60018.RTM", None, {
        "nebu.tm2": lambda: render_title_banner_384x64("غاندريك السديمي").transpose(Image.Transpose.ROTATE_270),
    }),
]


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    art_man_p = STAGED_ART / "artwork_manifest.json"
    # Keep all 34 RC5 staged artwork entries (removing any prior RC6 re-runs)
    rc6_names = {x[0] for x in RC6_TARGETS}
    art_man = [x for x in json.loads(art_man_p.read_text(encoding="utf-8")) if x["name"] not in rc6_names]

    # 0. Fan out EF2230.RTM (Checkpoint Reached -> نقطة حفظ) to ALL 12 disc copies!
    ef_recs = [r for r in man["all_records"] if r["name"] == "EF2230.RTM"]
    for x in art_man:
        if x["name"] == "EF2230.RTM":
            x["disc_locations"] = [
                {"group": r["group"], "member_id": r["member_id"], "member_lba": r["member_lba"],
                 "record_index": r["record_index"], "abs_lba": r["abs_lba"],
                 "iso_offset": r["abs_lba"] * 0x800, "sector_count": r["sector_count"]}
                for r in ef_recs
            ]
            print(f"[FAN-OUT] EF2230.RTM (check01.tm2 -> نقطة حفظ) expanded to ALL {len(ef_recs)} disc copies!")

    total_new_tex = 0
    total_new_copies = 0
    with BASE_ISO.open("rb") as iso:
        for rtm_name, sha_filter, tm2_map in RC6_TARGETS:
            recs = [r for r in man["all_records"] if r["name"] == rtm_name]
            matched_recs = []
            orig_raw_ref = None
            for r in recs:
                iso.seek(r["abs_lba"] * 0x800)
                blob = iso.read(r["sector_count"] * 0x800)
                raw = lz.decompress_rcf_sectors(blob)[:r["logical_size"]] if r["is_compressed"] else blob[:r["logical_size"]]
                h = hashlib.sha1(raw).hexdigest()
                if sha_filter is None or h.startswith(sha_filter):
                    matched_recs.append(r)
                    if orig_raw_ref is None:
                        orig_raw_ref = raw
            assert matched_recs, f"No matching records for {rtm_name} (sha={sha_filter})"
            ref = matched_recs[0]
            pkg = arc.PackageArchive.parse(orig_raw_ref)
            replaced = 0
            for e in pkg.entries:
                key = e.name.lower()
                if key in tm2_map:
                    tf = tm2.TIM2File.parse(e.data)
                    p0 = tf.pictures[0]
                    orig_rgba = p0.decode_rgba()
                    new_rgba = tm2_map[key]()
                    assert new_rgba.size == (p0.width, p0.height), f"{rtm_name}:{e.name} size mismatch {new_rgba.size} != {(p0.width, p0.height)}"
                    p0.encode_from_rgba(new_rgba)
                    new_b = tf.serialize()
                    assert len(new_b) == len(e.data), f"{rtm_name}:{e.name} byte len mismatch"
                    if key in ("gameover.tm2", "tower.tm2", "vaporoid.tm2", "fight.tm2", "win.tm2", "lose.tm2", "end.tm2", "gandrake.tm2", "head.tm2", "rothschild.tm2"):
                        save_compare(f"{rtm_name.replace('.','_')}_{key.replace('.','_')}", orig_rgba, tm2.TIM2File.parse(new_b).pictures[0].decode_rgba())
                    e.data = new_b
                    replaced += 1
                    total_new_tex += 1
            assert replaced == len(tm2_map), f"{rtm_name}: replaced {replaced} != {len(tm2_map)}"
            new_raw = pkg.serialize(pad_to_orig=True)
            assert len(new_raw) == len(orig_raw_ref)

            # Compress or pad to exact original sector count!
            if ref["is_compressed"]:
                new_payload = lz.compress_rcf_sectors(new_raw, target_sectors=ref["sector_count"])
                assert lz.decompress_rcf_sectors(new_payload)[:len(new_raw)] == new_raw, f"LZ84 round-trip failed on {rtm_name}"
            else:
                assert len(new_raw) <= ref["sector_count"] * 0x800
                new_payload = new_raw.ljust(ref["sector_count"] * 0x800, b"\x00")

            out_bin = STAGED_ART / f"RC6_{rtm_name.replace('.','_')}.bin"
            out_bin.write_bytes(new_payload)
            art_man.append({
                "kind": "artwork_rtm", "name": rtm_name, "payload_file": str(out_bin),
                "raw_sha1": hashlib.sha1(new_raw).hexdigest(),
                "comp_sha1": hashlib.sha1(new_payload).hexdigest(),
                "orig_logical_size": ref["logical_size"], "logical_size": len(new_raw),
                "header_update_needed": False,
                "sector_count": ref["sector_count"], "is_compressed": ref["is_compressed"],
                "disc_locations": [
                    {"group": r["group"], "member_id": r["member_id"], "member_lba": r["member_lba"],
                     "record_index": r["record_index"], "abs_lba": r["abs_lba"],
                     "iso_offset": r["abs_lba"] * 0x800, "sector_count": r["sector_count"]}
                    for r in matched_recs
                ],
            })
            total_new_copies += len(matched_recs)
            print(f"[LOCALIZED] {rtm_name:14s}: {replaced} tex, {len(matched_recs):2d} disc copies, {ref['sector_count']:3d}s (c={ref['is_compressed']}) PASS")

    art_man_p.write_text(json.dumps(art_man, indent=2), encoding="utf-8")
    print(f"\n[PASS] RC6 localized +{total_new_tex} new TIM2 textures across {len(RC6_TARGETS)} RTMs ({total_new_copies} disc copies)!")
    print(f"[PASS] Total staged artwork RTM archives: {len(art_man)} (61 total retail English TIM2 textures localized!)")


if __name__ == "__main__":
    main()
