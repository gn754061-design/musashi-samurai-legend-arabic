#!/usr/bin/env python3
"""
Extracts and inspects all candidate banner / text-bearing TIM2 textures across all unpatched
and partially patched RTM/TM2 archives, and dumps loading.tm2 / anim_001..003.tm2 details.
"""
import hashlib
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CUR_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
MANIFEST = Path("/work/translations/manifest.json")
RAW_AUDIT = Path("/work/research/graphics_audit_raw.json")
OUT_DIR = Path("/work/research/candidate_banners")


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_lba = {r["abs_lba"]: r for r in man["all_records"]}
    audit = json.loads(RAW_AUDIT.read_text(encoding="utf-8"))

    # 1. Inspect PL0006, PL0011..PL0015, PL0101..PL0147, MP10004, EN0112 variants (patched vs unpatched!)
    print("=== 1. PARTIALLY PATCHED ARCHIVES (UNPATCHED COPIES IN CUR_ISO) ===")
    with BASE_ISO.open("rb") as fb, CUR_ISO.open("rb") as fc:
        for item in audit:
            vs = item["variants"]
            any_p = any(v["patched"] for v in vs)
            all_p = all(v["patched"] for v in vs)
            if any_p and not all_p:
                print(f"\n{item['name']} (variants={len(vs)}):")
                for idx, v in enumerate(vs):
                    r0 = by_lba[v["locations"][0][3]]
                    raw = read_rec(fc, r0)
                    print(f"  var[{idx}] patched={v['patched']} count={len(v['locations'])} sample={v['locations'][0]} sha={v['cur_sha1']}")
                    # Save preview of first entry if TIM2
                    try:
                        pkg = arc.PackageArchive.parse(raw)
                        for e in pkg.entries:
                            if e.data[:4] == b"TIM2":
                                p0 = tm2.TIM2File.parse(e.data).pictures[0]
                                im = p0.decode_rgba()
                                if im.height > im.width * 2:
                                    im = im.transpose(Image.Transpose.ROTATE_90)
                                fn = OUT_DIR / f"partial_{item['name'].replace('.','_')}_v{idx}_rec{r0['record_index']}_{e.name.replace('.','_')}.png"
                                bg = Image.new("RGBA", im.size, (28, 32, 44, 255))
                                bg.alpha_composite(im)
                                bg.save(fn)
                    except Exception:
                        pass

        # 2. Scan ALL unpatched PL*, MP*, SY*, ME*, EF*, EN* (except faces/cuts) for banner dimensions or UI textures
        print("\n=== 2. CANDIDATE TEXT-BEARING TEXTURES IN UNPATCHED PL/MP/SY/ME/EF ===")
        cands = []
        for item in audit:
            n = item["name"]
            if not n.upper().startswith(("PL", "MP", "SY", "ME", "EF")):
                continue
            if n.upper().startswith("ME21"):  # face portraits
                continue
            for vidx, v in enumerate(item["variants"]):
                if v["patched"]:
                    continue
                for e in v["entries"]:
                    w, h = e.get("w", 0), e.get("h", 0)
                    ename = e.get("entry", e.get("tm2_name", ""))
                    if (w, h) in ((64, 384), (384, 64), (64, 256), (256, 64), (96, 384), (384, 96), (128, 512), (512, 128), (128, 256), (256, 128), (256, 256), (512, 256), (512, 512), (128, 128), (128, 64), (256, 32), (128, 32), (64, 128)) or n.upper().startswith(("SY", "ME", "PL")):
                        cands.append((n, vidx, ename, w, h, e.get("bpp"), len(v["locations"]), v["locations"][0]))
        print(f"Found {len(cands)} candidate entries; exporting contact-sheet / previews...")
        for n, vidx, ename, w, h, bpp, cnt, loc0 in cands:
            r0 = by_lba[loc0[3]]
            raw = read_rec(fc, r0)
            try:
                if raw[:4] == b"TIM2":
                    entries_list = [(n, raw)]
                else:
                    pkg = arc.PackageArchive.parse(raw)
                    entries_list = [(e.name, e.data) for e in pkg.entries if e.name == ename]
                for tn, tdata in entries_list:
                    if tdata[:4] != b"TIM2":
                        continue
                    tf = tm2.TIM2File.parse(tdata)
                    for pidx, p0 in enumerate(tf.pictures):
                        im = p0.decode_rgba()
                        if im.height > im.width * 2:
                            im = im.transpose(Image.Transpose.ROTATE_90)
                        fn = OUT_DIR / f"cand_{n.replace('.','_')}_v{vidx}_{tn.replace('.','_')}_p{pidx}_{p0.width}x{p0.height}.png"
                        bg = Image.new("RGBA", im.size, (32, 36, 48, 255))
                        bg.alpha_composite(im)
                        bg.save(fn)
            except Exception as ex:
                print(f"  Err {n}:{ename}: {ex}")

        # 3. Also inspect ALL SY0001.RTM & SY5000.RTM TIM2 headers & CLUTs for loading screen root cause!
        print("\n=== 3. LOADING SCREEN ROOT CAUSE INSPECTION ===")
        for item in audit:
            if item["name"] in ("SY0001.RTM", "SY5000.RTM"):
                for vidx, v in enumerate(item["variants"]):
                    r0 = by_lba[v["locations"][0][3]]
                    raw_b = read_rec(fb, r0)
                    raw_c = read_rec(fc, r0)
                    pkg_b = arc.PackageArchive.parse(raw_b)
                    pkg_c = arc.PackageArchive.parse(raw_c)
                    for eb, ec in zip(pkg_b.entries, pkg_c.entries):
                        if "loading" in eb.name or "anim_" in eb.name:
                            tf_b = tm2.TIM2File.parse(eb.data)
                            tf_c = tm2.TIM2File.parse(ec.data)
                            p_b = tf_b.pictures[0]
                            print(f"  {item['name']} var[{vidx}] rec={r0['record_index']} grp={r0['group']} patched={v['patched']} {eb.name}: {p_b.width}x{p_b.height} img_type={p_b.img_type} clut_type=0x{p_b.clut_type:x} clut_colors={p_b.clut_colors} gs_tex0=0x{tm2.struct.unpack_from('<Q', p_b.raw_header, 16)[0] if len(p_b.raw_header)>=24 else 0:x}")
                            clut = p_b.decode_clut_rgba()
                            print(f"    Orig CLUT ({len(clut)} colors): {clut[:20]} ...")


if __name__ == "__main__":
    main()
