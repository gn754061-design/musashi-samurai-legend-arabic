#!/usr/bin/env python3
"""
RC5 Critical Fix — Enforce true PS2 CTextWnd vertical capacity (h<=58 -> 2 lines, h<=74 -> 3 lines)
AND per-entry horizontal width (<= w - 4 for speech bubbles) across ALL 4,480 translated strings.
Fixes all 53 unique h=58 vertical-clipping strings (78 copies) including all 4 user screenshots!
"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, "/work/tools")
import musashi_arabic, musashi_layout

ROOT = Path("/work/translations")
INV = json.loads(Path("/work/reports/RC4_WINDOW_DIMENSIONS_INVENTORY.json").read_text(encoding="utf-8"))["entries"]
CATS = ["system", "menus", "items", "tutorials", "dialogue"]
c2s, _ = musashi_arabic.build_slot_table()
wt = musashi_layout.get_proportional_width_table()
TAG_STRIP_RE = re.compile(r"\[0x[0-9A-Fa-f]+\]")
TOKEN_RE = re.compile(r"\[0x[0-9A-Fa-f]+\]|%[0-9#.\-*]*[a-zA-Z_]+")

def tokens(s):
    return sorted(t for t in TOKEN_RE.findall(s) if t != "[0x8140]")

def en_max_w(en, fsz):
    return max((sum((wt[ord(ch)-0x20]*fsz)//16 if 0x20<=ord(ch)<=0x7E else 0 for ch in TAG_STRIP_RE.sub("", l)) for l in en.split("\n")), default=0)

# Exact 2-line concise Arabic fixes for all 53 unique h=58 speech-bubble entries
FIXES_2L = {
    "Musashi:\nI'm all set, whisker dude!": "موساشي:\nأنا مستعد يا ذا الشوارب!",
    "Mew:\nNeeow for final lesson!": "ميو:\nالآن حان الدرس الأخير!",
    "Mew:\nYou learn quick for wild colt!": "ميو:\nتتعلم بسرعة أيها الجامح!",
    "Mew:\nOh! You gain level, Musashi!\n": "ميو:\nأوه! زاد مستواك يا موساشي!\n",
    "Golovnin:\nI am most grateful!": "غولوفنين:\nأنا ممتن لك جداً!",
    "Palou:\nWhoopsie-daisy!": "بالو:\nأوبس! يا للروعة!",
    "Selfie:\nA star is born!": "سيلفي:\nوُلد نجم جديد!",
    "Mimolette:\nThank you, sir!": "ميموليت:\nشكراً يا سيدي!",
    "Raclette:\nFine day, isn't it?": "راكليت:\nيوم جميل، صحيح؟",
    "Hosomaki:\nSee ya next time!": "هوسوماكي:\nأراك لاحقاً!",
    "Leyden:\nHello, handsome!": "ليدن:\nأهلاً بالوسيم!",
    "All[0xF940][0xF943][0xF1F9][0xF940][0xF943][0xF945][0xF945][0xF945]g[0xF940][0xF943][0xF944][0xF945][0xF1F9][0xF940][0xF943][0xF945][0xF945][0xF945]e:\nThat's the spirit.":
        "أليجي[0xF940][0xF943][0xF1F9][0xF940][0xF943][0xF945][0xF945][0xF945][0xF940][0xF943][0xF944][0xF945][0xF1F9][0xF940][0xF943][0xF945][0xF945][0xF945]:\nهذه هي الروح!",
    "Shiranzo:\nMay I help you?": "شيرانزو:\nكيف أساعدك؟",
    "Mystic:\nWow! Go, Musashi!": "الميستيك:\nواو! هيا يا موساشي!",
    "Musashi:\nWhat's going on?": "موساشي:\nماذا يجري هنا؟",
    "Fontina:\nDear...Asadero...": "فونتينا:\nعزيزي أساديرو...",
    "Musashi:\nFeeling better?": "موساشي:\nأتشعرين بتحسن؟",
    "Musashi:\nThen why the heck am I here?": "موساشي:\nإذن لماذا أنا هنا أصلاً؟",
    "Musashi:\nI can do that. Thanks for the tip!": "موساشي:\nأستطيع ذلك. شكراً على النصيحة!",
    "Mugwort:\nRrgh. No more nebulite.": "موغورت:\nغرغ. نفد النيبولايت.",
    "Clochette:\nMoving right along...": "كلوشيت:\nلننتقل للتالي...",
    "Mirabo:\n(I'm sorry, Mrs. Tilsit.)": "ميرابو:\n(عذراً يا سيدة تيلسيت.)",
    "Mrs. Tilsit:\nYes, please do!": "السيدة تيلسيت:\nنعم، أرجوك!",
    "Mirabo:\nI'll do my best!": "ميرابو:\nسأبذل جهدي!",
    "Musashi:\nMaribo, can you walk?": "موساشي:\nماريبو، هل تمشين؟",
    "Mirabo:\nNo fair! He's mine!": "ميرابو:\nليس عدلاً! إنه لي!",
    "Mirabo:\nThat's the spirit!": "ميرابو:\nهذه هي الروح!",
    "Mirabo:\nYou still want it?\n": "ميرابو:\nألا تزال تريده؟\n",
    "Musashi:\nDidn't take up much space, did it?": "موساشي:\nلم يشغل مساحة كبيرة، صحيح؟",
    "Musashi:\nAnd besides, this isn't such a bad place.\n": "موساشي:\nوفوق ذلك، هذا المكان ليس سيئاً أبداً.\n",
    "Musashi:\nThanks! I will!": "موساشي:\nشكراً! سأفعل!",
    "Pepper:\nYou're just in time!": "بيبر:\nجئت بالوقت المناسب!",
    "Istara:\nNobody takes over this jungle.": "إستارا:\nلن يسيطر أحد على الأدغال.",
    "Riesling:\nStill, that's pretty cold, don't ya think?": "ريسلينغ:\nألا تظنون أن هذا قاسٍ جداً؟",
    "Rothschild:\nBesides, she always wanted to be of use.": "روتشيلد:\nوفوق ذلك، أرادت دوماً أن تنفعنا.",
    "Don't just hack away at it.\nFillet it the way Pepper did!": "لا تقطعها عشوائياً.\nشرّحها كما فعلت بيبر!",
    "Musashi:\nI'm glad she'll be okay.": "موساشي:\nسعيد أنها ستكون بخير.",
    "Burrini:\nOh, look! It worked!\n": "بوريني:\nأوه، انظر! لقد نجح!\n",
    "Musashi:\nWhat's up now, Pops?\n": "موساشي:\nما الأمر الآن يا عم؟\n",
    "Clochette:\nOh, about that...\n": "كلوشيت:\nآه، بشأن ذلك...\n",
    "Musashi:\nYes, Your Heinous.": "موساشي:\nأمركِ جلالتكِ الشريرة.",
    "Clochette:\nRight. On to Plan B.": "كلوشيت:\nحسناً. للخطة البديلة.",
    "Ninja Lab Tech:\n\"Then 58 left...\"\n": "فني النينجا:\n\"ثم 58 يساراً...\"\n",
    "Ninja Lab Tech:\nAnd finally, \"88 right!\"": "فني النينجا:\nوأخيراً، \"88 يميناً!\"",
    "Trixie:\nYou're a natural!": "تريكسي:\nموهبة فطرية!",
    "Musashi:\nThanks for the warm welcome, Prez!": "موساشي:\nشكراً على الترحيب الحار يا رئيس!",
    "Malbec:\nReady, girls? It's playtime!\n": "مالبيك:\nمستعدات يا فتيات؟ وقت اللعب!\n",
    "Musashi:\nThink you can stand?\n": "موساشي:\nأتستطيعين الوقوف؟\n",
    "Mycella:\nOh, my... I'm back!": "ميسيلا:\nيا إلهي... عدت!",
    "Musashi:\nI'm so happy, Master!": "موساشي:\nسعيد جداً يا معلمي!",
    "Golovnin:\nGlad you stopped by.": "غولوفنين:\nيسعدني مرورك هنا.",
    "Golovnin:\nBe sure to come back.": "غولوفنين:\nعد لزيارتنا مجدداً.",
    "Rothschild:\nHmph. Do as you like.": "روتشيلد:\nهمف. افعل ما تشاء.",
}

files = {}
applied = []
for cat in CATS:
    for p in sorted((ROOT / cat).glob("*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        files[p] = data
        for sf in data.get("subfiles", []):
            for e in sf.get("entries", []):
                en = e["original"]
                if en in FIXES_2L and e.get("arabic") and e.get("status") != "untranslatable":
                    new_ar = FIXES_2L[en]
                    old_ar = e["arabic"]
                    assert tokens(new_ar) == tokens(old_ar), f"Token mismatch on {e['id']}"
                    if new_ar != old_ar:
                        e["arabic"] = new_ar
                        applied.append({"id": e["id"], "file": p.name, "before": old_ar, "after": new_ar})

changed = set(x["file"] for x in applied)
for p, data in files.items():
    if p.name in changed:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Re-verify ALL 4,480 strings under TRUE h<=58 -> 2L AND per-entry width!
bad = []
for cat in CATS:
    for p in sorted((ROOT / cat).glob("*.json")):
        for sf in json.loads(p.read_text(encoding="utf-8")).get("subfiles", []):
            for e in sf.get("entries", []):
                ar = e.get("arabic", "")
                if not ar or e.get("status") == "untranslatable":
                    continue
                mm = INV.get(e["id"])
                if not mm or mm["w"] == 0:
                    continue
                w_lim, h_lim, fsz = mm["w"], mm["h"], mm["font_size"]
                en = e["original"]
                en_lines = en.rstrip("\n").split("\n")
                en_w = en_max_w(en, fsz)
                is_bubble = (mm["style"] >= 256 and 40 <= h_lim <= 90)
                eff_w = (max(80, w_lim - 4) if is_bubble else w_lim) if en_w <= w_lim else en_w
                if is_bubble:
                    true_max_l = 2 if h_lim <= 58 else (3 if h_lim <= 74 else 4)
                    eff_max_lines = true_max_l if len(en_lines) <= true_max_l else len(en_lines)
                else:
                    eff_max_lines = max(mm["max_lines_from_h"], len(en_lines)) if len(en_lines) <= 6 else 99
                lay = musashi_layout.validate_layout(ar, c2s, max_lines=99, max_width_px=9999, font_size=fsz)
                ar_lines = ar.rstrip("\n").split("\n")
                cur_w = max(lay.line_widths_px) if lay.line_widths_px else 0
                if len(en_lines) == 3 and len(ar_lines) == 3 and ar_lines[0] == ar_lines[1]:
                    continue
                if cur_w > eff_w or len(ar_lines) > eff_max_lines:
                    bad.append((e["id"], cur_w, eff_w, len(ar_lines), eff_max_lines, ar[:55]))

print(f"Applied {len(applied)} RC5 2-line bubble fixes across {len(changed)} files.")
print(f"Remaining H or V overflows across ALL 4,480 strings (true h<=58->2L): {len(bad)}")
for b in bad:
    print("  STILL:", b)
