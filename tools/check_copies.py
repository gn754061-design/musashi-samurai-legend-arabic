#!/usr/bin/env python3
import hashlib
import json
import sys

sys.path.insert(0, "/work/tools")
import musashi_archive as arc
import musashi_lz84 as lz

man = json.loads(open("/work/translations/manifest.json").read())
by = {}
for r in man["all_records"]:
    by.setdefault(r["name"], []).append(r)
fb = open("/roms/base/MUSASHI_SLUS-20983.iso", "rb")
fc = open("/work/MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso", "rb")


def get(f, r):
    f.seek(r["abs_lba"] * 0x800)
    b = f.read(r["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: r["logical_size"]] if r["is_compressed"] else b[: r["logical_size"]]


for nm, sub in [
    ("jyouchuu.RTM", "levelup.tm2"),
    ("ME1000.RTM", "gameover.tm2"),
    ("ME5010.RTM", "end.tm2"),
    ("ME6000.RTM", "fight.tm2"),
    ("EF2230.RTM", "check01.tm2"),
    ("MP60017.RTM", "head.tm2"),
    ("MP60018.RTM", "nebu.tm2"),
    ("MP10001.RTM", "st1.tm2"),
    ("MP20001.RTM", "st2.tm2"),
    ("MP30001.RTM", "st3.tm2"),
    ("MP40001.RTM", "st4.tm2"),
    ("MP50001.RTM", "st5.tm2"),
    ("MP60001.RTM", "st6.tm2"),
    ("MP60024.RTM", "st6.tm2"),
    ("MP40001.RTM", "soon.tm2"),
    ("MP40011.RTM", "soon.tm2"),
    ("MP70001.RTM", "fight.tm2"),
    ("MP20013.RTM", "kraken.tm2"),
    ("SY0001.RTM", "loading.tm2"),
    ("SY5000.RTM", "anim_001.tm2"),
]:
    print(f"[{nm}:{sub}] recs={len(by.get(nm, []))}")
    for r in by.get(nm, []):
        pb = [e.data for e in arc.PackageArchive.parse(get(fb, r)).entries if e.name == sub]
        pc = [e.data for e in arc.PackageArchive.parse(get(fc, r)).entries if e.name == sub]
        hb = hashlib.sha1(pb[0]).hexdigest()[:10] if pb else "NONE"
        hc = hashlib.sha1(pc[0]).hexdigest()[:10] if pc else "NONE"
        print(
            f"  r={r['record_index']:2d} {r['group']} m={r['member_id']:4d} "
            f"c={int(r['is_compressed'])} base={hb} curr={hc} patched={hb != hc}"
        )
