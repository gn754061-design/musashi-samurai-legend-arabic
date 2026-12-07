#!/usr/bin/env python3
"""
Phase 4 — Native Arabic TIM2 Artwork Localization for Musashi: Samurai Legend (SLUS-20983).
Localizes all 6 confirmed player-facing retail English TIM2 textures:
  1. SY0001.RTM (rec 3, English): loading.tm2 (NOW LOADING -> جارٍ التحميل)
  2. SY0001.RTM (rec 3, English): menu00.tm2  (COMPLETED! -> مكتمل!, Level Up!! -> ارتفع المستوى!!)
  3. SY5000.RTM (rec 0):          anim_001.tm2, anim_002.tm2, anim_003.tm2 (9 frames NOW LOADING -> جارٍ التحميل)
  4. jyouchuu.RTM (rec 1):        levelup.tm2 (Level Up!! rotated 90 CW -> ارتفع المستوى!!)

Preserves exact original TIM2 headers, dimensions, CLUTs, CSM1 swizzling, PS2 alpha scaling,
and original disc sector allocations using native ExpandData LZ84.
Outputs side-by-side comparisons to /work/reports/TIM2_LOCALIZED_COMPARE/
and stages patched .RTM archives to /work/staged_artwork/.
"""

import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_arabic as ar
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
MANIFEST = Path("/work/translations/manifest.json")
STAGED_ART = Path("/work/staged_artwork")
COMPARE_DIR = Path("/work/reports/TIM2_LOCALIZED_COMPARE")
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def draw_outlined_arabic(
    canvas: Image.Image,
    rect: tuple[int, int, int, int],
    text: str,
    font_size: int,
    fill_rgba: tuple[int, int, int, int],
    stroke_rgba: tuple[int, int, int, int] = (0, 0, 0, 255),
    stroke_w: int = 1,
    shadow_rgba: tuple[int, int, int, int] | None = None,
    shadow_offset: tuple[int, int] = (1, 1),
    font_path: str = FONT_PATH,
) -> None:
    x0, y0, x1, y1 = rect
    rw, rh = x1 - x0, y1 - y0
    # Pillow in this container has libraqm/HarfBuzz enabled — pass logical Arabic directly with direction="rtl"!
    sz = font_size
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    while sz > 8:
        font = ImageFont.truetype(font_path, sz)
        bb = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke_w, direction="rtl", language="ar")
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= rw - 4 and th <= rh - 2:
            break
        sz -= 1
    font = ImageFont.truetype(font_path, sz)
    bb = tmp.textbbox((0, 0), text, font=font, stroke_width=stroke_w, direction="rtl", language="ar")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x0 + (rw - tw) // 2 - bb[0]
    ty = y0 + (rh - th) // 2 - bb[1]

    draw = ImageDraw.Draw(canvas)
    if shadow_rgba is not None:
        draw.text(
            (tx + shadow_offset[0], ty + shadow_offset[1]),
            text,
            font=font,
            fill=shadow_rgba,
            stroke_width=stroke_w,
            stroke_fill=shadow_rgba,
            direction="rtl",
            language="ar",
        )
    draw.text(
        (tx, ty),
        text,
        font=font,
        fill=fill_rgba,
        stroke_width=stroke_w,
        stroke_fill=stroke_rgba,
        direction="rtl",
        language="ar",
    )


def save_compare(name: str, orig_im: Image.Image, new_im: Image.Image) -> None:
    w, h = orig_im.size
    scale = 2 if max(w, h) <= 128 else 1
    o_s = orig_im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
    n_s = new_im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
    cw, ch = o_s.width * 2 + 24, o_s.height + 34
    out = Image.new("RGB", (cw, ch), (32, 36, 48))
    bg_o = Image.new("RGBA", o_s.size, (45, 50, 65, 255))
    bg_o.alpha_composite(o_s)
    bg_n = Image.new("RGBA", n_s.size, (45, 50, 65, 255))
    bg_n.alpha_composite(n_s)
    out.paste(bg_o.convert("RGB"), (8, 26))
    out.paste(bg_n.convert("RGB"), (o_s.width + 16, 26))
    d = ImageDraw.Draw(out)
    d.text((8, 6), f"ORIGINAL: {name}", fill=(220, 220, 220))
    d.text((o_s.width + 16, 6), f"ARABIC (TIM2 RE-ENCODED): {name}", fill=(160, 255, 180))
    out.save(COMPARE_DIR / f"compare_{name}.png")


