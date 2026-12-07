#!/usr/bin/env python3
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "/work/tools")
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CURR_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
MANIFEST = Path("/work/translations/manifest.json")
OUT_DIR = Path("/work/research/loading_tests")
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


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by = {}
    for r in man["all_records"]:
        by.setdefault(r["name"], []).append(r)

    with BASE_ISO.open("rb") as fb, CURR_ISO.open("rb") as fc:
        # 1. Diagnose ME6000 fight.tm2 in CURR_ISO
        p_m6 = find_sub(fc, by["ME6000.RTM"][1], "fight.tm2")
        im_m6 = p_m6.decode_rgba().rotate(90, expand=True)
        px6 = im_m6.load()
        rows_hist = {}
        for y in range(im_m6.height):
            cnt = sum(1 for x in range(im_m6.width) if 0 < px6[x, y][3] < 40)
            if cnt > 0:
                rows_hist[y] = cnt
        print("ME6000 fight.tm2 rows with 0<a<40:", rows_hist)
        # Check exact idx distribution in a border strip of original vs curr fight.tm2
        w6, h6 = p_m6.width, p_m6.height
        raw_indices = list(p_m6.img_data)
        from collections import Counter
        print("ME6000 fight.tm2 top-10 used CLUT indices:", Counter(raw_indices).most_common(10))

        # 2. Inspect exact y-range & CLUT indices of BASE SY5000 anim_001 and BASE SY0001 loading.tm2
        p_sy5 = find_sub(fb, by["SY5000.RTM"][0], "anim_001.tm2")
        w5, h5 = p_sy5.width, p_sy5.height
        print("\n=== BASE SY5000 anim_001 top-left cell (128x128) row index profile ===")
        row_profile = {}
        for y in range(128):
            idxs = set()
            row_off = (y * w5) // 2
            for x in range(0, 128, 2):
                b = p_sy5.img_data[row_off + x // 2]
                c0, c1 = b & 0x0F, (b >> 4) & 0x0F
                if c0:
                    idxs.add(c0)
                if c1:
                    idxs.add(c1)
            if idxs:
                row_profile[y] = sorted(idxs)
        # Print blank separator rows and y=70..127
        empty_rows = [y for y in range(128) if y not in row_profile]
        print(f"  Empty rows in TL cell: {empty_rows}")
        for y in range(70, 120):
            if y in row_profile:
                print(f"  y={y:3d}: indices={row_profile[y]}")

        p_sy1 = find_sub(fb, by["SY0001.RTM"][1], "loading.tm2")
        im_sy1 = p_sy1.decode_rgba()
        print("\n=== BASE SY0001 loading.tm2 ===")
        print(f"  bbox={im_sy1.getbbox()}")
        p_sy1_c = find_sub(fc, by["SY0001.RTM"][1], "loading.tm2").decode_rgba()
        print(f"  CURR bbox={p_sy1_c.getbbox()}")

        # 3. Render 5 loading screen font candidates for SY5000 (quantized to SY5000 CLUT) & SY0001
        sy5_clut = p_sy5.decode_clut_rgba()
        sy1_clut = p_sy1.decode_clut_rgba()
        # Extract untouched Musashi silhouette from top-left cell (y=0..82)
        base_tl = p_sy5.decode_rgba().crop((0, 0, 128, 128))
        silhouette_tl = base_tl.copy()
        d_sil = ImageDraw.Draw(silhouette_tl)
        d_sil.rectangle([0, 82, 127, 127], fill=(0, 0, 0, 0))

        fonts_to_try = [
            ("DejaVuSans-Bold (sw=0, sz20)", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20, 0),
            ("DejaVuSans-Bold (sw=1, sz19)", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19, 1),
            ("IBMPlexSansArabic-Med (sw=1, sz21)", "/work/fonts/IBMPlexSansArabic-Medium.ttf", 21, 1),
            ("Cairo-Reg + BoldStroke (sw=1, sz21)", "/work/fonts/Cairo-Regular.ttf", 21, 1),
            ("Tahoma-Reg + BoldStroke (sw=1, sz19)", "/work/fonts/Tahoma-Regular.ttf", 19, 1),
            ("NotoSansArabic + BoldStroke (sw=1, sz21)", "/work/fonts/NotoSansArabic-Regular.ttf", 21, 1),
        ]

        # Test rendering with 4x supersampling + clean threshold -> vertical orange gradient matching BASE indices
        # BASE NOW LOADING uses indices: y=86..108 -> from index 6 down to 1? Check output, let's use gradient based on y
        def make_sy5_candidate(fpath, sz, sw, separate_kasratan=True):
            S = 4
            # Draw text in grayscale mask at 4x resolution in box (120*S, 42*S)
            # Target strip: y=84..116 (center y ~ 100), box width=122 (x=3..125)
            cw, ch = 128 * S, 44 * S
            mask = Image.new("L", (cw, ch), 0)
            dm = ImageDraw.Draw(mask)
            font = ImageFont.truetype(fpath, sz * S)
            txt = "جار التحميل..." if separate_kasratan else "جارٍ التحميل..."
            bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw * S, direction="rtl", language="ar")
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            # Fit inside 118*S width cleanly
            cur_sz = sz * S
            while tw > 116 * S and cur_sz > 10 * S:
                cur_sz -= 2
                font = ImageFont.truetype(fpath, cur_sz)
                bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw * S, direction="rtl", language="ar")
                tw, th = bb[2] - bb[0], bb[3] - bb[1]
            tx = (cw - tw) // 2 - bb[0]
            ty = (ch - th) // 2 - bb[1] - (2 * S if separate_kasratan else 0)
            dm.text((tx, ty), txt, font=font, fill=255, stroke_width=sw * S, stroke_fill=255, direction="rtl", language="ar")

            if separate_kasratan:
                # Find x-position of 'جار' by measuring bbox of " التحميل..."? Better: draw kasratan right under the 'ر' of "جار"
                # Wait: in RTL "جار التحميل...", "التحميل..." is on the LEFT and "جار" is on the RIGHT!
                # Specifically, measure "جار" prefix bbox from right edge (tx + bb[0] + tw) -> subtract width of "جار" + space?
                # Even simpler & exact: measure " التحميل..." width from left edge!
                bb_left = dm.textbbox((0, 0), " التحميل...", font=font, stroke_width=sw * S, direction="rtl", language="ar")
                w_left = bb_left[2] - bb_left[0]
                # 'ر' is just to the right of " التحميل..."! Specifically at x = (left of text) + w_left + small gap
                x_text_left = tx + bb[0]
                x_ra_approx = x_text_left + w_left + int(3.5 * S)
                # Baseline of text is ty + ? Wait let's measure "ر" bottom!
                bb_ra = dm.textbbox((0, 0), "جار", font=font, stroke_width=sw * S, direction="rtl", language="ar")
                y_ra_bot = ty + bb_ra[3]
                # Draw two crisp angled parallel kasratan strokes cleanly below 'ر'
                kx = x_ra_approx
                ky = y_ra_bot + int(1.5 * S)
                t_bar = int(2.2 * S)
                # Two crisp parallel tilted strokes (/) for ٍ
                dm.line([(kx + 4 * S, ky), (kx - 3 * S, ky + 3.2 * S)], fill=255, width=t_bar)
                dm.line([(kx + 4 * S, ky + 4.0 * S), (kx - 3 * S, ky + 7.2 * S)], fill=255, width=t_bar)

            # Downsample 4x -> 1x with LANCZOS and quantize crisply onto SY5000 CLUT[1..15]
            mask_1x = mask.resize((128, 44), Image.Resampling.LANCZOS)
            cell = silhouette_tl.copy()
            px_m = mask_1x.load()
            px_c = cell.load()
            y_base = 80
            for yy in range(44):
                gy = y_base + yy
                if gy >= 128:
                    continue
                # Pick vertical orange gradient matching lower part of Musashi (indices 5 down to 1 across y=84..116)
                t = max(0.0, min(1.0, (115 - gy) / 36.0))
                idx = max(1, min(6, int(round(1 + t * 4.5))))
                col = sy5_clut[idx]
                for xx in range(128):
                    if px_m[xx, yy] >= 120:
                        px_c[xx, gy] = col
            return cell

        def make_sy1_candidate(fpath, sz, sw, separate_kasratan=True):
            # SY0001 loading.tm2: 128x128 4bpp pure white with 8-level alpha ramp [0..8]
            S = 4
            cw, ch = 128 * S, 128 * S
            mask = Image.new("L", (cw, ch), 0)
            dm = ImageDraw.Draw(mask)
            txt = "جار التحميل..." if separate_kasratan else "جارٍ التحميل..."
            cur_sz = sz * S
            font = ImageFont.truetype(fpath, cur_sz)
            bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw * S, direction="rtl", language="ar")
            while (bb[2] - bb[0]) > 114 * S and cur_sz > 10 * S:
                cur_sz -= 2
                font = ImageFont.truetype(fpath, cur_sz)
                bb = dm.textbbox((0, 0), txt, font=font, stroke_width=sw * S, direction="rtl", language="ar")
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            # BASE SY0001 bbox was roughly y=94..111 (let's match center y=102)
            tx = (cw - tw) // 2 - bb[0]
            ty = (100 * S - th // 2) - bb[1]
            dm.text((tx, ty), txt, font=font, fill=255, stroke_width=sw * S, stroke_fill=255, direction="rtl", language="ar")
            if separate_kasratan:
                bb_left = dm.textbbox((0, 0), " التحميل...", font=font, stroke_width=sw * S, direction="rtl", language="ar")
                w_left = bb_left[2] - bb_left[0]
                x_ra = tx + bb[0] + w_left + int(3.5 * S)
                bb_ra = dm.textbbox((0, 0), "جار", font=font, stroke_width=sw * S, direction="rtl", language="ar")
                ky = ty + bb_ra[3] + int(1.5 * S)
                t_bar = int(2.2 * S)
                dm.line([(x_ra + 4 * S, ky), (x_ra - 3 * S, ky + 3.2 * S)], fill=255, width=t_bar)
                dm.line([(x_ra + 4 * S, ky + 4.0 * S), (x_ra - 3 * S, ky + 7.2 * S)], fill=255, width=t_bar)
            m1 = mask.resize((128, 128), Image.Resampling.LANCZOS)
            out = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
            pm, po = m1.load(), out.load()
            for y in range(128):
                for x in range(128):
                    a = pm[x, y]
                    if a > 12:
                        # Map directly to closest of [0..8] white alpha ramp!
                        best = min(sy1_clut[:9], key=lambda c: abs(c[3] - a))
                        po[x, y] = best
            return out

        # Build comparison grid: 1x & 2x zoom side by side, plus BASE & CURR references
        cols = 2
        row_h = 280
        total_rows = len(fonts_to_try) + 2
        sheet = Image.new("RGBA", (820, total_rows * row_h), (18, 22, 30, 255))
        sd = ImageDraw.Draw(sheet)

        # Row 0: BASE, Row 1: CURR RC7
        ref_rows = [
            ("BASE ORIGINAL (NOW LOADING)", base_tl, im_sy1),
            ("CURR RC7 BUGGY (14px + black shadow bug)", find_sub(fc, by["SY5000.RTM"][0], "anim_001.tm2").decode_rgba().crop((0, 0, 128, 128)), p_sy1_c),
        ]
        all_rows = ref_rows + [
            (lbl, make_sy5_candidate(fp, sz, sw, True), make_sy1_candidate(fp, sz, sw, True))
            for lbl, fp, sz, sw in fonts_to_try
        ]
        for idx, (lbl, im5, im1) in enumerate(all_rows):
            y0 = idx * row_h
            sd.text((10, y0 + 6), lbl, fill=(255, 240, 120, 255))
            # 1x SY5, 2x SY5, 1x SY1, 2x SY1 on black background
            for xx, im_s, scale, cap in [
                (10, im5, 1, "SY5000 1x"),
                (150, im5, 2, "SY5000 2x"),
                (420, im1, 1, "SY0001 1x"),
                (560, im1, 2, "SY0001 2x"),
            ]:
                bg = Image.new("RGBA", (im_s.width * scale, im_s.height * scale), (8, 8, 12, 255))
                bg.alpha_composite(im_s.resize((im_s.width * scale, im_s.height * scale), Image.Resampling.NEAREST))
                sheet.paste(bg, (xx, y0 + 26))
        sheet.save(OUT_DIR / "loading_font_candidates.png")
        print(f"Saved {OUT_DIR / 'loading_font_candidates.png'}")


if __name__ == "__main__":
    main()
