#!/usr/bin/env python3
"""
1. Checks schema of translations/menus/G000_SY0001_CTD_e2e560c7.json and searches ALL translations
   + glossary.json for every Sword Skill, Arcana, Location, Mission, and Boss name.
2. Checks BASE_ISO PL0101..PL0147 rec0 vs rec1 sizes/hashes (English vs Japanese).
3. Scans CA* / remaining RTM files for any banner-shaped textures (aspect >= 2 or text names).
"""
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, "/work/tools")
import musashi_archive as arc, musashi_lz84 as lz, musashi_tim2 as tm2

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
MANIFEST = Path("/work/translations/manifest.json")
RAW_AUDIT = Path("/work/research/graphics_audit_raw.json")


def read_rec(f, rec):
    f.seek(rec["abs_lba"] * 0x800)
    b = f.read(rec["sector_count"] * 0x800)
    return lz.decompress_rcf_sectors(b)[: rec["logical_size"]] if rec["is_compressed"] else b[: rec["logical_size"]]


def main():
    # 1. Inspect glossary + all translation JSONs
    g = json.loads(Path("/work/translations/glossary.json").read_text(encoding="utf-8"))
    print("=== GLOSSARY (locations, techniques, skills, bosses) ===")
    for e in g["entries"]:
        if any(k in e.get("category", "").lower() for k in ("loc", "skill", "tech", "arcana", "sword", "boss", "stage", "area", "term", "item", "enemy")) or any(
            t in e["english"].lower() for t in ("mine", "woods", "terroir", "jungle", "temple", "isle", "tower", "maelstrom", "tremor", "blast", "wind", "warrior", "palm", "chain", "banish", "three", "sonic", "infernal", "stream", "fillet", "slice", "celestial", "tiger", "cross", "karmic", "hornet", "kiai", "zanshin", "turbine", "shooting", "refuge", "dervish", "juggle", "falcon", "counter", "decoy")
        ):
            print(f"  [{e.get('category','')}] {e['english']!r} => {e['arabic']!r} (status={e.get('status','')})")

    sy1_doc = json.loads(Path("/work/translations/menus/G000_SY0001_CTD_e2e560c7.json").read_text(encoding="utf-8"))
    print("\nSY0001 doc keys:", list(sy1_doc.keys()))
    # Check where entries/strings live in sy1_doc
    sample_sub = sy1_doc.get("subfiles") or sy1_doc.get("entries")
    if isinstance(sample_sub, list) and sample_sub:
        print("sub[0] keys:", list(sample_sub[0].keys()))

    needles = [
        "Maelstrom", "Tremor Thrust", "Hydro Blast", "Pyro Blast", "Hurlwind", "Whirlwind", "Shadow Warrior",
        "Paralyzing Palm", "Chain Attack", "Banishing Blade", "Three Sixty", "Spinning Slash",
        "Sonic Thrust", "Infernal Strike", "X-Stream", "Fish Fillet", "Slice and Dice",
        "Celestial Strike", "Leaping Tiger", "Double Cross", "Karmic Circle", "Angry Hornet",
        "Kiai", "Zanshin", "Twin Turbine", "Shooting Star", "Inner Refuge", "Whirling Dervish",
        "Juggle", "Diving Falcon", "Counterattack", "Decoy",
        "Whipping Woods", "Roquefort Mine", "Mount Terroir", "Picodon Jungle", "Mourna Temple", "Rampart Isle",
        "Nebulium Tower", "Antheum", "Coming Soon", "Mission"
    ]
    print("\n=== ALL CTD MATCHES FOR SKILLS & LOCATIONS ===")
    idx = json.loads(Path("/work/translations/index.json").read_text(encoding="utf-8"))
    found_map = {}
    for it in idx:
        doc = json.loads((Path("/work/translations") / it["file"]).read_text(encoding="utf-8"))
        # collect strings recursively
        objs = []
        if "subfiles" in doc:
            for sf in doc["subfiles"]:
                objs.extend(sf.get("entries", []))
        elif "entries" in doc:
            objs.extend(doc["entries"])
        for ent in objs:
            en = ent.get("original") or ent.get("english") or ent.get("source") or ent.get("en") or ent.get("text_en") or ""
            ar = ent.get("arabic") or ent.get("translation") or ent.get("ar") or ent.get("text_ar") or ""
            for nd in needles:
                if nd.lower() in en.lower() and len(en) <= 120:
                    found_map.setdefault(nd, set()).add((ent.get("id", it["file"]), en, ar))
    for nd in needles:
        if nd in found_map:
            print(f"  [{nd}]:")
            for fn, en, ar in sorted(found_map[nd])[:6]:
                print(f"    {fn}: {en!r} => {ar!r}")
        else:
            print(f"  [{nd}]: (no short CTD match)")

    # 2. Check remaining CA* and other RTMs for banner aspect ratios or UI keywords
    audit = json.loads(RAW_AUDIT.read_text(encoding="utf-8"))
    print("\n=== SCANNING ALL REMAINING NON-(PL/MP/SY/ME/EF/EN) ARCHIVES FOR BANNERS ===")
    for item in audit:
        n = item["name"]
        if n.upper().startswith(("PL", "MP", "SY", "ME", "EF", "EN")):
            continue
        for v in item["variants"]:
            for e in v["entries"]:
                w, h = e.get("w", 0), e.get("h", 0)
                if w and h and ((max(w, h) >= 256 and min(w, h) <= 128) or any(k in e.get("entry", "").lower() for k in ("title", "name", "logo", "menu", "load", "stage", "mission", "sign", "text"))):
                    print(f"  {n}: {e.get('entry')} {w}x{h} bpp={e.get('bpp')}")

    # 3. Check BASE_ISO PL0101..PL0147 rec0 vs rec1 entry names & sizes
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    print("\n=== BASE_ISO PL0101..PL0147 REC0 VS REC1 SIZES ===")
    with BASE_ISO.open("rb") as fb:
        for num in range(101, 149, 2):
            pname = f"PL0{num}.RTM"
            recs = [r for r in man["all_records"] if r["name"] == pname]
            desc = []
            for r in sorted(recs, key=lambda x: x["record_index"]):
                raw = read_rec(fb, r)
                pkg = arc.PackageArchive.parse(raw)
                es = [(e.name, tm2.TIM2File.parse(e.data).pictures[0].width, tm2.TIM2File.parse(e.data).pictures[0].height, tm2.TIM2File.parse(e.data).pictures[0].img_type) for e in pkg.entries if e.data[:4] == b"TIM2"]
                desc.append(f"rec={r['record_index']}:sha={hashlib.sha1(raw).hexdigest()[:8]}:{es}")
            print(f"  {pname}: " + " | ".join(desc))


if __name__ == "__main__":
    main()