def edit_loading_tm2(orig_rgba: Image.Image) -> Image.Image:
    im = Image.new("RGBA", orig_rgba.size, (0, 0, 0, 0))
    draw_outlined_arabic(
        im,
        (2, 90, 126, 114),
        "جارٍ التحميل...",
        font_size=14,
        fill_rgba=(255, 255, 255, 255),
        stroke_rgba=(0, 0, 0, 255),
        stroke_w=0,
        shadow_rgba=(15, 15, 15, 230),
        shadow_offset=(1, 1),
        font_path=FONT_REG_PATH,
    )
    return im


def edit_menu00_tm2(orig_rgba: Image.Image) -> Image.Image:
    im = orig_rgba.copy()
    d = ImageDraw.Draw(im)
    # 1. Replace COMPLETED! banner (x=0..96, y=0..28) with jagged-edge crimson ribbon + crisp "تم!"
    d.rectangle([0, 0, 96, 28], fill=(0, 0, 0, 0))
    # Jagged stylized crimson ribbon matching original Musashi brush banner energy
    ribbon = [(5, 3), (92, 2), (95, 9), (90, 15), (94, 22), (88, 25), (3, 24), (1, 17), (5, 11)]
    d.polygon(ribbon, fill=(210, 32, 24, 255), outline=(55, 8, 8, 255))
    draw_outlined_arabic(
        im,
        (8, 2, 88, 24),
        "تم!",
        font_size=17,
        fill_rgba=(255, 252, 248, 255),
        stroke_rgba=(45, 5, 5, 255),
        stroke_w=1,
        shadow_rgba=(75, 10, 10, 220),
        shadow_offset=(1, 1),
        font_path=FONT_PATH,
    )
    # 2. Replace Level Up!! badge (x=19..99, y=64..97) with crisp fiery gold/orange "مستوى جديد!"
    d.rectangle([19, 64, 99, 97], fill=(0, 0, 0, 0))
    draw_outlined_arabic(
        im,
        (19, 64, 99, 97),
        "مستوى جديد!",
        font_size=16,
        fill_rgba=(255, 242, 125, 255),
        stroke_rgba=(230, 95, 15, 255),
        stroke_w=1,
        shadow_rgba=(135, 35, 5, 240),
        shadow_offset=(1, 1),
        font_path=FONT_PATH,
    )
    return im


def edit_anim_loading_tm2(orig_rgba: Image.Image, active_cells: list[tuple[int, int]]) -> Image.Image:
    im = orig_rgba.copy()
    d = ImageDraw.Draw(im)
    for cx, cy in active_cells:
        x0, y0 = cx * 128, cy * 128
        # Clear ONLY the NOW LOADING strip (y=78..112), leaving Musashi silhouette (y=0..76) 100% untouched!
        d.rectangle([x0, y0 + 78, x0 + 127, y0 + 112], fill=(0, 0, 0, 0))
        draw_outlined_arabic(
            im,
            (x0 + 2, y0 + 80, x0 + 126, y0 + 105),
            "جارٍ التحميل...",
            font_size=14,
            fill_rgba=(242, 98, 58, 255),
            stroke_rgba=(110, 28, 15, 255),
            stroke_w=0,
            shadow_rgba=(90, 22, 12, 220),
            shadow_offset=(1, 1),
            font_path=FONT_REG_PATH,
        )
    return im


def edit_jyouchuu_levelup(orig_rgba: Image.Image) -> Image.Image:
    # Original is 64x256 rotated 90 degrees clockwise (reading top-to-bottom).
    # Render horizontally on 256x64 matching golden-orange + purple-blue 3D drop shadow, then rotate 90 CW!
    horiz = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    draw_outlined_arabic(
        horiz,
        (10, 6, 246, 58),
        "مستوى جديد!",
        font_size=34,
        fill_rgba=(255, 198, 62, 255),
        stroke_rgba=(125, 68, 16, 255),
        stroke_w=1,
        shadow_rgba=(95, 90, 155, 255),
        shadow_offset=(3, 4),
        font_path=FONT_PATH,
    )
    return horiz.transpose(Image.Transpose.ROTATE_270)


