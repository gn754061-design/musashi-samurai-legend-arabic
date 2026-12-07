#!/usr/bin/env python3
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
RAW_AUDIT = Path("/work/research/graphics_audit_raw.json")
OUT_DIR = Path("/work/research/step1_details")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def find_sub(f, rec, sname):
    pkg = arc.PackageArchive.parse(read_rec(f, rec))
    for e in pkg.entries:
        if e.name == sname:
            return tm2.TIM2File.parse(e.data).pictures[0]
    return None


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_name = {}
    for r in man["all_records"]:
        by_name.setdefault(r["name"], []).append(r)

    with BASE_ISO.open("rb") as fb, CURR_ISO.open("rb") as fc:
        # 1. Inspect ALL records & entries of SY0001.RTM, SY5000.RTM, ME2000.RTM, ME6000.RTM, PL0019.RTM
        for name in ("SY0001.RTM", "SY5000.RTM", "ME2000.RTM", "ME6000.RTM", "PL0019.RTM"):
            print(f"\n=== {name} ===")
            for r in by_name.get(name, []):
                rawb = read_rec(fb, r)
                pkg = arc.PackageArchive.parse(rawb)
                print(f"  rec={r['record_index']} grp={r['group']} m={r['member_id']} entries={[e.name for e in pkg.entries]}")

        # 2. Check SY4000..4010 and SY4900..4901 record info
        for name in sorted(by_name):
            if name.startswith(("SY40", "SY49")) or name in ("MP40001.RTM", "MP40002.RTM", "MP40004.RTM", "MP40008.RTM", "MP40011.RTM"):
                print(f"  {name}: recs={[(r['group'], r['member_id'], r['record_index']) for r in by_name[name]]}")

        # 3. Export upright full-res PNGs of all 6 stages st1..st6
        st_list = [
            ("MP10001.RTM", "st1.tm2", "MP10001 Whipping Woods"),
            ("MP20001.RTM", "st2.tm2", "MP20001 Roquefort Mine"),
            ("MP30001.RTM", "st3.tm2", "MP30001 Mount Terroir"),
            ("MP40001.RTM", "st4.tm2", "MP40001 Picodon Jungle"),
            ("MP50001.RTM", "st5.tm2", "MP50001 Mourna Temple"),
            ("MP60001.RTM", "st6.tm2", "MP60001 Rampart Isle"),
            ("MP60024.RTM", "st6.tm2", "MP60024 Rampart Isle"),
        ]
        st_canvas = Image.new("RGBA", (600, len(st_list) * 150), (20, 24, 30, 255))
        draw = ImageDraw.Draw(st_canvas)
        for i, (aname, sname, lbl) in enumerate(st_list):
            p = find_sub(fb, by_name[aname][0], sname)
            im = p.decode_rgba().rotate(90, expand=True)
            # Get non-zero alpha bounding box
            bbox = im.getbbox()
            print(f"STAGE {lbl}: rot90 size={im.size}, bbox={bbox}")
            bg = Image.new("RGBA", im.size, (10, 12, 16, 255))
            bg.alpha_composite(im)
            st_canvas.paste(bg, (10, i * 150 + 20))
            draw.text((10, i * 150 + 3), f"{lbl} bbox={bbox}", fill=(255, 240, 120, 255))
        st_canvas.save(OUT_DIR / "stages_st1_to_st6_upright.png")

        # 4. Export full-res SY5000 anim_001..003 BASE vs CURR and SY0001 loading BASE vs CURR
        # Compare side by side on dark background
        l_canvas = Image.new("RGBA", (540, 260 * 3 + 140), (16, 18, 22, 255))
        ld = ImageDraw.Draw(l_canvas)
        for idx, sname in enumerate(("anim_001.tm2", "anim_002.tm2", "anim_003.tm2")):
            pb = find_sub(fb, by_name["SY5000.RTM"][0], sname).decode_rgba()
            pc = find_sub(fc, by_name["SY5000.RTM"][0], sname).decode_rgba()
            # Check bounding box of diff / text region
            # Crop lower half y=140..256 or inspect diff bbox
            diff_coords = []
            pxb, pxc = pb.load(), pc.load()
            for y in range(256):
                for x in range(256):
                    if pxb[x, y] != pxc[x, y]:
                        diff_coords.append((x, y))
            if diff_coords:
                xs = [c[0] for c in diff_coords]
                ys = [c[1] for c in diff_coords]
                print(f"SY5000 {sname} diff bbox: x={min(xs)}..{max(xs)}, y={min(ys)}..{max(ys)}")
            l_canvas.alpha_composite(pb, (5, idx * 260 + 20))
            l_canvas.alpha_composite(pc, (270, idx * 260 + 20))
            ld.text((5, idx * 260 + 4), f"BASE {sname}", fill=(255, 220, 120, 255))
            ld.text((270, idx * 260 + 4), f"CURR {sname}", fill=(120, 255, 180, 255))
        # SY0001 loading (index 0 is rec=2, index 1 is rec=3)
        lb = find_sub(fb, by_name["SY0001.RTM"][1], "loading.tm2").decode_rgba()
        lc = find_sub(fc, by_name["SY0001.RTM"][1], "loading.tm2").decode_rgba()
        l_canvas.alpha_composite(lb, (10, 785))
        l_canvas.alpha_composite(lc, (150, 785))
        ld.text((10, 768), "SY0001 BASE loading", fill=(255, 220, 120, 255))
        ld.text((150, 768), "SY0001 CURR loading", fill=(120, 255, 180, 255))
        # Also zoom 2x lower strip of SY5000 anim_001 BASE & CURR? Put them cleanly
        l_canvas.save(OUT_DIR / "loading_fullres_base_vs_curr.png")

        # 5. Check ME6000 patched fight/win/lose and PL0011 arcana_ti vs PL0006 arcana_kai
        me6 = Image.new("RGBA", (540, 560), (20, 22, 28, 255))
        md = ImageDraw.Draw(me6)
        yoff = 10
        for sname in ("fight.tm2", "win.tm2", "lose.tm2"):
            pc = find_sub(fc, by_name["ME6000.RTM"][1], sname)
            if pc:
                im = pc.decode_rgba().rotate(90, expand=True)
                me6.alpha_composite(im, (10, yoff + 18))
                md.text((10, yoff), f"ME6000 rec=1 CURR {sname}", fill=(160, 255, 160, 255))
                yoff += 135
        # Add PL0011 CURR rec=1 and BASE rec=34 rotated upright
        p11b = find_sub(fb, by_name["PL0011.RTM"][0], "arcana_ti.tm2").decode_rgba().rotate(90, expand=True)
        p11c = find_sub(fc, by_name["PL0011.RTM"][4], "arcana_ti.tm2").decode_rgba().rotate(90, expand=True)
        me6.alpha_composite(p11b, (10, yoff + 18))
        md.text((10, yoff), "PL0011 rec=34 BASE arcana_ti", fill=(255, 200, 120, 255))
        yoff += 135
        # check PL0011 rec=1
        me6.save(OUT_DIR / "me6000_and_arcana.png")

        # 6. Check whether ANY SY/MP/ME/JY/EF texture besides listed ones has 64x384 or 128x256 or 128x512 in RAW_AUDIT
        audit = json.loads(RAW_AUDIT.read_text(encoding="utf-8"))
        print("\n=== ALL MP/SY/ME/JY/EF BANNER-SHAPED OR UNPATCHED TEXTURES ===")
        for item in audit:
            n = item["name"]
            if not n.upper().startswith(("MP", "SY", "ME", "JY", "EF")):
                continue
            for v in item["variants"]:
                for e in v["entries"]:
                    w, h = e.get("w", 0), e.get("h", 0)
                    ename = e.get("entry", e.get("tm2_name", ""))
                    if ((w, h) in ((64, 384), (384, 64), (128, 256), (256, 128), (128, 512), (512, 128)) or any(
                        k in ename.lower() for k in ("load", "menu", "win", "lose", "fight", "st1", "st2", "st3", "st4", "st5", "st6", "soon", "check", "title")
                    )) and not (n.startswith("ME5009")):
                        print(
                            f"  {n:14s} ({len(v['locations']):2d}x) patched={str(v['patched']):5s} "
                            f"{ename:16s} {w}x{h} bpp={e.get('bpp')} grp={v['sample_rec']['group']} r={v['sample_rec']['record_index']}"
                        )


if __name__ == "__main__":
    main()
