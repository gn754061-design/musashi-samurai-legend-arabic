#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, "/work/tools")
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CURR_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
MANIFEST = Path("/work/translations/manifest.json")
OUT_DIR = Path("/work/research/prototypes")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_rec(f, r):
    f.seek(r["abs_lba"] * 0x800)
    b = f.read(r["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: r["logical_size"]] if r["is_compressed"] else b[: r["logical_size"]]


def find_sub(f, r, sname):
    pkg = arc.PackageArchive.parse(get_rec(f, r))
    for e in pkg.entries:
        if e.name == sname:
            return tm2.TIM2File.parse(e.data).pictures[0]
    return None


def premul_quantize(pic: tm2.TIM2Picture, rgba_img: Image.Image) -> Image.Image:
    """
    Quantize RGBA image onto pic's exact fixed CLUT using premultiplied RGBA distance,
    avoiding color-bleed artifacts on low-alpha pixels and 4bpp/8bpp non-black alpha=0 slots.
    Returns the decoded round-tripped RGBA image for inspection (and modifies pic in place).
    """
    clut = pic.decode_clut_rgba()
    w, h = pic.width, pic.height
    rgba = rgba_img.convert("RGBA")
    px = rgba.load()

    # Precompute premultiplied CLUT coordinates (ar, ag, ab, a)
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
    else:
        out = bytearray(w * h)
        for y in range(h):
            row_off = y * w
            for x in range(w):
                out[row_off + x] = nearest(px[x, y]) & 0xFF
        pic.img_data = bytes(out)
    return pic.decode_rgba()


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by = {}
    for r in man["all_records"]:
        by.setdefault(r["name"], []).append(r)

    with BASE_ISO.open("rb") as fb, CURR_ISO.open("rb") as fc:
        # 1. Check ALL 9 cells of SY5000 (lowest Musashi pixel row and NOW LOADING top row)
        print("=== SY5000 ALL 9 CELLS SILHOUETTE BOUNDARIES ===")
        sy5_cells = [
            ("anim_001.tm2", [(0, 0), (1, 0), (0, 1), (1, 1)]),
            ("anim_002.tm2", [(0, 0), (1, 0), (0, 1)]),
            ("anim_003.tm2", [(0, 0), (1, 0)]),
        ]
        for sname, cells in sy5_cells:
            p = find_sub(fb, by["SY5000.RTM"][0], sname)
            im = p.decode_rgba()
            px = im.load()
            for cx, cy in cells:
                x0, y0 = cx * 128, cy * 128
                # find empty separator rows between y=55 and y=95
                empty = [yy for yy in range(55, 95) if all(px[x0 + xx, y0 + yy][3] == 0 for xx in range(128))]
                text_rows = [yy for yy in range(75, 115) if any(px[x0 + xx, y0 + yy][3] > 0 for xx in range(128))]
                print(f"  {sname} cell({cx},{cy}): sep_rows={empty}, orig_text_rows={min(text_rows)}..{max(text_rows)}")

        # 2. Check SY0001.CTD strings for Hydro Blast, Pyro Blast, Hurlwind, Shadow Warrior
        sy1_doc = json.loads(Path("/work/translations/menus/G000_SY0001_CTD_e2e560c7.json").read_text(encoding="utf-8"))
        print("\n=== SY0001.CTD ARCANA CHECK ===")
        for sf in sy1_doc.get("subfiles", []):
            for ent in sf.get("entries", []):
                en = ent.get("english") or ent.get("original") or ""
                if any(k in en.lower() for k in ("hydro blast", "pyro blast", "hurlwind", "shadow warrior", "maelstrom", "tremor thrust")):
                    print(f"  {ent.get('id')}: {en!r} => {ent.get('arabic')!r}")

        # 3. Check why ME6000 fight.tm2 in CURR_ISO had a rectangular patch at CLUT[88]
        p_m6 = find_sub(fc, by["ME6000.RTM"][1], "fight.tm2")
        cl6 = p_m6.decode_clut_rgba()
        print("\n=== ME6000 CURR fight.tm2 CLUT[88] & PLACES ===")
        print(f"  CLUT[88] = {cl6[88]}")
        im6 = p_m6.decode_rgba().rotate(90, expand=True)
        # crop alpha channel of CURR fight.tm2 to check if there's an unintended box around original NOW/FIGHT
        # Check where CLUT[88] appears in rotated space
        w6, h6 = p_m6.width, p_m6.height
        coords88 = [(x, y) for y in range(h6) for x in range(w6) if p_m6.img_data[y * w6 + x] == 88]
        xs88 = [c[0] for c in coords88]; ys88 = [c[1] for c in coords88]
        print(f"  idx=88 raw bbox: x={min(xs88)}..{max(xs88)}, y={min(ys88)}..{max(ys88)} count={len(coords88)}")
        # WAIT: print CLUT[80..95] and CLUT[240..255] of ME6000 BASE fight.tm2!
        p_m6_b = find_sub(fb, by["ME6000.RTM"][1], "fight.tm2")
        cl6b = p_m6_b.decode_clut_rgba()
        print("  ME6000 CLUT[80..95]:", list(enumerate(cl6b[80:96], 80)))
        print("  ME6000 CLUT[240..256]:", list(enumerate(cl6b[240:256], 240)))

        # 4. Refined Loading Screen candidates: test exact BASE baseline y=82..106, open 'م', subtle bold, crisp small kasratan
        p_sy5 = find_sub(fb, by["SY5000.RTM"][0], "anim_001.tm2")
        p_sy1 = find_sub(fb, by["SY0001.RTM"][1], "loading.tm2")
        sy5_clut = p_sy5.decode_clut_rgba()
        sy1_clut = p_sy1.decode_clut_rgba()
        sil_tl = p_sy5.decode_rgba().crop((0, 0, 128, 128))
        ImageDraw.Draw(sil_tl).rectangle([0, 74, 127, 127], fill=(0, 0, 0, 0))

        def render_loading_refined(fpath, font_sz_1x, stroke_w_1x, target_mode="sy5000", sy5_grad="warm"):
            S = 4
            cw, ch = 128 * S, 44 * S
            mask = Image.new("L", (cw, ch), 0)
            dm = ImageDraw.Draw(mask)
            txt = "جار التحميل..."
            sw = int(round(stroke_w_1x * S))
            cur_sz = font_sz_1x * S
            font = ImageFont.truetype(fpath, cur_sz)
            bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw, direction="rtl", language="ar")
            while (bb[2] - bb[0]) > 114 * S and cur_sz > 10 * S:
                cur_sz -= 2
                font = ImageFont.truetype(fpath, cur_sz)
                bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw, direction="rtl", language="ar")
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            # Vertically place so text top sits cleanly ~y=81..82 (10px gap below Musashi at y=71!)
            tx = (cw - tw) // 2 - bb[0]
            ty = (12 * S) - th // 2 - bb[1] + 2 * S
            # Clamp ty so text doesn't clip top
            if ty + bb[1] < 2 * S:
                ty = 2 * S - bb[1]
            dm.text((tx, ty), txt, font=font, fill=255, stroke_width=sw, stroke_fill=255, direction="rtl", language="ar")

            # Add clean crisp kasratan ('ٍ') slightly tucked below 'ر' of "جار"
            bb_left = dm.textbbox((0, 0), " التحميل...", font=font, stroke_width=sw, direction="rtl", language="ar")
            w_left = bb_left[2] - bb_left[0]
            x_ra_center = tx + bb[0] + w_left + int(3.0 * S)
            bb_ra = dm.textbbox((0, 0), "ر", font=font, stroke_width=sw, direction="rtl", language="ar")
            # Anchor below 'ر' descender inside "جار"
            bb_jar = dm.textbbox((0, 0), "جار", font=font, stroke_width=sw, direction="rtl", language="ar")
            y_ra_bot = ty + bb_jar[3]
            ky = y_ra_bot + int(1.0 * S)
            # Clean compact diagonal strokes (~5px wide total, 1.3px stroke weight)
            t_bar = max(3, int(round(1.35 * S)))
            dx = int(round(2.4 * S))
            dy_slant = int(round(1.9 * S))
            dy_gap = int(round(2.6 * S))
            dm.line([(x_ra_center + dx, ky), (x_ra_center - dx, ky + dy_slant)], fill=255, width=t_bar)
            dm.line([(x_ra_center + dx, ky + dy_gap), (x_ra_center - dx, ky + dy_gap + dy_slant)], fill=255, width=t_bar)

            m1 = mask.resize((128, 44), Image.Resampling.LANCZOS)
            if target_mode == "sy5000":
                cell = sil_tl.copy()
                pm, pc = m1.load(), cell.load()
                y_start = 78
                for yy in range(44):
                    gy = y_start + yy
                    if gy >= 128:
                        continue
                    if sy5_grad == "solid1":
                        col = sy5_clut[1]
                    else:
                        # Subtle top-to-bottom warm transition [3 -> 1] continuing Musashi's feet ([2])
                        t = max(0.0, min(1.0, (104 - gy) / 22.0))
                        cidx = max(1, min(3, int(round(1 + t * 2.0))))
                        col = sy5_clut[cidx]
                    for xx in range(128):
                        if pm[xx, yy] >= 112:
                            pc[xx, gy] = col
                return cell
            else:
                out = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
                pm, po = m1.load(), out.load()
                # Shift onto BASE y=96..110 center (center y=102 -> offset text yy=16 at y=86)
                for yy in range(44):
                    gy = 86 + yy
                    if gy >= 128:
                        continue
                    for xx in range(128):
                        a = pm[xx, yy]
                        if a > 12:
                            po[xx, gy] = min(sy1_clut[:9], key=lambda c: abs(c[3] - a))
                return out

        candidates = [
            ("BASE NOW LOADING", p_sy5.decode_rgba().crop((0, 0, 128, 128)), p_sy1.decode_rgba()),
            ("1. IBMPlexMed sw=0.55 grad[3->1]", render_loading_refined("/work/fonts/IBMPlexSansArabic-Medium.ttf", 21, 0.55, "sy5000", "warm"), render_loading_refined("/work/fonts/IBMPlexSansArabic-Medium.ttf", 21, 0.55, "sy0001")),
            ("2. IBMPlexMed sw=0.55 solid[1]", render_loading_refined("/work/fonts/IBMPlexSansArabic-Medium.ttf", 21, 0.55, "sy5000", "solid1"), render_loading_refined("/work/fonts/IBMPlexSansArabic-Medium.ttf", 21, 0.55, "sy0001")),
            ("3. Cairo-Reg sw=0.65 grad[3->1]", render_loading_refined("/work/fonts/Cairo-Regular.ttf", 21, 0.65, "sy5000", "warm"), render_loading_refined("/work/fonts/Cairo-Regular.ttf", 21, 0.65, "sy0001")),
            ("4. NotoSansAr sw=0.60 grad[3->1]", render_loading_refined("/work/fonts/NotoSansArabic-Regular.ttf", 21, 0.60, "sy5000", "warm"), render_loading_refined("/work/fonts/NotoSansArabic-Regular.ttf", 21, 0.60, "sy0001")),
            ("5. DejaVuBold sw=0.25 grad[3->1]", render_loading_refined("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20, 0.25, "sy5000", "warm"), render_loading_refined("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20, 0.25, "sy0001")),
        ]
        ls = Image.new("RGBA", (820, len(candidates) * 270), (16, 20, 28, 255))
        ld = ImageDraw.Draw(ls)
        for i, (lbl, i5, i1) in enumerate(candidates):
            y0 = i * 270
            ld.text((10, y0 + 5), lbl, fill=(255, 240, 120, 255))
            for xx, im_s, sc in [(10, i5, 1), (150, i5, 2), (420, i1, 1), (560, i1, 2)]:
                bg = Image.new("RGBA", (im_s.width * sc, im_s.height * sc), (8, 8, 12, 255))
                bg.alpha_composite(im_s.resize((im_s.width * sc, im_s.height * sc), Image.Resampling.NEAREST))
                ls.paste(bg, (xx, y0 + 24))
        ls.save(OUT_DIR / "loading_refined_candidates.png")
        print(f"\nSaved {OUT_DIR / 'loading_refined_candidates.png'}")

        # 5. Prototype Stage Title Renderer (st1..st6) + Sword Skill / Arena Premul Glow Renderer
        def render_stage_256x128(clut, arabic_text: str, mid_y: int, blue_mode: bool = False) -> Image.Image:
            # 256x128 landscape before ROTATE_270 (to 128x256 vertical in TIM2!)
            w, h = 256, 128
            # Inspect CLUT bright vs halo colors:
            # Gold st1,3,4,5,6: outer halo ~(234,225,6), bright core ~(255,254,252)
            # Blue st2: outer halo ~(3,67,232), mid ~(34,92,238), core ~(108,153,253)
            if blue_mode:
                glow_col = (3, 67, 232, 255)
                stroke_col = (17, 77, 233, 255)
                core_col = (108, 153, 253, 255)
            else:
                glow_col = (234, 225, 6, 255)
                stroke_col = (241, 238, 108, 255)
                core_col = (255, 254, 252, 255)

            S = 2
            cw, ch = w * S, h * S
            # Choose bold modern font sized to fill cleanly (~200-232px wide, ~34-40px tall at 1x)
            font_path = "/work/fonts/Cairo-Regular.ttf"  # wait test DejaVuSans-Bold vs IBMPlexSansArabic-Med vs Cairo
            tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
            sz = 42 * S
            sw = 2 * S
            while sz > 18 * S:
                fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
                bb = tmp.textbbox((0, 0), arabic_text, font=fnt, stroke_width=sw, direction="rtl", language="ar")
                if (bb[2] - bb[0]) <= 228 * S and (bb[3] - bb[1]) <= 46 * S:
                    break
                sz -= 2
            fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
            bb = tmp.textbbox((0, 0), arabic_text, font=fnt, stroke_width=sw, direction="rtl", language="ar")
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (cw - tw) // 2 - bb[0]
            ty = (mid_y * S - th // 2) - bb[1]

            # Build alpha-only glow mask cleanly (NO black RGB bleed!)
            gmask = Image.new("L", (cw, ch), 0)
            dg = ImageDraw.Draw(gmask)
            dg.text((tx, ty), arabic_text, font=fnt, fill=255, stroke_width=int(round(4.5 * S)), stroke_fill=255, direction="rtl", language="ar")
            gmask = gmask.filter(ImageFilter.GaussianBlur(radius=3.5 * S))
            # Soft ramp alpha cleanly onto glow_col
            glow_rgba = Image.new("RGBA", (cw, ch), (glow_col[0], glow_col[1], glow_col[2], 0))
            glow_rgba.putalpha(gmask)

            # Mid-stroke + bright core
            fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            df = ImageDraw.Draw(fg)
            df.text((tx, ty), arabic_text, font=fnt, fill=core_col, stroke_width=int(round(1.6 * S)), stroke_fill=stroke_col, direction="rtl", language="ar")
            # Crisp inner highlight slightly inset (stroke_width=0)
            df.text((tx, ty), arabic_text, font=fnt, fill=core_col, stroke_width=0, direction="rtl", language="ar")

            combined = Image.alpha_composite(glow_rgba, fg).resize((w, h), Image.Resampling.LANCZOS)
            return combined

        # Clean alpha-only glow banner for 512x128 Sword Skills & Arena (ZERO black RGB bleed / ZERO dark boxes!)
        def render_skill_glow_clean(w: int, h: int, text: str, max_sz: int, glow_rgb=(250, 78, 1), fg_rgb=(255, 255, 255)) -> Image.Image:
            S = 2
            cw, ch = w * S, h * S
            tmp = ImageDraw.Draw(Image.new("L", (1, 1)))
            sz = max_sz * S
            while sz > 14 * S:
                fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
                bb = tmp.textbbox((0, 0), text, font=fnt, stroke_width=2 * S, direction="rtl", language="ar")
                if (bb[2] - bb[0]) <= (w - 44) * S and (bb[3] - bb[1]) <= (h - 24) * S:
                    break
                sz -= 2
            fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", sz)
            bb = tmp.textbbox((0, 0), text, font=fnt, stroke_width=2 * S, direction="rtl", language="ar")
            tx = (cw - (bb[2] - bb[0])) // 2 - bb[0]
            ty = (ch - (bb[3] - bb[1])) // 2 - bb[1]

            # Pure alpha mask blurred -> colored with constant glow_rgb (ZERO black RGB darkening!)
            gmask = Image.new("L", (cw, ch), 0)
            dg = ImageDraw.Draw(gmask)
            dg.text((tx, ty), text, font=fnt, fill=255, stroke_width=7 * S, stroke_fill=255, direction="rtl", language="ar")
            gmask = gmask.filter(ImageFilter.GaussianBlur(radius=6.0 * S))
            # Boost glow alpha slightly near stroke and taper cleanly to 0
            glow_img = Image.new("RGBA", (cw, ch), (glow_rgb[0], glow_rgb[1], glow_rgb[2], 0))
            glow_img.putalpha(gmask)

            fg = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
            df = ImageDraw.Draw(fg)
            df.text((tx, ty), text, font=fnt, fill=(*fg_rgb, 255), stroke_width=3 * S, stroke_fill=(*glow_rgb, 255), direction="rtl", language="ar")
            df.text((tx, ty), text, font=fnt, fill=(*fg_rgb, 255), stroke_width=0, direction="rtl", language="ar")

            return Image.alpha_composite(glow_img, fg).resize((w, h), Image.Resampling.LANCZOS)

        stage_specs = [
            ("MP10001.RTM", "st1.tm2", "غابة الينبوع", 69, False),
            ("MP20001.RTM", "st2.tm2", "منجم روكفور", 69, True),
            ("MP30001.RTM", "st3.tm2", "جبل تيروار", 62, False),
            ("MP40001.RTM", "st4.tm2", "أدغال بيكودون", 64, False),
            ("MP50001.RTM", "st5.tm2", "معبد مونا", 60, False),
            ("MP60001.RTM", "st6.tm2", "جزيرة الحصن", 54, False),
        ]
        st_comp = Image.new("RGBA", (540, (len(stage_specs) + 3) * 145), (16, 20, 26, 255))
        std = ImageDraw.Draw(st_comp)
        for i, (aname, sname, ar_txt, mid_y, bmode) in enumerate(stage_specs):
            pic = find_sub(fb, by[aname][0], sname)
            orig_rot = pic.decode_rgba().rotate(90, expand=True)
            cand_horiz = render_stage_256x128(pic.decode_clut_rgba(), ar_txt, mid_y, bmode)
            new_rot = premul_quantize(pic, cand_horiz.transpose(Image.Transpose.ROTATE_270)).rotate(90, expand=True)
            y0 = i * 145
            std.text((8, y0 + 2), f"{aname} ({ar_txt})", fill=(255, 240, 120, 255))
            bg1 = Image.new("RGBA", (256, 128), (10, 12, 16, 255)); bg1.alpha_composite(orig_rot)
            bg2 = Image.new("RGBA", (256, 128), (10, 12, 16, 255)); bg2.alpha_composite(new_rot)
            st_comp.paste(bg1, (8, y0 + 18))
            st_comp.paste(bg2, (274, y0 + 18))

        # Test Tremor Thrust, Maelstrom, FIGHT! (clean premul 8bpp!)
        skill_specs = [
            ("PL0011.RTM", "arcana_ti.tm2", "الطعنة الزلزالية", (250, 78, 1), (255, 255, 255)),
            ("PL0006.RTM", "arcana_kai.tm2", "الدوامة", (250, 78, 1), (255, 255, 255)),
            ("MP70001.RTM", "fight.tm2", "قاتل!", (250, 78, 1), (255, 255, 255)),
        ]
        # Take rec=2 for PL0006 (EN Maelstrom), rec=0 for PL0011/MP70001
        for j, (aname, sname, ar_txt, grgb, frgb) in enumerate(skill_specs):
            r = by[aname][1] if aname == "PL0006.RTM" else by[aname][0]
            pic = find_sub(fb, r, sname)
            orig_rot = pic.decode_rgba().rotate(90, expand=True)
            cand_horiz = render_skill_glow_clean(512, 128, ar_txt, 74, grgb, frgb)
            new_rot = premul_quantize(pic, cand_horiz.transpose(Image.Transpose.ROTATE_270)).rotate(90, expand=True)
            y0 = (len(stage_specs) + j) * 145
            std.text((8, y0 + 2), f"{aname} ({ar_txt}) [1x->512x128 thumb]", fill=(140, 255, 180, 255))
            o_t = orig_rot.resize((256, 64), Image.Resampling.LANCZOS)
            n_t = new_rot.resize((256, 64), Image.Resampling.LANCZOS)
            bg1 = Image.new("RGBA", (256, 64), (10, 12, 16, 255)); bg1.alpha_composite(o_t)
            bg2 = Image.new("RGBA", (256, 64), (10, 12, 16, 255)); bg2.alpha_composite(n_t)
            st_comp.paste(bg1, (8, y0 + 22))
            st_comp.paste(bg2, (274, y0 + 22))

        st_comp.save(OUT_DIR / "stage_and_skill_prototypes.png")
        print(f"Saved {OUT_DIR / 'stage_and_skill_prototypes.png'}")


if __name__ == "__main__":
    main()
