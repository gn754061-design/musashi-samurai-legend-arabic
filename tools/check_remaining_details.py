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
RAW_AUDIT = Path("/work/research/graphics_audit_raw.json")
OUT_DIR = Path("/work/research/step1_details")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def find_subfile(f, rec, sub_name):
    raw = read_rec(f, rec)
    pkg = arc.PackageArchive.parse(raw)
    for e in pkg.entries:
        if e.name == sub_name:
            return tm2.TIM2File.parse(e.data).pictures[0]
    return None


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_name = {}
    for r in man["all_records"]:
        by_name.setdefault(r["name"], []).append(r)

    with BASE_ISO.open("rb") as fb, CURR_ISO.open("rb") as fc:
        stage_targets = [
            ("MP10001.RTM", "st1.tm2"),
            ("MP20001.RTM", "st2.tm2"),
            ("MP30001.RTM", "st3.tm2"),
            ("MP40001.RTM", "st4.tm2"),
            ("MP50001.RTM", "st5.tm2"),
            ("MP60001.RTM", "st6.tm2"),
            ("MP60024.RTM", "st6.tm2"),
            ("SY5000.RTM", "anim_001.tm2"),
            ("SY5000.RTM", "anim_002.tm2"),
            ("SY5000.RTM", "anim_003.tm2"),
            ("SY0001.RTM", "loading.tm2"),
            ("MP40001.RTM", "soon.tm2"),
            ("MP70001.RTM", "fight.tm2"),
            ("MP70001.RTM", "win.tm2"),
            ("MP70001.RTM", "lose.tm2"),
            ("ME2000.RTM", "menu00.tm2"),
            ("PL0011.RTM", "arcana_ti.tm2"),
            ("PL0006.RTM", "arcana_kai.tm2"),
        ]
        print("=== TARGET CLUTS & DIMENSIONS ===")
        for arch_name, sub_name in stage_targets:
            recs = by_name[arch_name]
            for idx, r in enumerate(recs):
                pic = find_subfile(fb, r, sub_name)
                if pic is None:
                    continue
                clut = pic.decode_clut_rgba()
                bpp = {4: 4, 5: 8, 3: 32, 2: 24, 1: 16}.get(pic.img_type, pic.img_type)
                print(
                    f"  {arch_name} (rec={r['record_index']} grp={r['group']} m={r['member_id']}) {sub_name}: "
                    f"{pic.width}x{pic.height} bpp={bpp} clut_colors={len(clut)}"
                )
                if len(clut) <= 16:
                    print(f"    CLUT[{len(clut)}]: {clut}")
                else:
                    nz = [(i, c) for i, c in enumerate(clut) if c[3] > 0]
                    print(f"    CLUT[{len(clut)}]: non-zero alpha={len(nz)}, first5={nz[:5]}, last5={nz[-5:]}")
                break

        print("\n=== RECORD-BY-RECORD BASE vs CURR HASHES ===")
        check_archives = [
            ("PL0006.RTM", "arcana_kai.tm2"),
            ("PL0011.RTM", "arcana_ti.tm2"),
            ("PL0012.RTM", "arcana_mizu.tm2"),
            ("PL0013.RTM", "arcana_hi.tm2"),
            ("PL0014.RTM", "arcana_kaze.tm2"),
            ("PL0015.RTM", "arcana_sora.tm2"),
            ("PL0107.RTM", "kaiten1.tm2"),
            ("MP10004.RTM", "tower.tm2"),
            ("EN0112.RTM", "vaporoid.tm2"),
            ("MP20013.RTM", "kraken.tm2"),
            ("SY0001.RTM", "loading.tm2"),
            ("SY0001.RTM", "menu00.tm2"),
            ("ME2000.RTM", "menu00.tm2"),
            ("JY0001.RTM", "jyouchuu.tm2"),
        ]
        for arch_name, sub_name in check_archives:
            if arch_name not in by_name:
                continue
            print(f"  [{arch_name}:{sub_name}] total recs={len(by_name[arch_name])}")
            for r in by_name[arch_name]:
                pb = find_subfile(fb, r, sub_name)
                pc = find_subfile(fc, r, sub_name)
                if pb is None:
                    print(f"    rec={r['record_index']} grp={r['group']} m={r['member_id']} NOT FOUND")
                    continue
                hb = hashlib.sha1(pb.img_data + pb.clut_data).hexdigest()[:12]
                hc = hashlib.sha1(pc.img_data + pc.clut_data).hexdigest()[:12]
                status = "UNCHANGED" if hb == hc else "PATCHED"
                print(
                    f"    rec={r['record_index']:2d} grp={r['group']} m={r['member_id']:3d} "
                    f"{pb.width}x{pb.height} base={hb} curr={hc} [{status}]"
                )

        # Also check how many copies of each PL0101..PL0147 exist in manifest and their base/curr hashes
        print("\n=== ALL PL0101..PL0147 RECORD SUMMARY ===")
        for num in range(101, 149, 2):
            pname = f"PL0{num}.RTM"
            recs = by_name.get(pname, [])
            # check subfiles
            for r in recs:
                rawb = read_rec(fb, r)
                pkgb = arc.PackageArchive.parse(rawb)
                tm2names = [e.name for e in pkgb.entries if e.name.endswith(".tm2") and "cutin" not in e.name]
                if not tm2names:
                    tm2names = [e.name for e in pkgb.entries if e.name.endswith(".tm2")]
                for sname in tm2names[:1]:
                    pb = find_subfile(fb, r, sname)
                    pc = find_subfile(fc, r, sname)
                    hb = hashlib.sha1(pb.img_data + pb.clut_data).hexdigest()[:10]
                    hc = hashlib.sha1(pc.img_data + pc.clut_data).hexdigest()[:10]
                    print(f"  {pname}:{sname} rec={r['record_index']} grp={r['group']} m={r['member_id']} {pb.width}x{pb.height} base={hb} curr={hc} patched={hb!=hc}")

        # 3. Export visual sheet
        sheet_items = []
        for r in by_name["SY0001.RTM"]:
            for sname in ("loading.tm2", "menu00.tm2"):
                pb = find_subfile(fb, r, sname)
                pc = find_subfile(fc, r, sname)
                if pb:
                    sheet_items.append((f"SY0001 r={r['record_index']} BASE {sname}", pb.decode_rgba()))
                    sheet_items.append((f"SY0001 r={r['record_index']} CURR {sname}", pc.decode_rgba()))
        for sname in ("menu00.tm2",):
            r = by_name["ME2000.RTM"][0]
            pc = find_subfile(fc, r, sname)
            if pc:
                sheet_items.append((f"ME2000 CURR {sname}", pc.decode_rgba()))
        for sname in ("fight.tm2", "win.tm2", "lose.tm2"):
            r = by_name["MP70001.RTM"][0]
            pc = find_subfile(fc, r, sname)
            if pc:
                sheet_items.append((f"MP70001 CURR {sname}", pc.decode_rgba().rotate(90, expand=True)))
        for arch_name in ("MP40001.RTM", "SY4900.RTM"):
            r = by_name[arch_name][0]
            pc = find_subfile(fc, r, "soon.tm2")
            if pc:
                sheet_items.append((f"{arch_name} soon.tm2", pc.decode_rgba().rotate(90, expand=True)))
        for arch_name in ("SY4000.RTM", "SY4001.RTM", "SY4002.RTM", "SY4003.RTM", "SY4007.RTM", "SY4010.RTM"):
            if arch_name not in by_name:
                continue
            r = by_name[arch_name][0]
            raw = read_rec(fc, r)
            pkg = arc.PackageArchive.parse(raw)
            for e in pkg.entries:
                if e.name.endswith(".tm2"):
                    p = tm2.TIM2File.parse(e.data).pictures[0]
                    sheet_items.append((f"{arch_name}:{e.name} ({p.width}x{p.height})", p.decode_rgba()))

        # Export PL0006 r=0/r=1/r=2/r=24 vs CURR
        for idx, r in enumerate(by_name["PL0006.RTM"]):
            pb = find_subfile(fb, r, "arcana_kai.tm2")
            pc = find_subfile(fc, r, "arcana_kai.tm2")
            if idx < 4 or idx == len(by_name["PL0006.RTM"]) - 1:
                sheet_items.append((f"PL0006 r={r['record_index']} BASE", pb.decode_rgba().rotate(90, expand=True)))
                sheet_items.append((f"PL0006 r={r['record_index']} CURR", pc.decode_rgba().rotate(90, expand=True)))
        # Export PL0107 r=0/r=1 BASE
        for r in by_name["PL0107.RTM"]:
            pb = find_subfile(fb, r, "kaiten1.tm2")
            sheet_items.append((f"PL0107 r={r['record_index']} BASE", pb.decode_rgba().rotate(90, expand=True)))

        cols = 2
        cell_w, cell_h = 540, 290
        rows = (len(sheet_items) + cols - 1) // cols
        canvas = Image.new("RGBA", (cols * cell_w, rows * cell_h), (28, 34, 42, 255))
        draw = ImageDraw.Draw(canvas)
        for i, (label, img) in enumerate(sheet_items):
            cx = (i % cols) * cell_w
            cy = (i // cols) * cell_h
            thumb = img.copy()
            thumb.thumbnail((cell_w - 20, cell_h - 32), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", (thumb.width, thumb.height), (20, 20, 24, 255))
            bg.alpha_composite(thumb)
            canvas.paste(bg, (cx + 10, cy + 24))
            draw.text((cx + 10, cy + 5), label, fill=(240, 240, 120, 255))
        canvas.save(OUT_DIR / "misc_unpatched_and_missions.png")
        print(f"\nSaved visual sheet: {OUT_DIR / 'misc_unpatched_and_missions.png'} ({len(sheet_items)} panels)")

    # 4. Scan ALL EN* in graphics_audit_raw.json for banner sizes
    audit = json.loads(RAW_AUDIT.read_text(encoding="utf-8"))
    print("\n=== ALL EN* BANNERS IN GRAPHICS_AUDIT_RAW.JSON ===")
    for item in audit:
        if not item["name"].upper().startswith("EN"):
            continue
        for v in item["variants"]:
            for e in v["entries"]:
                w, h = e.get("w", 0), e.get("h", 0)
                if (w, h) in ((64, 384), (384, 64), (128, 256), (256, 128), (128, 512), (512, 128), (256, 256)):
                    print(
                        f"  {item['name']} ({len(v['locations'])}x) {e.get('entry', e.get('tm2_name', ''))} {w}x{h} "
                        f"bpp={e.get('bpp')} patched={v['patched']} orig={v['orig_sha1']}"
                    )

    # 5. Check CTD strings in SY0001.CTD and all index files for skills 1035..1060 & locations
    print("\n=== SY0001.CTD SKILL, LOCATION & MISSION STRINGS ===")
    sy1_doc = json.loads(Path("/work/translations/menus/G000_SY0001_CTD_e2e560c7.json").read_text(encoding="utf-8"))
    for sf in sy1_doc.get("subfiles", []):
        for ent in sf.get("entries", []):
            eid = str(ent.get("id", ""))
            en = ent.get("english") or ent.get("original") or ""
            ar = ent.get("arabic") or ""
            if any(
                k in eid
                for k in [f"{n:04d}" for n in list(range(410, 425)) + list(range(605, 635)) + list(range(1033, 1065))]
            ) or any(t in en.lower() for t in ("whipping", "mourna", "mouna", "coming soon", "roquefort", "terroir", "picodon", "rampart")):
                print(f"  {eid}: {en!r} => {ar!r}")


if __name__ == "__main__":
    main()
