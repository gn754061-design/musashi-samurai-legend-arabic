#!/usr/bin/env python3
"""
Checks:
1. All remaining minor candidate textures (GM*, NP*, MP70001, SY0001 rec2 vs rec3, ME2000, SY0101, PL0008/9/16/18)
2. All MP10001..MP60024 st1..st6, boss banners, and SY4000..4901 textures (dimensions, bpp, CLUT!)
so we know exact colors/CLUT constraints for every banner we localize!
"""
import json, sys, hashlib
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/work/tools")
import musashi_archive as arc, musashi_lz84 as lz, musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CUR_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
MANIFEST = Path("/work/translations/manifest.json")
SHEET_OUT = Path("/work/research/contact_sheets/misc_text_check.png")


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    with BASE_ISO.open("rb") as fb, CUR_ISO.open("rb") as fc:
        # 1. Inspect CLUTs and sizes of st1..st6, soon, mission*, MP20013:kraken, MP70001, SY0001:menu00/loading, ME2000:menu00, PL0006..PL0147
        targets = [
            ("MP10001.RTM", "st1.tm2"),
            ("MP20001.RTM", "st2.tm2"),
            ("MP30001.RTM", "st3.tm2"),
            ("MP40001.RTM", "st4.tm2"),
            ("MP50001.RTM", "st5.tm2"),
            ("MP60001.RTM", "st6.tm2"),
            ("MP60024.RTM", "st6.tm2"),
            ("MP40001.RTM", "soon.tm2"),
            ("SY4900.RTM",  "soon.tm2"),
            ("MP20013.RTM", "kraken.tm2"),
            ("MP70001.RTM", "fight.tm2"),
            ("MP70001.RTM", "win.tm2"),
            ("MP70001.RTM", "lose.tm2"),
            ("SY0001.RTM",  "loading.tm2"),
            ("SY0001.RTM",  "menu00.tm2"),
            ("ME2000.RTM",  "menu00.tm2"),
            ("SY5000.RTM",  "anim_001.tm2"),
            ("PL0006.RTM",  "arcana_kai.tm2"),
            ("PL0011.RTM",  "arcana_ti.tm2"),
            ("PL0101.RTM",  "g_thrust.tm2"),
        ]
        print("=== TARGET TEXTURE FORMATS & PALETTES ===")
        for rtm, tname in targets:
            recs = [r for r in man["all_records"] if r["name"] == rtm]
            # unique raw hashes in BASE_ISO
            seen = set()
            for r in recs:
                raw = read_rec(fb, r)
                h = hashlib.sha1(raw).hexdigest()[:8]
                if h in seen:
                    continue
                seen.add(h)
                pkg = arc.PackageArchive.parse(raw)
                for e in pkg.entries:
                    if e.name.lower() == tname.lower():
                        p0 = tm2.TIM2File.parse(e.data).pictures[0]
                        clut = p0.decode_clut_rgba()
                        cnt = sum(1 for x in recs if hashlib.sha1(read_rec(fb, x)).hexdigest()[:8] == h)
                        print(f"  {rtm:12s}:{tname:15s} rec={r['record_index']:2d} grp={r['group']} copies={cnt:2d} sha={h} size={p0.width}x{p0.height} img_type={p0.img_type} clut={p0.clut_colors} colors[:8]={clut[:8]}")

        # 2. Export preview sheet of NP0053..58, GM0501, GM0663, GM0545, p05, SY0901, MP10004 rec7, SY0101, ME2000
        chk_archives = ["NP0053.RTM", "NP0054.RTM", "GM0501.RTM", "GM0663.RTM", "GM0545.RTM", "SY0101.RTM", "SY4000.RTM", "SY4001.RTM", "SY4002.RTM", "SY4003.RTM"]
        previews = []
        for rtm in chk_archives:
            recs = [r for r in man["all_records"] if r["name"] == rtm]
            if not recs: continue
            raw = read_rec(fb, recs[0])
            pkg = arc.PackageArchive.parse(raw)
            for e in pkg.entries:
                if e.data[:4] == b"TIM2" and e.name.lower() in ("p06.tm2", "p11.tm2", "miko01.tm2", "gd_mark0.tm2", "te_121.tm2", "menu.tm2", "mission1a.tm2", "mission1b.tm2", "mission2a.tm2", "mission3a.tm2", "mission4a.tm2"):
                    im = tm2.TIM2File.parse(e.data).pictures[0].decode_rgba()
                    previews.append((f"{rtm}:{e.name} ({im.width}x{im.height})", im))
        canvas = Image.new("RGB", (3 * 340, ((len(previews) + 2) // 3) * 200), (24, 28, 36))
        d = ImageDraw.Draw(canvas)
        for i, (lbl, im) in enumerate(previews):
            rr, cc = divmod(i, 3)
            x0, y0 = cc * 340, rr * 200
            d.text((x0 + 4, y0 + 2), lbl, fill=(220, 235, 255))
            im.thumbnail((320, 175))
            bg = Image.new("RGBA", im.size, (32, 36, 48, 255))
            bg.alpha_composite(im)
            canvas.paste(bg.convert("RGB"), (x0 + 4, y0 + 18))
        canvas.save(SHEET_OUT)
        print("Wrote", SHEET_OUT)


if __name__ == "__main__":
    main()
