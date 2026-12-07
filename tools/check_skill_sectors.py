#!/usr/bin/env python3
import json, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, "/work/tools")
import musashi_archive as arc, musashi_lz84 as lz, musashi_tim2 as tm2
import localize_v1_graphics_fix as mod

man = json.loads(Path("/work/translations/manifest.json").read_text())
by = {}
for r in man["all_records"]: by.setdefault(r["name"], []).append(r)

with open("/roms/base/MUSASHI_SLUS-20983.iso", "rb") as fb:
    for rtm_name, sub_name, en_name, ar_name in mod.SKILL_BANNERS:
        recs = by[rtm_name]
        sc_list = [(r["record_index"], r["sector_count"], r["is_compressed"]) for r in recs]
        r_ref = recs[-1]
        raw = mod.read_rec(fb, r_ref)
        pkg = arc.PackageArchive.parse(raw)
        for e in pkg.entries:
            if e.name == sub_name:
                tf = tm2.TIM2File.parse(e.data)
                p0 = tf.pictures[0]
                im = mod.render_skill_glow_512x128(ar_name, (250, 78, 1), (250, 78, 1), (255, 255, 255), 78).transpose(Image.Transpose.ROTATE_270)
                mod.premul_quantize(p0, im)
                e.data = tf.serialize()
        new_raw = pkg.serialize(pad_to_orig=True)
        comp = lz.compress_rcf_sectors(new_raw)
        cs = len(comp) // 0x800
        min_sc = min(r["sector_count"] for r in recs)
        flag = "OVERFLOW" if cs > min_sc else "OK"
        print(f"{rtm_name:10s} recs={sc_list} needed={cs:2d}s ({flag})  '{ar_name}'")
