#!/usr/bin/env python3
"""
Checks:
1. All non-(PL,MP,SY,ME,EF,EN) RTM/TM2 filenames in graphics_audit_raw.json
2. BASE_ISO contents of PL0101..PL0147 rec 0 vs rec 1 + PL0006, PL0011..PL0015 all copies + SY0001 + ME2000 + MP70001
3. All translation strings & glossary entries for Sword Skills and Locations.
"""
import json, sys, hashlib
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, "/work/tools")
import musashi_archive as arc, musashi_lz84 as lz, musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
MANIFEST = Path("/work/translations/manifest.json")
RAW_AUDIT = Path("/work/research/graphics_audit_raw.json")
OUT_SHEET = Path("/work/research/contact_sheets/base_pl_rec0_vs_rec1.png")


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def main():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    audit = json.loads(RAW_AUDIT.read_text(encoding="utf-8"))

    # 1. Other prefixes besides PL, MP, SY, ME, EF, EN
    others = [x["name"] for x in audit if not x["name"].upper().startswith(("PL", "MP", "SY", "ME", "EF", "EN"))]
    print("Other RTM/TM2 names:", len(others), others[:50])

    # 2. Check ALL PL*, MP70001, SY0001, ME2000, MP0..6 stage/boss banners in BASE_ISO
    print("\n=== ALL SY0001, SY5000, ME2000, MP70001, MP10004, PL0* RECORDS IN MANIFEST ===")
    for prefix in ("SY0001", "SY5000", "ME2000", "ME6000", "ME1000", "ME5010", "MP70001", "MP10004", "PL0006", "PL0011", "PL0101", "PL0107"):
        recs = [r for r in man["all_records"] if r["name"].startswith(prefix)]
        print(f"  {prefix}: {len(recs)} recs -> {[(r['group'], r['member_id'], r['record_index'], r['abs_lba'], r['sector_count']) for r in recs]}")

    # 3. Export BASE_ISO rec0 vs rec1 of PL0101, PL0103, PL0105, PL0107, PL0125, PL0127, PL0133, PL0143, PL0145 + PL0006 + PL0011
    with BASE_ISO.open("rb") as fb:
        pairs = []
        for pname in ["PL0006.RTM", "PL0011.RTM", "PL0101.RTM", "PL0103.RTM", "PL0105.RTM", "PL0107.RTM", "PL0125.RTM", "PL0127.RTM", "PL0133.RTM", "PL0143.RTM", "PL0145.RTM"]:
            recs = [r for r in man["all_records"] if r["name"] == pname]
            seen = set()
            for r in recs:
                raw = read_rec(fb, r)
                h = hashlib.sha1(raw).hexdigest()[:10]
                if h in seen:
                    continue
                seen.add(h)
                pkg = arc.PackageArchive.parse(raw)
                for e in pkg.entries:
                    if e.data[:4] == b"TIM2" and ("arcana" in e.name or pname.startswith("PL01")):
                        im = tm2.TIM2File.parse(e.data).pictures[0].decode_rgba()
                        if im.height > im.width * 2:
                            im = im.transpose(Image.Transpose.ROTATE_90)
                        pairs.append((f"{pname} g={r['group']} m={r['member_id']} rec={r['record_index']} sha={h} {e.name}", im))
        canvas = Image.new("RGB", (2 * 520, ((len(pairs) + 1) // 2) * 145), (24, 28, 36))
        d = ImageDraw.Draw(canvas)
        for i, (lbl, im) in enumerate(pairs):
            rr, cc = divmod(i, 2)
            x0, y0 = cc * 520, rr * 145
            d.text((x0 + 4, y0 + 2), lbl, fill=(220, 235, 255))
            im.thumbnail((510, 120))
            bg = Image.new("RGBA", im.size, (32, 36, 48, 255))
            bg.alpha_composite(im)
            canvas.paste(bg.convert("RGB"), (x0 + 4, y0 + 18))
        canvas.save(OUT_SHEET)
        print("Wrote", OUT_SHEET)

    # 4. Inspect SY0001.json & glossary.json for Skill & Location names
    g = json.loads(Path("/work/translations/glossary.json").read_text(encoding="utf-8"))
    print("\n=== GLOSSARY ENTRIES ===")
    for e in g.get("entries", []):
        en = e.get("en", "") or e.get("term", "") or e.get("source", "")
        ar = e.get("ar", "") or e.get("translation", "")
        cat = e.get("category", "")
        if any(k in (en + cat).lower() for k in ("skill", "tech", "arcana", "loc", "mine", "tower", "wood", "temple", "jungle", "isle", "maelstrom", "tremor", "thrust", "hornet", "strike", "blade", "zanshin", "kiai", "juggle", "decoy", "counter", "turbine", "dervish", "falcon", "palm", "blast", "warrior", "whirl")):
            print(f"  [{cat}] {en!r} -> {ar!r}")

    print("\n=== SY0001 / MENU / ITEM CTD STRINGS ===")
    idx = json.loads(Path("/work/translations/index.json").read_text(encoding="utf-8"))
    for it in idx:
        doc = json.loads((Path("/work/translations") / it["file"]).read_text(encoding="utf-8"))
        for ent in doc.get("entries", []):
            en = ent.get("en", "")
            ar = ent.get("ar", "")
            for needle in ["Tremor Thrust", "Maelstrom", "Hydro Blast", "Pyro Blast", "Whirlwind", "Hurlwind", "Shadow Warrior",
                           "Paralyzing Palm", "Chain Attack", "Banishing Blade", "Spinning Slash", "Sonic Thrust", "Infernal Strike",
                           "X-Stream", "Fish Fillet", "Slice and Dice", "Celestial Strike", "Leaping Tiger", "Double Cross",
                           "Karmic Circle", "Angry Hornet", "Kiai", "Zanshin", "Twin Turbine", "Shooting Star", "Inner Refuge",
                           "Whirling Dervish", "Juggle", "Diving Falcon", "Counterattack", "Decoy",
                           "Whipping Woods", "Roquefort Mine", "Mount Terroir", "Picodon Jungle", "Mourna Temple", "Rampart Isle", "Antheum", "Nebulium"]:
                if needle.lower() in en.lower() and len(en) < 120:
                    print(f"  {it['file']}: {en!r} => {ar!r}")


if __name__ == "__main__":
    main()
