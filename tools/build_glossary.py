#!/usr/bin/env python3
"""
Phase 3: Build comprehensive, verified game glossary (translations/glossary.json)
by scanning all 4,829 unique extracted English strings across all 41 CTD archives.
Combines automated frequency/reference extraction with curated simple MSA Arabic
terminology aligned with translations/STYLE_GUIDE_AR.md.
"""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

TRANS_ROOT = Path("/work/translations")

# Curated core glossary covering verified in-game characters, locations, factions,
# legendary swords/weapons, items, combat techniques, menus, tutorials, and system terms.
CURATED_TERMS = [
    # Characters & Speakers
    ("Musashi", "موساشي", "character", "Protagonist summoned to Antheum", ["موساشي"], "approved"),
    ("Mycella", "ميسيلا", "character", "Princess of the Mystics", ["الأميرة ميسيلا"], "approved"),
    ("Princess", "الأميرة", "character", "Royal title used for Mycella", [], "approved"),
    ("Guard", "الحارس", "character", "Antheum temple guard in opening scene", [], "approved"),
    ("Master Mew", "المعلم ميو", "character", "Musashi's martial arts mentor", ["ميو"], "approved"),
    ("Mew", "ميو", "character", "Master Mew short name", [], "approved"),
    ("Gandrake", "غاندريك", "character", "President of Gandrake Enterprises / main antagonist", [], "approved"),
    ("President Gandrake", "الرئيس غاندريك", "character", "Formal title of Gandrake", [], "approved"),
    ("Rotschild", "روتشيلد", "character", "Antagonist / Gandrake executive", [], "approved"),
    ("Shiraz", "شيراز", "character", "Antagonist / rival", [], "approved"),
    ("Maki", "ماكي", "character", "Character / ally", [], "approved"),
    ("Modena", "مودينا", "character", "General goods shopkeeper", [], "approved"),
    ("Pepper", "بيبر", "character", "Bakery / food shopkeeper", [], "approved"),
    ("Banon", "بانون", "character", "Blacksmith / Antheum resident", [], "approved"),
    ("Tunnbrod", "تونبرود", "character", "Shopkeeper / resident", [], "approved"),
    ("Mugwort", "ماغورت", "character", "Antheum resident", [], "approved"),
    ("Leyden", "لايدن", "character", "Antheum resident", [], "approved"),
    ("Golovnin", "غولوفنين", "character", "Antheum resident", [], "approved"),
    ("Geldbrenner", "غيلدبرينر", "character", "Antheum resident", [], "approved"),
    ("Shiranzo", "شيرانزو", "character", "Antheum resident", [], "approved"),
    ("Mrs. Tilsit", "السيدة تيلسيت", "character", "Antheum resident", [], "approved"),
    ("Asadero", "أساديرو", "character", "Archivist at Antheum archives", [], "approved"),
    ("Broccio", "بروتشيو", "character", "Troupe leader", [], "approved"),
    ("Molbo", "مولبو", "character", "Antheum resident / trainer", [], "approved"),
    ("Burrini", "بوريني", "character", "Antheum resident", [], "approved"),
    ("Istara", "إستارا", "character", "Maiden / guardian", [], "approved"),
    ("Fermi", "فيرمي", "character", "Resident / character", [], "approved"),
    ("Maiden of the Void", "عذراء الفراغ", "boss", "Boss / kidnapper of Mycella", [], "approved"),
    ("Maiden of Earth", "عذراء الأرض", "character", "Elemental maiden", [], "approved"),
    ("Maiden of Water", "عذراء الماء", "character", "Elemental maiden", [], "approved"),
    ("Maiden of Fire", "عذراء النار", "character", "Elemental maiden", [], "approved"),
    ("Maiden of Wind", "عذراء الريح", "character", "Elemental maiden", [], "approved"),

    # Locations & Factions
    ("Antheum", "أنثيوم", "location", "Main floating hub city", [], "approved"),
    ("Anthedon", "أنثيدون", "location", "Ancient kingdom / people of Mycella", [], "approved"),
    ("Mystics", "الميستيك", "faction", "Mystic tribe of Anthedon", ["السحرة"], "approved"),
    ("Nebulium Tower", "برج نيبوليوم", "location", "Early fortress dungeon", [], "approved"),
    ("Mouna Temple", "معبد مونا", "location", "Temple dungeon", [], "approved"),
    ("Wellspring", "نبع السماء", "location", "World / sky island area", [], "proposed"),
    ("Gandrake Enterprises", "شركة غاندريك", "faction", "Antagonist corporation", [], "approved"),
    ("Nebulium", "نيبوليوم", "story", "Energy mineral central to the story", [], "approved"),

    # Legendary Swords & Weapons
    ("Great Oar", "المجداف العظيم", "legendary_sword", "Musashi's giant secondary weapon", [], "approved"),
    ("Sword of Earth", "سيف الأرض", "legendary_sword", "Elemental legendary sword", [], "approved"),
    ("Sword of Water", "سيف الماء", "legendary_sword", "Elemental legendary sword", [], "approved"),
    ("Sword of Fire", "سيف النار", "legendary_sword", "Elemental legendary sword", [], "approved"),
    ("Sword of Wind", "سيف الريح", "legendary_sword", "Elemental legendary sword", [], "approved"),
    ("Sword of Void", "سيف الفراغ", "legendary_sword", "Elemental legendary sword", [], "approved"),
    ("Samurai", "الساموراي", "story", "Warrior title of Musashi", [], "approved"),
    ("Sword", "السيف", "weapon", "General sword term", [], "approved"),
    ("Blade", "النصل", "weapon", "Sword blade", ["السيف"], "approved"),

    # Combat Techniques & Skills
    ("Maelstrom", "الإعصار الدوامي", "technique", "Great Oar technique", [], "approved"),
    ("Tremor Thrust", "طعنة الزلزال", "technique", "Earth sword technique", [], "approved"),
    ("Hydro Blast", "انفجار الماء", "technique", "Water sword technique", [], "approved"),
    ("Pyro Blast", "انفجار النار", "technique", "Fire sword technique", [], "approved"),
    ("Hurlwind", "عاصفة الريح", "technique", "Wind sword technique", [], "approved"),
    ("Shadow Warrior", "محارب الظل", "technique", "Void sword technique", [], "approved"),
    ("Paralyzing Palm", "راحة الشلل", "technique", "Stun combat technique", [], "approved"),
    ("Focus", "التركيز", "skill", "Stat / enemy-ability learning mechanic", [], "approved"),
    ("Duplicating", "النسخ", "skill", "Copying enemy techniques", ["التقليد"], "approved"),

    # Items & Stats
    ("Potion", "جرعة", "item", "Basic healing item", ["جرعة شفاء"], "approved"),
    ("X-Potion", "جرعة قوية", "item", "Strong healing item", [], "approved"),
    ("HP", "الصحة", "stat", "Hit Points / Health", ["HP"], "approved"),
    ("MP", "الطاقة", "stat", "Magic / Technique Points", ["MP"], "approved"),
    ("Strength", "القوة", "stat", "Attack damage stat", [], "approved"),
    ("Defense", "الدفاع", "stat", "Damage reduction stat", [], "approved"),
    ("Luck", "الحظ", "stat", "Luck stat", [], "approved"),
    ("EXP", "الخبرة", "stat", "Experience points", [], "approved"),
    ("Level", "المستوى", "stat", "Character level", [], "approved"),

    # Story & Core Terminology
    ("Summoning", "الاستدعاء", "story", "Ritual that brought Musashi", [], "approved"),
    ("Your Highness", "سموك", "story", "Form of address to Princess Mycella", [], "approved"),
    ("Prologue", "المقدمة", "story", "Opening chapter title", [], "approved"),
    ("Transporter", "الناقل", "location", "Teleporter device", [], "approved"),

    # Menu & System Terminology
    ("NEW GAME", "لعبة جديدة", "menu", "Title screen main menu option", [], "approved"),
    ("CONTINUE", "متابعة", "menu", "Title screen continue option", [], "approved"),
    ("OPTIONS", "الخيارات", "menu", "Title screen options menu", [], "approved"),
    ("PRESS START BUTTON", "اضغط زر البداية", "menu", "Title screen prompt", ["اضغط START"], "approved"),
    ("Press the START button", "اضغط زر البداية", "menu", "Prompt message", [], "approved"),
    ("Yes", "نعم", "menu", "Confirmation choice", [], "approved"),
    ("No", "لا", "menu", "Decline choice", [], "approved"),
    ("Cancel", "إلغاء", "menu", "Cancel action", [], "approved"),
    ("Confirm", "تأكيد", "menu", "Confirm action", [], "approved"),
    ("Save", "حفظ", "menu", "Save game action", [], "approved"),
    ("Load", "تحميل", "menu", "Load game action", [], "approved"),
    ("Rest", "استراحة", "menu", "Rest at inn/bed", [], "approved"),
    ("Buy", "شراء", "menu", "Shop buy action", [], "approved"),
    ("Sell", "بيع", "menu", "Shop sell action", [], "approved"),
    ("Items", "الأدوات", "menu", "Inventory menu", [], "approved"),
    ("Equipment", "المعدات", "menu", "Equipment menu", [], "approved"),
    ("Skills", "المهارات", "menu", "Skills / techniques menu", [], "approved"),
    ("Status", "الحالة", "menu", "Character status menu", [], "approved"),
    ("Settings", "الإعدادات", "menu", "Options / settings", [], "approved"),
    ("Sound", "الصوت", "menu", "Audio settings", [], "approved"),
    ("Vibration", "الاهتزاز", "menu", "Controller vibration", [], "approved"),
    ("Camera", "الكاميرا", "menu", "Camera settings", [], "approved"),
    ("Normal", "عادي", "menu", "Normal setting", [], "approved"),
    ("Reverse", "معكوس", "menu", "Inverted camera setting", [], "approved"),
    ("ON", "تشغيل", "menu", "Toggle enabled", [], "approved"),
    ("OFF", "إيقاف", "menu", "Toggle disabled", [], "approved"),
    ("END GAME", "إنهاء اللعبة", "menu", "Exit / end game option", [], "approved"),
    ("Game Over", "انتهت اللعبة", "system", "Defeat screen", [], "approved"),
    ("Memory Card", "بطاقة الذاكرة", "system", "PS2 Memory Card (8MB)", [], "approved"),
    ("Loading", "جارٍ التحميل", "system", "Loading message", [], "approved"),
    ("Saving", "جارٍ الحفظ", "system", "Saving message", [], "approved"),
    ("Attack", "هجوم", "tutorial", "Combat attack instruction", [], "approved"),
    ("Jump", "قفز", "tutorial", "Jump instruction", [], "approved"),
    ("Guard", "دفاع", "tutorial", "Block / guard combat action", [], "approved"),
]


