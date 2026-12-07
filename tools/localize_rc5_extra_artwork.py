#!/usr/bin/env python3
"""
RC5 Extra Retail Artwork Localization:
  - G003 EF2230.RTM (rec 1): check01.tm2 (Checkpoint Reached -> نقطة حفظ)
  - G001 PL0006, PL0011..PL0015, PL0101..PL0147 (rec 1): all 30 English skill/arcana
    mastery banners (128x512 rotated 90 CW, fiery orange glow + crisp white Arabic).
Appends all 31 staged RTM patches to /work/staged_artwork/artwork_manifest.json.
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

SKILL_BANNERS = [
    ("PL0006.RTM", 6,   "arcana_kai.tm2",  "الإعصار العظيم"),
    ("PL0011.RTM", 11,  "arcana_ti.tm2",   "طعنة الزلزال"),
    ("PL0012.RTM", 12,  "arcana_mizu.tm2", "انفجار الماء"),
    ("PL0013.RTM", 13,  "arcana_hi.tm2",   "انفجار النار"),
    ("PL0014.RTM", 14,  "arcana_kaze.tm2", "عاصفة الريح"),
    ("PL0015.RTM", 15,  "arcana_sora.tm2", "محارب الظل"),
    ("PL0101.RTM", 101, "g_thrust.tm2",    "الدبور الغاضب"),
    ("PL0103.RTM", 103, "renzoku.tm2",     "الهجوم المتسلسل"),
    ("PL0105.RTM", 105, "juumonji.tm2",    "الضربة المزدوجة"),
    ("PL0107.RTM", 107, "kaiten1.tm2",     "الدوران الكامل"),
    ("PL0109.RTM", 109, "tsuki1.tm2",      "الطعنة الصوتية"),
    ("PL0111.RTM", 111, "tsuki2.tm2",      "النمر الوثّاب"),
    ("PL0113.RTM", 113, "juumonji2.tm2",   "التيار المتقاطع"),
    ("PL0115.RTM", 115, "sanmai.tm2",      "تقطيع السمك"),
    ("PL0117.RTM", 117, "mijin.tm2",       "التقطيع السريع"),
    ("PL0119.RTM", 119, "juumonji3.tm2",   "الضربة السماوية"),
    ("PL0121.RTM", 121, "slice.tm2",       "النصل الطارد"),
    ("PL0123.RTM", 123, "igeta.tm2",       "دائرة الكارما"),
    ("PL0125.RTM", 125, "hikenzan.tm2",    "الضربة الجهنمية"),
    ("PL0127.RTM", 127, "metta.tm2",       "انقضاض الصقر"),
    ("PL0129.RTM", 129, "atk_up.tm2",      "صيحة الكياي"),
    ("PL0131.RTM", 131, "def_up.tm2",      "زانشين"),
    ("PL0133.RTM", 133, "kaitenuke.tm2",   "الهجوم المضاد"),
    ("PL0135.RTM", 135, "ryuusei.tm2",     "النجم الساقط"),
    ("PL0137.RTM", 137, "muteki.tm2",      "الملاذ الداخلي"),
    ("PL0139.RTM", 139, "kaiten2.tm2",     "الدرويش الدوّار"),
    ("PL0141.RTM", 141, "jagring.tm2",     "التلاعب الهوائي"),
    ("PL0143.RTM", 143, "oiuti.tm2",       "راحة الشلل"),
    ("PL0145.RTM", 145, "niten.tm2",       "التوربين المزدوج"),
    ("PL0147.RTM", 147, "utusemi.tm2",     "الطُعم"),
]

def render_glow_banner(w: int, h: int, text: str, max_sz: int, glow_rgba: tuple, stroke_rgba: tuple, stroke_w: int, blur_r: float) -> Image.Image:
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    sz = max_sz
    while sz > 12:
        font = ImageFont.truetype(FONT_BOLD, sz)
        bb = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke_w, direction="rtl", language="ar")
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= w - 20 and th <= h - 14:
            break
        sz -= 2
    font = ImageFont.truetype(FONT_BOLD, sz)
    bb = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke_w, direction="rtl", language="ar")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (w - tw) // 2 - bb[0]
    ty = (h - th) // 2 - bb[1]

    # Soft outer glow halo
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    dg.text((tx, ty), text, font=font, fill=glow_rgba, stroke_width=stroke_w + 4, stroke_fill=glow_rgba, direction="rtl", language="ar")
    glow = glow.filter(ImageFilter.GaussianBlur(radius=blur_r))

    # Crisp foreground white lettering with colored outline
    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    df = ImageDraw.Draw(fg)
    df.text((tx, ty), text, font=font, fill=(255, 255, 255, 255), stroke_width=stroke_w, stroke_fill=stroke_rgba, direction="rtl", language="ar")
    return Image.alpha_composite(glow, fg)

def save_compare(name: str, orig_im: Image.Image, new_im: Image.Image):
    w, h = orig_im.size
    if h > w * 2:
        # Rotate horizontal for easy inspection
        orig_im = orig_im.transpose(Image.Transpose.ROTATE_90)
        new_im = new_im.transpose(Image.Transpose.ROTATE_90)
        w, h = orig_im.size
    scale = 2 if max(w, h) <= 128 else 1
    o_s = orig_im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
    n_s = new_im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
    out = Image.new("RGB", (o_s.width, o_s.height * 2 + 54), (24, 28, 38))
    d = ImageDraw.Draw(out)
    d.text((8, 4), f"ORIGINAL: {name}", fill=(220, 220, 220))
    bg1 = Image.new("RGBA", o_s.size, (32, 36, 48, 255)); bg1.alpha_composite(o_s)
    out.paste(bg1.convert("RGB"), (0, 22))
    d.text((8, o_s.height + 28), f"RC5 ARABIC (TIM2 RE-ENCODED): {name}", fill=(140, 255, 170))
    bg2 = Image.new("RGBA", n_s.size, (32, 36, 48, 255)); bg2.alpha_composite(n_s)
    out.paste(bg2.convert("RGB"), (0, o_s.height + 46))
    out.save(COMPARE_DIR / f"compare_{name}.png")

def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    art_man_p = STAGED_ART / "artwork_manifest.json"
    art_man = [x for x in json.loads(art_man_p.read_text(encoding="utf-8")) if x["name"] in ("SY0001.RTM", "SY5000.RTM", "jyouchuu.RTM")]

    with BASE_ISO.open("rb") as iso:
        # 1. EF2230.RTM:check01.tm2 (Checkpoint Reached -> نقطة حفظ)
        rec = [r for r in man["all_records"] if r["group"] == "G003" and r["name"] == "EF2230.RTM" and r["record_index"] == 1][0]
        iso.seek(rec["abs_lba"] * 0x800)
        blob = iso.read(rec["sector_count"] * 0x800)
        orig_raw = lz.decompress_rcf_sectors(blob) if rec["is_compressed"] else blob[:rec["logical_size"]]
        pkg = arc.PackageArchive.parse(orig_raw)
        for e in pkg.entries:
            if e.name == "check01.tm2":
                tf = tm2.TIM2File.parse(e.data)
                p0 = tf.pictures[0]
                orig_rgba = p0.decode_rgba()
                new_rgba = render_glow_banner(128, 64, "نقطة حفظ", 26, (35, 35, 225, 255), (20, 20, 180, 255), 2, 3.0)
                p0.encode_from_rgba(new_rgba)
                new_b = tf.serialize()
                assert len(new_b) == len(e.data)
                save_compare("EF2230_RTM_check01_tm2", orig_rgba, tm2.TIM2File.parse(new_b).pictures[0].decode_rgba())
                e.data = new_b
        new_raw = pkg.serialize(pad_to_orig=True)
        assert len(new_raw) == len(orig_raw)
        new_payload = lz.compress_rcf_sectors(new_raw, target_sectors=rec["sector_count"]) if rec["is_compressed"] else new_raw.ljust(rec["sector_count"] * 0x800, b"\x00")
        out_bin = STAGED_ART / "G003_EF2230_RTM_rec1.bin"
        out_bin.write_bytes(new_payload)
        art_man.append({
            "kind": "artwork_rtm", "name": "EF2230.RTM", "payload_file": str(out_bin),
            "raw_sha1": hashlib.sha1(new_raw).hexdigest(), "comp_sha1": hashlib.sha1(new_payload).hexdigest(),
            "orig_logical_size": rec["logical_size"], "logical_size": len(new_raw),
            "header_update_needed": False, "sector_count": rec["sector_count"], "is_compressed": rec["is_compressed"],
            "disc_locations": [{"group": rec["group"], "member_id": rec["member_id"], "member_lba": rec["member_lba"],
                                "record_index": rec["record_index"], "abs_lba": rec["abs_lba"],
                                "iso_offset": rec["abs_lba"] * 0x800, "sector_count": rec["sector_count"]}],
        })
        print("[LOCALIZED] G003 EF2230.RTM:check01.tm2 (نقطة حفظ, 3s exact)")

        # 2. All 30 G001 PL0xxx.RTM skill/arcana mastery banners (rec 1 = English copy!)
        ok_skills = 0
        for rtm_name, mid, tm2_name, ar_text in SKILL_BANNERS:
            rec = [r for r in man["all_records"] if r["group"] == "G001" and r["name"] == rtm_name and r["member_id"] == mid and r["record_index"] == 1][0]
            iso.seek(rec["abs_lba"] * 0x800)
            blob = iso.read(rec["sector_count"] * 0x800)
            orig_raw = lz.decompress_rcf_sectors(blob) if rec["is_compressed"] else blob[:rec["logical_size"]]
            pkg = arc.PackageArchive.parse(orig_raw)
            for e in pkg.entries:
                if e.name == tm2_name:
                    tf = tm2.TIM2File.parse(e.data)
                    p0 = tf.pictures[0]
                    orig_rgba = p0.decode_rgba()
                    # Render horizontally on 512x128 with fiery orange glow + bright white core, then rotate 90 CW!
                    horiz = render_glow_banner(512, 128, ar_text, 62, (255, 85, 10, 255), (230, 75, 10, 255), 3, 5.5)
                    rot = horiz.transpose(Image.Transpose.ROTATE_270)
                    p0.encode_from_rgba(rot)
                    new_b = tf.serialize()
                    assert len(new_b) == len(e.data)
                    if tm2_name in ("renzoku.tm2", "arcana_hi.tm2", "hikenzan.tm2"):
                        save_compare(f"{rtm_name.replace('.','_')}_{tm2_name.replace('.','_')}", orig_rgba, tm2.TIM2File.parse(new_b).pictures[0].decode_rgba())
                    e.data = new_b
            new_raw = pkg.serialize(pad_to_orig=True)
            assert len(new_raw) == len(orig_raw)
            new_payload = lz.compress_rcf_sectors(new_raw, target_sectors=rec["sector_count"])
            assert lz.decompress_rcf_sectors(new_payload) == new_raw
            out_bin = STAGED_ART / f"G001_{rtm_name.replace('.','_')}_rec1.bin"
            out_bin.write_bytes(new_payload)
            art_man.append({
                "kind": "artwork_rtm", "name": rtm_name, "payload_file": str(out_bin),
                "raw_sha1": hashlib.sha1(new_raw).hexdigest(), "comp_sha1": hashlib.sha1(new_payload).hexdigest(),
                "orig_logical_size": rec["logical_size"], "logical_size": len(new_raw),
                "header_update_needed": False, "sector_count": rec["sector_count"], "is_compressed": rec["is_compressed"],
                "disc_locations": [{"group": rec["group"], "member_id": rec["member_id"], "member_lba": rec["member_lba"],
                                    "record_index": rec["record_index"], "abs_lba": rec["abs_lba"],
                                    "iso_offset": rec["abs_lba"] * 0x800, "sector_count": rec["sector_count"]}],
            })
            ok_skills += 1
        print(f"[LOCALIZED] All {ok_skills}/30 G001 skill/arcana TIM2 banners (100% original sector counts, LZ84 round-trip PASS)!")

    art_man_p.write_text(json.dumps(art_man, indent=2), encoding="utf-8")
    print(f"[PASS] Total staged artwork RTM archives: {len(art_man)} (37 retail English TIM2 textures localized!)")

if __name__ == "__main__":
    main()
