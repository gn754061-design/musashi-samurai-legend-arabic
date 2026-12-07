#!/usr/bin/env python3
"""
RC7 Comprehensive Character-Name, Terminology, Mixed-Direction UI & Linguistic Polish.

1. Strips all 4 French diacritic-overlay macros ([0xF940][0xF943][0xF2F7]...,
   [0xF940][0xF943][0xF1F9]..., etc.) from all 57 Fermière (فيرميير) and
   Allégée (أليجي) entries so no overlapping French accent renders on Arabic names.
2. Unifies all 'guardian maidens' / 'Maiden of X' / 'Maiden' terminology
   (العذارى الحارسات / العذارى / عذراء -> حارسات السيوف / الحارسات / حارسة)
   across dialogue, encyclopedia, rescue lists, and mission objectives, and
   updates glossary.json.
3. Refines Queen Fermière's legend dialogue (SY1100:0016) and Mew's Sword
   Guardians line (SY1100:0054) to natural literary Arabic.
4. Fixes Pause Menu mixed-direction status strings (SY0001:ct10000:0009 & 0010).
5. Verifies 0 true-ID vertical & 0 true-ID horizontal overflows across all 4,480 strings.
"""
import json, re, sys
from pathlib import Path

sys.path.insert(0, "/work/tools")
import musashi_arabic as ar_mod

ROOT = Path("/work/translations")
INV  = json.loads(Path("/work/reports/RC6_TRUE_CTD_WINDOW_INVENTORY.json").read_text(encoding="utf-8"))["entries"]
CATS = ["system", "menus", "items", "tutorials", "dialogue"]
c2s, _ = ar_mod.build_slot_table()

FRENCH_MACROS = [
    "[0xF940][0xF943][0xF944][0xF945][0xF1F9][0xF940][0xF943][0xF945][0xF945][0xF945]",
    "[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]",
    "[0xF940][0xF943][0xF1F9][0xF940][0xF943][0xF945][0xF945][0xF945]",
    "[0xF940][0xF944][0xF945][0xF1F9]",
]

EXACT_OVERRIDES = {
    # Queen Fermière legend dialogue (w=350, h=92 -> 5 lines easily fit!)
    "Fermi[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]re:\nThen I heard a legend of a\ndistant land, of a hero\nsummoned from another world\nto save its people from doom.":
        "فيرميير:\nثم سمعت بأسطورة من أرض بعيدة،\nتحكي عن بطل استُدعي من عالم آخر\nلإنقاذ أهلها من كارثة.",
    # Mew's Sword Guardians explanation (w=300, h=64, ty=4 -> max 3 lines, <=296px!)
    "Mew:\nBut you need help of guardian\n[0xF950]maidens[0xF941] to release sword power.":
        "ميو:\nستحتاج مساعدة [0xF950]حارسات السيوف[0xF941]\nلتحرير قواها الكامنة.",
    "Musashi:\nMaidens?":
        "موساشي:\nحارسات السيوف؟",
    "Mew:\nMaidens. They watch over the five swords.\nFirst, go see [0xF950]Maiden of Earth[0xF941]. Ask where\nto find [0xF950]Sword of Earth[0xF941].":
        "ميو:\nنعم، هنّ يحرسن السيوف الخمسة.\nاذهب أولاً إلى [0xF950]حارسة الأرض[0xF941]\nلتعرف مكان [0xF950]سيف الأرض[0xF941].",
    "Burrini:\nOh, you're the hero Mycella told\nme about! I'm Burrini, Maiden and\nKeeper of the Sword of Earth.":
        "بوريني:\nأوه، أنت البطل الذي حدثتني عنه\nميسيلا! أنا بوريني،\nحارسة سيف الأرض.",
    "Asadero:\nIt seems Gandrake wants the\nmaidens to help them extract\nmore energy from nebulite.":
        "أساديرو:\nيبدو أن غاندريك يريد\nحارسات السيوف لاستخراج\nمزيد من طاقة النيبولايت.",
    # Pause menu mixed-direction status panel (SY0001.CTD:ct10000.ctd:0009 & 0010)
    "Money: [0xF2F4]%p10mone":
        "المال: %p10mone [0xF2F4]",
    "Lv. %p2lv   Time:  %p3h:%p2m":
        "المستوى: %p2lv   الوقت: %p3h:%p2m",
}

TERM_SUBS = [
    ("العذارى الحارسات", "حارسات السيوف"),
    ("عذراء وحارسة سيف", "حارسة سيف"),
    ("عذراء الأرض", "حارسة الأرض"),
    ("عذراء الماء", "حارسة الماء"),
    ("عذراء النار", "حارسة النار"),
    ("عذراء الريح", "حارسة الريح"),
    ("عذراء السماء", "حارسة السماء"),
    ("عذراء الفراغ", "حارسة الفراغ"),
    ("نظارات العذراء", "نظارات الحارسة"),
    ("العذارى", "حارسات السيوف"),
    ("العذراء", "الحارسة"),
    ("عذارى", "حارسات"),
    ("عذراء", "حارسة"),
]

