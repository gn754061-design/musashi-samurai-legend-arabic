#!/usr/bin/env python3
"""
Exhaustive Graphics Audit across all CRcf records in Musashi: Samurai Legend (SLUS-20983).
Compares retail BASE_ISO vs current EXPERIMENTAL_ISO, inspects every .RTM / .TM2 / .VTM archive,
and lists all unpatched / non-localized textures and multi-copy discrepancies.
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_archive as arc
import musashi_lz84 as lz
import musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CUR_ISO = Path("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso")
MANIFEST = Path("/work/translations/manifest.json")
OUT_JSON = Path("/work/research/graphics_audit_raw.json")
PREVIEW_DIR = Path("/work/research/audit_previews")


def read_record(iso_f, rec):
    iso_f.seek(rec["abs_lba"] * 0x800)
    blob = iso_f.read(rec["sector_count"] * 0x800)
    if rec["is_compressed"]:
        return lz.decompress_rcf_sectors(blob)[: rec["logical_size"]]
    return blob[: rec["logical_size"]]


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

    rtms = [r for r in man["all_records"] if r["name"].upper().endswith((".RTM", ".TM2"))]
    by_name = {}
    for r in rtms:
        by_name.setdefault(r["name"], []).append(r)

    summary = []
    with BASE_ISO.open("rb") as f_base, CUR_ISO.open("rb") as f_cur:
        for name in sorted(by_name):
            recs = by_name[name]
            variants = {}
            for r in recs:
                raw_b = read_record(f_base, r)
                raw_c = read_record(f_cur, r)
                hb = hashlib.sha1(raw_b).hexdigest()
                hc = hashlib.sha1(raw_c).hexdigest()
                patched = (hb != hc)
                key = (hb, patched)
                if key not in variants:
                    # Inspect entries inside RTM or raw TM2
                    tm2_infos = []
                    if raw_c[:4] == b"TIM2":
                        tf = tm2.TIM2File.parse(raw_c)
                        for idx, p in enumerate(tf.pictures):
                            tm2_infos.append({
                                "tm2_name": name,
                                "w": p.width,
                                "h": p.height,
                                "bpp": {4: 4, 5: 8, 3: 32, 2: 24, 1: 16}.get(p.img_type, p.img_type),
                                "clut_colors": p.clut_colors,
                            })
                    else:
                        try:
                            pkg = arc.PackageArchive.parse(raw_c)
                            for e in pkg.entries:
                                info = {"entry": e.name, "size": len(e.data)}
                                if e.data[:4] == b"TIM2":
                                    tf = tm2.TIM2File.parse(e.data)
                                    p0 = tf.pictures[0]
                                    info.update({
                                        "w": p0.width,
                                        "h": p0.height,
                                        "bpp": {4: 4, 5: 8, 3: 32, 2: 24, 1: 16}.get(p0.img_type, p0.img_type),
                                        "clut_colors": p0.clut_colors,
                                    })
                                tm2_infos.append(info)
                        except Exception as ex:
                            tm2_infos.append({"parse_err": str(ex)})
                    variants[key] = {
                        "orig_sha1": hb[:12],
                        "cur_sha1": hc[:12],
                        "patched": patched,
                        "sample_rec": {
                            "group": r["group"],
                            "member_id": r["member_id"],
                            "record_index": r["record_index"],
                            "abs_lba": r["abs_lba"],
                            "sector_count": r["sector_count"],
                            "is_compressed": r["is_compressed"],
                            "logical_size": r["logical_size"],
                        },
                        "entries": tm2_infos,
                        "locations": [],
                    }
                variants[key]["locations"].append((r["group"], r["member_id"], r["record_index"], r["abs_lba"]))
            summary.append({"name": name, "variants": list(variants.values())})

    OUT_JSON.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Audited {len(by_name)} unique RTM/TM2 filenames ({len(rtms)} total records). Wrote {OUT_JSON}")

    # Print concise report of unpatched / partial PL*, MP*, SY*, ME*, EF*, EN* files that contain suspicious banner dimensions or partial copies
    print("\n=== PATCHED VS UNPATCHED SUMMARY FOR ARCHIVES WITH TEXTURE ENTRIES ===")
    for item in summary:
        n = item["name"]
        vs = item["variants"]
        # Check if any variant has banner-like dimensions or if mixed patched/unpatched
        any_patched = any(v["patched"] for v in vs)
        all_patched = all(v["patched"] for v in vs)
        banner_hits = []
        for v in vs:
            for e in v["entries"]:
                w, h = e.get("w", 0), e.get("h", 0)
                ename = e.get("entry", e.get("tm2_name", ""))
                # Banner textures or UI/title textures
                if (w in (64, 96, 128, 256, 384, 512) and h in (32, 64, 96, 128, 256, 384, 512)) or any(
                    k in ename.lower() for k in ("load", "title", "menu", "end", "win", "lose", "fight", "level", "check", "arcana", "mine", "tower", "mael", "tremor")
                ):
                    banner_hits.append(f"{ename}({w}x{h}@{e.get('bpp')}b)")
        if n.upper().startswith(("PL", "MP", "SY", "ME", "EF", "EN", "JY")) or any_patched:
            status = "ALL_PATCHED" if all_patched else ("PARTIAL_PATCH" if any_patched else "UNPATCHED")
            if status != "ALL_PATCHED" or n.upper().startswith(("PL", "MP", "SY", "ME", "JY")):
                locs_desc = [(len(v["locations"]), v["patched"], v["sample_rec"]["group"], v["sample_rec"]["record_index"], [e.get("entry", "") for e in v["entries"]][:6]) for v in vs]
                print(f"  {n:15s} [{status:13s}] variants={len(vs)}: {locs_desc}")


if __name__ == "__main__":
    main()
