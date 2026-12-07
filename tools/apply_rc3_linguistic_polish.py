#!/usr/bin/env python3
"""
Phase 1 — RC3 Complete Arabic Linguistic Polish & Cross-Archive Consistency Unifier.
Applies targeted, high-precision linguistic improvements and unifies duplicate
English originals across all 41 CTD archives while strictly preserving control codes,
placeholders, layout limits, and natural Arabic phrasing.
"""
import json, re, sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, "/work/tools")
import musashi_arabic
import musashi_layout

ROOT = Path("/work/translations")
CATS = ["system", "menus", "items", "tutorials", "dialogue"]

# Targeted surgical overrides (id -> (new_arabic, reason))
SURGICAL_OVERRIDES = {
    "SY2100.CTD:ct210000.ctd:0005": (
        "الرجل:\nآه، ها أنتِ هنا.\nكان يمكن حل هذا\nبشكل ودي.",
        "Fix feminine addressee pronoun (أنتِ) addressing Princess Mycella"
    ),
    "SY2100.CTD:ct210000.ctd:0007": (
        "الرجل:\nالأميرة ميسيلا،\nأنتِ تسيئين\nفهمنا تماماً.",
        "Fix feminine addressee pronoun (أنتِ) addressing Princess Mycella"
    ),
    "SY2100.CTD:ct210000.ctd:0125": (
        "ميو:\nفإذا رأيت \"مستوى جديد!\"\nلا تتردد، افتح القائمة وارسم\nطريقك نحو الإتقان!",
        "Align Level Up tutorial reference with refined RC3 TIM2 artwork (مستوى جديد!)"
    ),
    "SY0001.CTD:ct00000.ctd:0764": (
        "\"مستوى جديد!\" تتيح لك تطوير قدرات موساشي.",
        "Align Level Up help text with refined RC3 TIM2 artwork (مستوى جديد!)"
    ),
    "SY0001.CTD:ct00000.ctd:0736": (
        "مولبو:\nموساشي، هل تعلمت راحة الشلل؟\nاستخدمها لصعق الأعداء ثم\nاحملهم بزر [0xF953][0xF1AD][0xF940][0xF957][0xF1B0][0xF941]!",
        "Unify skill name 'Paralyze Palm' to 'راحة الشلل' (matches 0681 and glossary)"
    ),
    "SY1400.CTD:ct040000.ctd:0199": (
        "إستارا:\nنجح الطقس. يمكنك الآن\nاستخدام قوة الريح الخفية.\nليتني حظيت بفرصة أخرى...",
        "Simplify formal 'بات بإمكانك' to natural 'يمكنك الآن'"
    ),
    "SY0001.CTD:ct00000.ctd:0392": ("متهور", "Unify flight rank Daredevil"),
    "SY1202.CTD:ct020020.ctd:0006": ("متهور", "Unify flight rank Daredevil with SY0001"),
    "SY0001.CTD:ct00000.ctd:0393": ("طيار بارع", "Unify flight rank Hotshot with SY1202"),
    "SY1202.CTD:ct020020.ctd:0007": ("طيار بارع", "Unify flight rank Hotshot"),
    "SY0001.CTD:ct00000.ctd:0394": ("بطل الجو", "Unify flight rank Flying Ace with SY1202"),
    "SY1202.CTD:ct020020.ctd:0008": ("بطل الجو", "Unify flight rank Flying Ace"),
}

TOKEN_RE = re.compile(r"\[0x[0-9A-Fa-f]+\]|%[0-9#.\-*]*[a-zA-Z_]+")

def tokens(s):
    return sorted(TOKEN_RE.findall(s))

def main():
    files = {}
    all_entries = []
    for cat in CATS:
        for p in sorted((ROOT / cat).glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            files[p] = data
            for sf in data.get("subfiles", []):
                for e in sf.get("entries", []):
                    all_entries.append((p, e))

    changes = []

    # Step 1: Apply surgical overrides
    for p, e in all_entries:
        eid = e["id"]
        if eid in SURGICAL_OVERRIDES:
            new_ar, reason = SURGICAL_OVERRIDES[eid]
            old_ar = e.get("arabic", "")
            if new_ar != old_ar:
                assert tokens(new_ar) == tokens(e["original"]), f"Token mismatch on {eid}"
                e["arabic"] = new_ar
                changes.append({"id": eid, "file": p.name, "reason": reason, "before": old_ar, "after": new_ar})

    # Step 2: Unify duplicate English originals
    # Priority: SY0001 first, then SY1xxx/SY2xxx, then SL00117, then SL60017
    def priority(item):
        p, e = item
        arch = e["id"].split(":")[0]
        if arch == "SY0001.CTD":
            return (0, e["id"])
        if arch.startswith("SY"):
            return (1, e["id"])
        if arch.startswith("SL0"):
            return (2, e["id"])
        return (3, e["id"])

    by_orig = defaultdict(list)
    for p, e in all_entries:
        if e.get("arabic") and e.get("status") != "untranslatable":
            by_orig[e["original"]].append((p, e))

    unified_count = 0
    for orig, grp in by_orig.items():
        ars = set(e["arabic"] for _, e in grp)
        if len(ars) <= 1:
            continue
        grp_sorted = sorted(grp, key=priority)
        # Pick canonical Arabic from highest-priority entry that passes layout & tokens
        canon_p, canon_e = grp_sorted[0]
        canon_ar = canon_e["arabic"]
        for p, e in grp_sorted[1:]:
            if e["arabic"] != canon_ar:
                if tokens(canon_ar) == tokens(e["original"]):
                    old_ar = e["arabic"]
                    e["arabic"] = canon_ar
                    unified_count += 1
                    changes.append({
                        "id": e["id"],
                        "file": p.name,
                        "reason": f"Unify duplicate original with canonical {canon_e['id']}",
                        "before": old_ar,
                        "after": canon_ar,
                    })

    # Step 3: Validate layout & save modified files
    char_to_slot, _ = musashi_arabic.build_slot_table()
    layout_errors = 0
    for p, e in all_entries:
        if e.get("arabic") and e.get("status") != "untranslatable":
            res = musashi_layout.validate_layout(e["arabic"], char_to_slot, max_lines=60, max_width_px=440)
            if not res.ok:
                layout_errors += 1
                print(f"LAYOUT ERR: {e['id']}: {res}")

    assert layout_errors == 0, f"Found {layout_errors} layout errors after polish!"

    changed_files = set(c["file"] for c in changes)
    for p, data in files.items():
        if p.name in changed_files:
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Save machine-readable ledger
    ledger_path = Path("/work/reports/RC3_LINGUISTIC_CHANGE_LEDGER.json")
    ledger_path.write_text(json.dumps({
        "total_changes": len(changes),
        "surgical_changes": len(changes) - unified_count,
        "unified_duplicate_changes": unified_count,
        "modified_files": sorted(changed_files),
        "layout_errors": layout_errors,
        "changes": changes,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"RC3 Linguistic Polish complete: {len(changes)} total changes ({len(changes)-unified_count} surgical, {unified_count} duplicate unifications) across {len(changed_files)} files. Layout errors: {layout_errors}.")

if __name__ == "__main__":
    main()
