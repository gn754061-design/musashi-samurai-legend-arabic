#!/usr/bin/env python3
"""
RC6 True-ID Native CTextWnd Dialogue Layout Fix.

Uses the exact @CTD +0x10 string_id mapping (fixing 1,485 shifted metadata entries
from RC4/RC5) and the exact native PS2 CTextWnd vertical formula:
    rendered_h = text_offset_y (+0x2A) + (n_lines - 1) * (font_size + font_space_y) + font_size <= h
and horizontal width limit:
    max_line_px <= w - 4

Resolves all 5 unique vertical overflows (8 copies), all 46 unique horizontal
overflows (88 copies), and tightens Balo's SY1000.CTD:ct210010.ctd:0037 with
generous horizontal margin inside w=150, h=58.
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, "/work/tools")
import musashi_arabic, musashi_layout

ROOT = Path("/work/translations")
INV = json.loads(Path("/work/reports/RC6_TRUE_CTD_WINDOW_INVENTORY.json").read_text(encoding="utf-8"))["entries"]
CATS = ["system", "menus", "items", "tutorials", "dialogue"]
c2s, _ = musashi_arabic.build_slot_table()
TOKEN_RE = re.compile(r"\[0x[0-9A-Fa-f]+\]|%[0-9#.\-*]*[a-zA-Z_]+")

def tokens(s):
    return sorted(t for t in TOKEN_RE.findall(s) if t != "[0x8140]")

def measure_ar(ar, fsz=16):
    enc = musashi_arabic.encode_arabic_text(ar, c2s)
    return (max((musashi_arabic._measure_encoded_line_px_fast(bl) for bl in enc.split(b"\x0a")), default=0) * fsz) // 16

FIXES = {
    # Balo's speech bubble (w=150, h=58, ty=10) - extra generous margin inside w=150!
    "Palou:\nWhoopsie-daisy!": "بالو:\nأوبس! يا للعجب!",

    # === 5 UNIQUE VERTICAL OVERFLOWS (h=58, ty=10 -> max 2 lines) ===
    "Glogg:\nYes, sir! (Is this bloke psychic?)": "غلوغ:\nحاضر! (هل يقرأ الأفكار أم ماذا؟)",
    "Girl:\nAngry Angler Hellstew, eh?": "فتاة:\nحساء السمك الغاضب، هاه؟",
    "Musashi:\nHey! What was that!?": "موساشي:\nهاي! ما كان ذلك؟!",
    "Istara:\nI know you can do it! Focus!": "إستارا:\nأعلم أنك تستطيع! ركّز!",
    "Golovnin:\nUm, the thing is... See I...": "غولوفنين:\nأمم، الأمر هو... انظري...",

    # === 46 UNIQUE HORIZONTAL OVERFLOWS (ar_w <= w - 4 AND ar_h <= h) ===
    "Kiri:\nStay cool!": "كيري:\nابقَ منتعشاً!",
    "Fermi[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]re:\nI hope she wasn't hurt!":
        "فيرميير[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]:\nأرجو ألا تكون بخطر!",
    "Musashi:\nWell, I owe you\none, whisker dude.":
        "موساشي:\nحسناً، أنا مدين لك\nيا ذا الشارب.",
    "Mew:\nAnd without summoner,\nyou cannot go home.\n":
        "ميو:\nوبدون من استدعاك،\nلن تعود لوطنك.\n",
    "Mew:\nAnthedon right here!":
        "ميو:\nأنثيدون هنا أمامك!",
    "Mew:\nShe goofed arrival\ncoordinates, but\nyou here now!\n":
        "ميو:\nأخطأت الإحداثيات،\nلكنك وصلت هنا الآن!\n",
    "Musashi:\nGot it. Well, time\nto get cracking!\n":
        "موساشي:\nفهمت. حان وقت\nالتحرك الآن!\n",
    "Mew:\nBut you need help of guardian\n[0xF950]maidens[0xF941] to release sword power.":
        "ميو:\nتحتاج عون [0xF950]العذارى[0xF941] الحارسات\nلإطلاق قوة السيوف.",
    "Tunnbrod:\nCan I help you?":
        "تونبرود:\nكيف أساعدك؟",
    "Tunnbrod:\nPlease, would you check\nup on her for me?\n":
        "تونبرود:\nأرجوك، اطمئن عليها\nمن أجلي.\n",
    "Tunnbrod:\nToast always falls\nbuttered side down...":
        "تونبرود:\nالخبز يسقط دائماً\nعلى جهة الزبدة...",
    "Ninjaroid:\nWe have secured\nthe perimeter, sir.":
        "نينجارويد:\nتم تأمين المحيط\nيا سيدي.",
    "Burrini:\nHe shouldn't be too\nmuch trouble...I hope.":
        "بوريني:\nلن يسبب الكثير من\nالمتاعب... آمل ذلك.",
    "Musashi:\nYeah, I'd still be lost\nif it weren't for you.\nThanks, Burrini.":
        "موساشي:\nنعم، لكنت تائهاً\nلولاكِ. شكراً يا\nبوريني.",
    "Burrini:\nNo problem.":
        "بوريني:\nعلى الرحب!",
    "Burrini:\nYou did it! I knew Mycella\nchose a good one. That was\nperfect. I'm so proud of you!":
        "بوريني:\nفعلتها! علمت أن ميسيلا\nأحسنت الاختيار. كان ذلك\nرائعاً! أنا فخورة بك جداً!",
    "Banon:\nCome, you must learn\nof the [0xF950]world map[0xF941].":
        "بانون:\nتعال، لتتعرف على\n[0xF950]خريطة العالم[0xF941].",
    "Banon:\nShould none appear,\ntry speaking to others\nhere in the village.":
        "بانون:\nإن لم يظهر مكان،\nتحدث مع الآخرين\nهنا في القرية.",
    "Riesling:\nHaha! What a pinhead! Don't\nyou know we're enemies? No\nway am I gonna tell you that!":
        "ريسلينغ:\nهاها! يا لك من مغفل! ألا\nتعلم أننا أعداء؟ مستحيل\nأن أخبرك بذلك!",
    "Musashi:\nFor some stew.":
        "موساشي:\nلإعداد الحساء.",
    "Musashi:\nHmph, gone already.\nWouldn't want to get\non her bad side...":
        "موساشي:\nهمف، اختفت بالفعل.\nلا أريد إغضابها\nأبداً...",
    "Ninja Lab Tech:\nSir, they have completed\nthe area survey.":
        "فني نينجا:\nسيدي، لقد أنهوا\nمسح المنطقة.",
    "Geldbrenner:\nWords cannot express my\nprofound gratitude. Tears of\njoy flow freely from my eyes.":
        "غيلدبرينر:\nتعجز الكلمات عن وصف\nامتناني. دموع الفرح تنهمر\nمن عيني بلا توقف.",
    "Musashi:\nSimply hellacious.":
        "موساشي:\nجهنمي بكل معنى.",
    "Istara:\nArachnolia, noble queen\nof Picodon... I won't let\nGandrake enslave you.":
        "إستارا:\nأراكنوليا، ملكة\nبيكودون... لن أدع\nغاندريك يستعبدك.",
    "Istara:\nI'll release you from the\nchains of nebulium that have\nstolen your mind and spirit.":
        "إستارا:\nسأحرركِ من سلاسل\nالنيبوليوم التي سلبت\nعقلك وروحك.",
    "Istara:\nArachnolia has faithfully\ndefended this jungle for\nhundreds of years.":
        "إستارا:\nدافعت أراكنوليا بإخلاص\nعن هذه الأدغال\nلمئات السنين.",
    "Istara:\nBut this is the...\nThanks, Musashi.\n":
        "إستارا:\nلكن هذا...\nشكراً موساشي.\n",
    "Istara:\nI guess the picobeans\naren't the only ones\nyou saved today...\n":
        "إستارا:\nيبدو أن البيكوبين\nليسوا وحدهم من\nأنقذتهم اليوم...\n",
    "Picobean:\nUmpico, umpico, uhoho!":
        "بيكوبين:\nأومبيكو، أوهوهو!",
    "Musashi:\nBeans? Nope,\nthey're nuts.":
        "موساشي:\nبيكوبين؟ كلا،\nإنهم مجانين.",
    "Gandrake:\nMm, well done.":
        "غاندريك:\nهمم، أحسنتِ.",
    "Clochette:\nIf a searchlight catches\nus, alarms will go off.\n":
        "كلوشيت:\nإن رصدنا الكشاف،\nستدوي صفارات الإنذار.\n",
    "Musashi:\nYeah. Now if I can just get\nthe princess! It's time for\nme to saddle up and head\nfor Gandrake headquarters!":
        "موساشي:\nنعم! لم يبقَ إلا الأميرة!\nحان وقت الاستعداد\nوالتوجه نحو مقر\nغاندريك!",
    "Musashi obtains the [0xF950]jetboard[0xF941].":
        "حصل موساشي على [0xF950]اللوح النفاث[0xF941].",  # wait check width! Let's shorten if > 256
    "Malbec:\nReady, girls? It's playtime!\n":
        "مالبيك:\nمستعدات؟ وقت اللعب!\n",
    "Riesling:\nOkay, Musashi! We're gonna\nkill you so dead, you'll wish\nyou were never born alive!\n":
        "ريسلينغ:\nحسناً موساشي! سنسحقك\nحتى تتمنى لو لم\nتولد أصلاً!\n",
    "Rothschild:\nTogether, we could\noverthrow Gandrake.":
        "روتشيلد:\nمعاً يمكننا الإطاحة\nبغاندريك.",
    "Rothschild:\nBackstabbing? I'm\nalready next in line.":
        "روتشيلد:\nطعن في الظهر؟ أنا\nالتالي في القيادة.",
    "Rothschild:\nNow, I'll ask you once\nmore. Will you join me?":
        "روتشيلد:\nسأسألك مرة أخيرة.\nهل ستنضم إليّ؟",
    "Musashi:\nAnd I'm the guy to teach it!":
        "موساشي:\nوأنا من سيلقنك إياه!",
    "Gandrake:\nDo you wish to go\nhome again, Musashi?":
        "غاندريك:\nهل تود العودة لوطنك\nمجدداً يا موساشي؟",
    "Gandrake:\nWe will purge the\nworld of its impurity!":
        "غاندريك:\nسنطهر هذا العالم\nمن دنسه!",
    "Musashi:\nFat cat deserve\nfat promotion.":
        "موساشي:\nالقط السمين\nيستحق ترقية.",
    "Mirabo:\nYou'll be all right.\nRight, Musashi?":
        "ميرابو:\nستكون بخير،\nأليس كذلك موساشي؟",
    "Istara:\nYou put her back\nthe way she was!":
        "إستارا:\nأعِدها كما كانت\nفوراً!",
}
# Make jetboard fit <= 256 px cleanly:
FIXES["Musashi obtains the [0xF950]jetboard[0xF941]."] = "حصلت على [0xF950]اللوح النفاث[0xF941]."

updated_copies = 0
updated_files = set()
for cat in CATS:
    for p in sorted((ROOT / cat).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        changed = False
        for sf in d.get("subfiles", []):
            for e in sf.get("entries", []):
                en = e.get("original", e.get("source", "")) or ""
                if en in FIXES:
                    new_ar = FIXES[en]
                    assert tokens(en) == tokens(new_ar), f"Token mismatch on {e['id']}: {tokens(en)} vs {tokens(new_ar)}"
                    if e.get("arabic") != new_ar:
                        e["arabic"] = new_ar
                        changed = True
                        updated_copies += 1
        if changed:
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
            updated_files.add(p.name)

# Re-verify ALL 4,480 strings under EXACT native @CTD +0x10 string_id geometry!
rem_v, rem_h = [], []
for cat in CATS:
    for p in sorted((ROOT / cat).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for sf in d.get("subfiles", []):
            for e in sf.get("entries", []):
                ar = e.get("arabic", "")
                if not ar or e.get("status") == "untranslatable": continue
                meta = INV.get(e["id"])
                if not meta or meta["h"] == 0 or meta["w"] == 0 or not (meta["style"] & 0x100): continue
                fsz = meta["fsz"] if 8 <= meta["fsz"] <= 32 else 16
                n_lines = len(ar.rstrip("\n").split("\n"))
                ar_h = meta["ty"] + (n_lines - 1) * (fsz + meta["fy"]) + fsz
                ar_w = measure_ar(ar, fsz)
                if ar_h > meta["h"]:
                    rem_v.append((e["id"], meta["w"], meta["h"], meta["ty"], n_lines, ar_h, ar))
                if ar_w > meta["w"] - 4:
                    rem_h.append((e["id"], meta["w"], meta["h"], ar_w, n_lines, ar))

print(f"Updated {updated_copies} entries across {len(updated_files)} JSON files.")
print(f"Remaining TRUE-ID vertical overflows across ALL 4,480 strings:   {len(rem_v)}")
for x in rem_v[:10]: print("  V:", x)
print(f"Remaining TRUE-ID horizontal overflows across ALL 4,480 strings: {len(rem_h)}")
for x in rem_h[:10]: print("  H:", x)