def main():
    STAGED_ART.mkdir(parents=True, exist_ok=True)
    COMPARE_DIR.mkdir(parents=True, exist_ok=True)
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))

    targets = [
        # (archive_name, group, member_id, record_index, subfile_handlers)
        (
            "SY0001.RTM",
            "G000",
            1,
            3,  # English copy only! (rec 2 is Japanese)
            {
                "loading.tm2": edit_loading_tm2,
                "menu00.tm2": edit_menu00_tm2,
            },
        ),
        (
            "SY5000.RTM",
            "G000",
            5000,
            0,
            {
                "anim_001.tm2": lambda im: edit_anim_loading_tm2(im, [(0, 0), (1, 0), (0, 1), (1, 1)]),
                "anim_002.tm2": lambda im: edit_anim_loading_tm2(im, [(0, 0), (1, 0), (0, 1)]),
                "anim_003.tm2": lambda im: edit_anim_loading_tm2(im, [(0, 0), (1, 0)]),
            },
        ),
        (
            "jyouchuu.RTM",
            "G003",
            1,
            1,
            {
                "levelup.tm2": edit_jyouchuu_levelup,
            },
        ),
    ]

    staged_art_manifest = []
    with BASE_ISO.open("rb") as iso:
        for nm, grp, mid, ridx, handlers in targets:
            rec = [
                r
                for r in man["all_records"]
                if r["name"] == nm and r["group"] == grp and r["member_id"] == mid and r["record_index"] == ridx
            ][0]
            iso.seek(rec["abs_lba"] * 0x800)
            comp = iso.read(rec["sector_count"] * 0x800)
            orig_raw = lz.decompress_rcf_sectors(comp) if rec["is_compressed"] else comp[: rec["logical_size"]]
            pkg = arc.PackageArchive.parse(orig_raw)

            for e in pkg.entries:
                if e.name in handlers:
                    tf = tm2.TIM2File.parse(e.data)
                    assert tf.serialize() == e.data
                    p0 = tf.pictures[0]
                    orig_rgba = p0.decode_rgba()
                    edited_rgba = handlers[e.name](orig_rgba)
                    p0.encode_from_rgba(edited_rgba)
                    new_tm2_bytes = tf.serialize()
                    assert len(new_tm2_bytes) == len(e.data), f"TIM2 byte size changed on {nm}:{e.name}!"
                    # Decode back from re-encoded TIM2 so comparison shows EXACT PS2 CLUT-quantized output!
                    redecoded = tm2.TIM2File.parse(new_tm2_bytes).pictures[0].decode_rgba()
                    save_compare(f"{nm.replace('.', '_')}_{e.name.replace('.', '_')}", orig_rgba, redecoded)
                    e.data = new_tm2_bytes
                    print(f"[LOCALIZED TIM2] {nm}:{e.name} ({p0.width}x{p0.height}, {len(new_tm2_bytes)}B exact)")

            new_raw = pkg.serialize(pad_to_orig=True)
            assert len(new_raw) == len(orig_raw)
            new_payload = lz.compress_rcf_sectors(new_raw, target_sectors=rec["sector_count"])
            assert lz.decompress_rcf_sectors(new_payload) == new_raw

            out_bin = STAGED_ART / f"{grp}_{nm.replace('.', '_')}_rec{ridx}.bin"
            out_bin.write_bytes(new_payload)
            staged_art_manifest.append({
                "kind": "artwork_rtm",
                "name": nm,
                "payload_file": str(out_bin),
                "raw_sha1": hashlib.sha1(new_raw).hexdigest(),
                "comp_sha1": hashlib.sha1(new_payload).hexdigest(),
                "orig_logical_size": rec["logical_size"],
                "logical_size": len(new_raw),
                "header_update_needed": False,
                "sector_count": rec["sector_count"],
                "is_compressed": rec["is_compressed"],
                "disc_locations": [{
                    "group": rec["group"],
                    "member_id": rec["member_id"],
                    "member_lba": rec["member_lba"],
                    "record_index": rec["record_index"],
                    "abs_lba": rec["abs_lba"],
                    "iso_offset": rec["abs_lba"] * 0x800,
                    "sector_count": rec["sector_count"],
                }],
            })
            print(f"[STAGED ARTWORK] {nm} (rec {ridx}, LBA 0x{rec['abs_lba']:x}, {rec['sector_count']} sectors, LZ84 round-trip PASS)")

    (STAGED_ART / "artwork_manifest.json").write_text(json.dumps(staged_art_manifest, indent=2), encoding="utf-8")
    print(f"[PASS] Localized & staged {len(staged_art_manifest)} RTM artwork archives (6 TIM2 textures)!")


if __name__ == "__main__":
    main()