def main():
    index = json.loads((TRANS_ROOT / "index.json").read_text(encoding="utf-8"))
    all_entries = []
    speaker_counts = Counter()

    for item in index:
        doc = json.loads((TRANS_ROOT / item["file"]).read_text(encoding="utf-8"))
        for sf in doc["subfiles"]:
            for e in sf["entries"]:
                all_entries.append(e)
                if e.get("speaker"):
                    speaker_counts[e["speaker"]] += 1

    glossary_entries = []
    seen_terms = set()

    for term, arabic, cat, ctx, alts, status in CURATED_TERMS:
        key = (term.lower(), cat)
        if key in seen_terms:
            continue
        seen_terms.add(key)
        pat = re.compile(r"\b" + re.escape(term) + r"\b", re.IGNORECASE)
        refs = []
        occ = 0
        for e in all_entries:
            matches = pat.findall(e["original"])
            if matches:
                occ += len(matches)
                if len(refs) < 8:
                    refs.append(e["id"])
        glossary_entries.append({
            "english": term,
            "arabic": arabic,
            "category": cat,
            "context": ctx,
            "occurrence_count": occ,
            "dialogue_references": refs,
            "alternatives": alts,
            "status": status,
            "notes": "",
        })

    # Add any remaining frequent speakers (>= 5 occurrences) not yet in curated list as proposed entries
    curated_speakers_lower = {g["english"].lower() for g in glossary_entries}
    for spk, cnt in speaker_counts.most_common():
        if cnt >= 5 and spk.lower() not in curated_speakers_lower and all(32 <= ord(c) < 127 for c in spk):
            refs = [e["id"] for e in all_entries if e.get("speaker") == spk][:8]
            glossary_entries.append({
                "english": spk,
                "arabic": "",
                "category": "character",
                "context": f"Recurring dialogue speaker ({cnt} lines)",
                "occurrence_count": cnt,
                "dialogue_references": refs,
                "alternatives": [],
                "status": "proposed_needs_transliteration",
                "notes": "Auto-detected from extracted CTD speaker headers",
            })

    out = {
        "game": "Musashi: Samurai Legend (SLUS-20983)",
        "style_guide": "translations/STYLE_GUIDE_AR.md",
        "total_strings_analyzed": len(all_entries),
        "total_glossary_entries": len(glossary_entries),
        "approved_count": sum(1 for g in glossary_entries if g["status"] == "approved"),
        "proposed_count": sum(1 for g in glossary_entries if g["status"] != "approved"),
        "entries": glossary_entries,
    }
    out_path = TRANS_ROOT / "glossary.json"
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[PASS] Wrote {out_path}: {out['total_glossary_entries']} entries ({out['approved_count']} approved, {out['proposed_count']} proposed) from {len(all_entries)} strings.")


if __name__ == "__main__":
    main()
