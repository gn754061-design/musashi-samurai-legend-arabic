#!/usr/bin/env python3
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/work/tools")
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CURR_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
MANIFEST = Path("/work/translations/manifest.json")
OUT_DIR = Path("/work/research/step1_details")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_rec(f, r):
    f.seek(r["abs_lba"] * 0x800)
    b = f.read(r["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: r["logical_size"]] if r["is_compressed"] else b[: r["logical_size"]]


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by = {}
    for r in man["all_records"]:
        by.setdefault(r["name"], []).append(r)

    items = []
    with BASE_ISO.open("rb") as fb, CURR_ISO.open("rb") as fc:
        # Check PL0019 rec=0 vs rec=1 BASE vs CURR
        print("=== PL0019.RTM BASE vs CURR ===")
        for r in by["PL0019.RTM"]:
            pb = tm2.TIM2File.parse(arc.PackageArchive.parse(get_rec(fb, r)).entries[0].data).pictures[0]
            pc = tm2.TIM2File.parse(arc.PackageArchive.parse(get_rec(fc, r)).entries[0].data).pictures[0]
            print(
                f"  rec={r['record_index']} base={hashlib.sha1(pb.img_data).hexdigest()[:10]} "
                f"curr={hashlib.sha1(pc.img_data).hexdigest()[:10]}"
            )
            items.append((f"PL0019 r={r['record_index']} BASE", pb.decode_rgba().rotate(90, expand=True)))
            items.append((f"PL0019 r={r['record_index']} CURR", pc.decode_rgba().rotate(90, expand=True)))

        # Check ME6000 fight.tm2 & lose.tm2 CLUT transparent entries
        r_m6 = by["ME6000.RTM"][1]
        for e in arc.PackageArchive.parse(get_rec(fb, r_m6)).entries:
            p = tm2.TIM2File.parse(e.data).pictures[0]
            cl = p.decode_clut_rgba()
            low_a = [(i, c) for i, c in enumerate(cl) if c[3] <= 20]
            print(f"ME6000 {e.name} clut_len={len(cl)} low_alpha({len(low_a)})={low_a[:10]}")

        # Check PL0101 g_thrust.tm2 BASE rec=0 CLUT
        r_p101 = by["PL0101.RTM"][0]
        p101 = tm2.TIM2File.parse(arc.PackageArchive.parse(get_rec(fb, r_p101)).entries[0].data).pictures[0]
        # find whichever entry is .tm2 banner
        for e in arc.PackageArchive.parse(get_rec(fb, r_p101)).entries:
            if e.name == "g_thrust.tm2":
                p101 = tm2.TIM2File.parse(e.data).pictures[0]
                cl = p101.decode_clut_rgba()
                low_a = [(i, c) for i, c in enumerate(cl) if c[3] <= 20]
                print(f"PL0101 g_thrust.tm2 clut_len={len(cl)} low_alpha({len(low_a)})={low_a[:10]}")

        # Export SY0001 gage01.tm2, ME2000 menu.tm2/menu00/menu01, SY0101 menu.tm2, ME5000 6_tou1.tm2, SY5000 upper/lower cells info
        checks = [
            ("SY0001.RTM", [0, 1], ("menu00.tm2", "gage01.tm2")),
            ("ME2000.RTM", [0, 1], ("menu.tm2", "menu00.tm2", "menu01.tm2")),
            ("SY0101.RTM", [0, 1], ("menu.tm2",)),
            ("ME5000.RTM", [0, 1], ("6_tou1.tm2",)),
        ]
        for name, idxs, wanted in checks:
            for idx in idxs:
                if idx >= len(by.get(name, [])):
                    continue
                r = by[name][idx]
                pkg = arc.PackageArchive.parse(get_rec(fc, r))
                for e in pkg.entries:
                    if e.name in wanted:
                        im = tm2.TIM2File.parse(e.data).pictures[0].decode_rgba()
                        items.append((f"{name} r={r['record_index']} {e.name} ({im.size[0]}x{im.size[1]})", im))

    cols = 2
    cw, ch = 300, 280
    rows = (len(items) + cols - 1) // cols
    canvas = Image.new("RGBA", (cols * cw, rows * ch), (24, 28, 36, 255))
    d = ImageDraw.Draw(canvas)
    for i, (lbl, im) in enumerate(items):
        x, y = (i % cols) * cw, (i // cols) * ch
        t = im.copy()
        t.thumbnail((cw - 16, ch - 28), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", t.size, (18, 18, 24, 255))
        bg.alpha_composite(t)
        canvas.paste(bg, (x + 8, y + 22))
        d.text((x + 8, y + 4), lbl, fill=(255, 240, 120, 255))
    canvas.save(OUT_DIR / "extra_ui_check.png")
    print(f"Saved {OUT_DIR / 'extra_ui_check.png'} ({len(items)} items)")


if __name__ == "__main__":
    main()
