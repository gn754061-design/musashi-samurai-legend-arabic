#!/usr/bin/env python3
"""
1. Builds compact labeled contact sheets of all exported candidate textures and partial variants
   so every single texture can be visually inspected quickly.
2. Searches all translation JSONs + glossary.json for Roquefort Mine, Tremor Thrust, Maelstrom,
   and all Sword Skills / Locations / UI strings.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw

CDIR = Path("/work/research/candidate_banners")
SHEET_DIR = Path("/work/research/contact_sheets")


def make_sheets(paths, prefix, cols=3, cell_w=420, cell_h=110, per_sheet=24):
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    paths = sorted(paths)
    out_files = []
    for sidx in range(0, len(paths), per_sheet):
        chunk = paths[sidx : sidx + per_sheet]
        rows = (len(chunk) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (24, 28, 36))
        d = ImageDraw.Draw(canvas)
        for i, p in enumerate(chunk):
            r, c = divmod(i, cols)
            x0, y0 = c * cell_w, r * cell_h
            d.rectangle([x0, y0, x0 + cell_w - 2, y0 + cell_h - 2], outline=(60, 70, 90))
            d.text((x0 + 4, y0 + 2), p.name[:55], fill=(210, 230, 255))
            im = Image.open(p).convert("RGB")
            im.thumbnail((cell_w - 10, cell_h - 22))
            canvas.paste(im, (x0 + 4, y0 + 18))
        out = SHEET_DIR / f"{prefix}_{sidx // per_sheet:02d}.png"
        canvas.save(out)
        out_files.append(str(out))
    return out_files


def main():
    partials = list(CDIR.glob("partial_*.png"))
    cands = [p for p in CDIR.glob("cand_*.png")]
    # Filter cands by archive prefix for focused inspection
    mp_cands = [p for p in cands if p.name.startswith("cand_MP")]
    pl_cands = [p for p in cands if p.name.startswith("cand_PL")]
    sy_me_cands = [p for p in cands if p.name.startswith(("cand_SY", "cand_ME", "cand_EF"))]

    print("Partials:", len(partials), make_sheets(partials, "partials", cols=2, cell_w=540, cell_h=150, per_sheet=20))
    print("MP cands:", len(mp_cands), make_sheets(mp_cands, "mp_cands", cols=3, cell_w=420, cell_h=120, per_sheet=24))
    print("PL cands:", len(pl_cands), make_sheets(pl_cands, "pl_cands", cols=3, cell_w=420, cell_h=120, per_sheet=24))
    print("SY/ME/EF:", len(sy_me_cands), make_sheets(sy_me_cands, "syme_cands", cols=3, cell_w=420, cell_h=120, per_sheet=24))

    # Search glossary & translations for skill & location terms
    print("\n=== GLOSSARY & CTD LOOKUP FOR SKILLS AND LOCATIONS ===")
    tr_dir = Path("/work/translations")
    terms = ["Roquefort", "Tremor Thrust", "Maelstrom", "Antheum", "Mine", "Gorger", "Forest", "Jungle", "Volcano", "Tower", "Sword", "Arcana"]
    hits = {}
    for jf in sorted(tr_dir.glob("*.json")):
        if jf.name in ("manifest.json", "index.json"):
            continue
        data = json.loads(jf.read_text(encoding="utf-8"))
        if jf.name == "glossary.json":
            print("glossary keys:", list(data.keys()) if isinstance(data, dict) else len(data))
            continue
        entries = data.get("entries", []) if isinstance(data, dict) else []
        for e in entries:
            en = e.get("text_en", "") or e.get("en", "")
            ar = e.get("text_ar", "") or e.get("ar", "")
            for t in terms:
                if t.lower() in en.lower() and len(en) < 80:
                    hits.setdefault(t, set()).add((jf.name, en, ar))
    for t in terms:
        print(f"\n[{t}]:")
        for fn, en, ar in sorted(hits.get(t, []))[:12]:
            print(f"  {fn}: {en!r} -> {ar!r}")


if __name__ == "__main__":
    main()