def measure_ar(ar_txt: str, fsz: int = 16) -> int:
    enc = ar_mod.encode_arabic_text(ar_txt, c2s)
    return (max((ar_mod._measure_encoded_line_px_fast(bl) for bl in enc.split(b"\x0a")), default=0) * fsz) // 16

def main():
    cnt_french = 0
    cnt_term = 0
    cnt_exact = 0
    cnt_ui = 0
    changed_files = set()

    for cat in CATS:
        for p in sorted((ROOT / cat).glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            changed = False
            for sf in d.get("subfiles", []):
                for e in sf.get("entries", []):
                    en = e.get("original", e.get("source", "")) or ""
                    ar = e.get("arabic", "") or ""
                    if not ar or e.get("status") == "untranslatable":
                        continue
                    orig_ar = ar

                    # 1. Exact overrides first
                    if en in EXACT_OVERRIDES:
                        ar = EXACT_OVERRIDES[en]
                        if en in ("Money: [0xF2F4]%p10mone", "Lv. %p2lv   Time:  %p3h:%p2m"):
                            cnt_ui += 1
                        else:
                            cnt_exact += 1

                    # 2. Strip all 4 French accent-overlay macros from Arabic text
                    had_french = False
                    for mac in FRENCH_MACROS:
                        if mac in ar:
                            ar = ar.replace(mac, "")
                            had_french = True
                    if had_french:
                        cnt_french += 1

                    # 3. Unify Maiden/Maidens terminology consistently
                    had_term = False
                    for old_t, new_t in TERM_SUBS:
                        if old_t in ar:
                            ar = ar.replace(old_t, new_t)
                            had_term = True
                    if had_term:
                        cnt_term += 1

                    if ar != orig_ar:
                        e["arabic"] = ar
                        changed = True
            if changed:
                p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
                changed_files.add(p.name)

    # 4. Update glossary.json
    gp = ROOT / "glossary.json"
    if gp.exists():
        gdata = json.loads(gp.read_text(encoding="utf-8"))
        terms = gdata.get("terms", gdata) if isinstance(gdata, dict) else gdata
        if isinstance(terms, list):
            for t in terms:
                if isinstance(t, dict) and "maiden" in str(t.get("en", t.get("english", ""))).lower():
                    if "ar" in t: t["ar"] = t["ar"].replace("العذارى الحارسات", "حارسات السيوف").replace("العذارى", "حارسات السيوف").replace("عذراء", "حارسة")
                    if "arabic" in t: t["arabic"] = t["arabic"].replace("العذارى الحارسات", "حارسات السيوف").replace("العذارى", "حارسات السيوف").replace("عذراء", "حارسة")
        gp.write_text(json.dumps(gdata, ensure_ascii=False, indent=2), encoding="utf-8")

    # 5. Re-verify 0 remaining French macros, 0 remaining العذارى/عذراء, and 0 true-ID vertical/horizontal overflows!
    rem_french = 0
    rem_maiden = 0
    rem_v, rem_h = [], []
    for cat in CATS:
        for p in sorted((ROOT / cat).glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            for sf in d.get("subfiles", []):
                for e in sf.get("entries", []):
                    ar = e.get("arabic", "") or ""
                    if not ar or e.get("status") == "untranslatable":
                        continue
                    if "[0xF943]" in ar or "[0xF945]" in ar or "[0xF2F7]" in ar or "[0xF1F9]" in ar:
                        rem_french += 1
                    if "عذارى" in ar or "عذراء" in ar:
                        rem_maiden += 1
                    meta = INV.get(e["id"])
                    if not meta or meta["h"] == 0 or meta["w"] == 0 or not (meta["style"] & 0x100):
                        continue
                    fsz = meta["fsz"] if 8 <= meta["fsz"] <= 32 else 16
                    n_lines = len(ar.rstrip("\n").split("\n"))
                    ar_h = meta["ty"] + (n_lines - 1) * (fsz + meta["fy"]) + fsz
                    ar_w = measure_ar(ar, fsz)
                    if ar_h > meta["h"]:
                        rem_v.append((e["id"], meta["w"], meta["h"], meta["ty"], n_lines, ar_h, ar))
                    if ar_w > meta["w"] - 4:
                        rem_h.append((e["id"], meta["w"], meta["h"], ar_w, n_lines, ar))

    print(f"RC7 Polish Applied across {len(changed_files)} JSON files:")
    print(f"  French accent macros stripped:   {cnt_french} entries (remaining: {rem_french})")
    print(f"  Terminology unified (حارسات):    {cnt_term} entries (remaining عذراء/عذارى: {rem_maiden})")
    print(f"  Exact literary dialogue updates: {cnt_exact} entries")
    print(f"  Pause-menu mixed-dir UI updates: {cnt_ui} entries")
    print(f"  Remaining TRUE-ID vertical overflows:   {len(rem_v)}")
    for x in rem_v[:10]: print("   V:", x)
    print(f"  Remaining TRUE-ID horizontal overflows: {len(rem_h)}")
    for x in rem_h[:10]: print("   H:", x)

if __name__ == "__main__":
    main()
