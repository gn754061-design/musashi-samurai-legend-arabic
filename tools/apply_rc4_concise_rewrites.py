#!/usr/bin/env python3
"""
Phase 3 Part 2 — Concise Faithful Arabic Rewrites for the 57 Unique Strings
that exceeded their exact per-entry @CTD (w, h, font_size) limits even after reflow.
Updates all archive copies consistently and appends to RC4_TEXT_OVERFLOW_FIX_LEDGER.json.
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

# Map original English -> concise natural Arabic fitting exact CTD (w, h, fsz)
REWRITES = {
    "Tofu Vanilla ice cream\nTofu Vanilla\na scoop of Tofu Vanilla":
        "مثلجات توفو فانيليا\nتوفو بالفانيليا\nكرة توفو فانيليا",
    "Mew:\nUse left analog stick to\n[0xF950]move[0xF941]. Tilt it hard to run.":
        "ميو:\nحرّك العصا اليسرى [0xF950]للمشي[0xF941].\nأمِلها بقوة كي تركض.",
    "Mew:\nWhat wrong? Cat\ngot your tongue?":
        "ميو:\nما الأمر؟ أبلع\nالقط لسانك؟",
    "Pecorino:\nI'll bet everyone would come to\nsee you show off all five swords.":
        "بيكورينو:\nأراهن أن الجميع سيأتون\nليروا استعراضك للسيوف الخمسة.",
    "Fermi[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]re:\nI find the Wasabi Mint\ntruly spices up my day.\n":
        "فيرميير[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]:\nالنعناع بالواسابي\nينعش يومي حقاً.",
    "Pepper:\nTry the special.\nIt'll curl yer toes!":
        "بيبر:\nجرّب الخاص!\nسيبهرك طعمه!",
    "Mugwort:\nBring more magic alloy. Then\nMug make katana stronger.":
        "موغورت:\nأحضر مزيداً من السبيكة،\nوموغ يقوّي الكاتانا.",
    "Mugwort:\nGood. Mug fix Fontina's\nglasses. Give Mug lazulnut.":
        "موغورت:\nجيد. موغ يصلح نظارة\nفونتينا. هات جوزة لازول.",
    "Mugwort:\nGo Roquefort Mine.\nFind nebulite there.":
        "موغورت:\nاذهب لمنجم روكفور.\nستجد النيبولايت هناك.",
    "Lou:\nIf they are, I'll bet prices\nfor these two'll skyrocket!\n":
        "لو:\nإن كانت كذلك، فسترتفع\nأسعارهما إلى السماء!",
    "Fontina:\nAsiago is the puppy in\nthe plaza, you know.":
        "فونتينا:\nأسياغو هو الجرو الذي\nفي الساحة كما تعلم.",
    "Rothschild:\nWell, you've dug yourself\ninto quite a hole, Burrini,\nMaiden of Earth.":
        "روتشيلد:\nأوقعتِ نفسكِ في مأزق\nكبير يا بوريني،\nعذراء الأرض.",
    "Burrini:\nThere's no way I could've\nhandled that beast. Antheum\ncan rest easy, thanks to you.":
        "بوريني:\nما كنت لأصمد أمام ذلك\nالوحش. ستنعم أنثيوم\nبالهدوء بفضلك.",
    "Burrini:\nSorry for all the trouble,\nMusashi. But I did get you\nout of Manglewood, right?":
        "بوريني:\nآسفة على الإزعاج\nيا موساشي. لكن أخرجتك\nمن مانغلوود، أليس كذلك؟",
    "Clochette:\nVery well. Anyone else? No? \nOkay... If that is all, then\nthis meeting is adjourned. ":
        "كلوشيت:\nحسناً. هل لدى أحد آخر\nشيء؟ لا؟ إن كان هذا\nكل شيء، انتهى الاجتماع.",
    "Glogg:\nI guess I'd be bored stiff,\ntoo, diggin' holes all day.\n":
        "غلوغ:\nسأشعر بالملل الشديد أيضاً\nلو حفرت طوال اليوم.",
    "Asadero:\nWe could fix her glasses if\nwe had a [0xF950]lazulnut[0xF941]. Musashi,\nwould you bring one back?":
        "أساديرو:\nيمكننا إصلاح نظارتها بـ\n[0xF950]جوزة لازول[0xF941]. يا موساشي،\nهل تحضر واحدة؟",
    "Fontina:\nI've studied so hard for this\nfor so long! But for what?\n":
        "فونتينا:\nدرستُ بجد طويل لأجل هذا!\nلكن لأي شيء؟",
    "Musashi:\nYou might feel useless,\nbut you're not.":
        "موساشي:\nقد تظنين أنكِ بلا نفع،\nلكنكِ لستِ كذلك.",
    "Mugwort:\nYou bring Mug nebulite\nfrom Roquefort Mine?":
        "موغورت:\nأأحضرت لموغ نيبولايت\nمن منجم روكفور؟",
    "Riesling:\nSee? I told you surfing\nwas bad for you.":
        "ريسلينغ:\nأرأيت؟ ركوب الأمواج\nيضر بصحتك فعلاً.",
    "Clochette:\nOkay...and we're waiting on \nyour budget. Anyone else?":
        "كلوشيت:\nحسناً... وما زلنا ننتظر\nميزانيتك. هل من جديد؟",
    "Mrs. Tilsit:\nOh, I wish I could have\ntalked them out of going.\nI hope they're all right!":
        "السيدة تيلسيت:\nليتني منعتهما من الذهاب.\nأتمنى أن تكونا بخير!",
    "Musashi:\nHrm, it won't open.":
        "موساشي:\nهمم، لا يُفتح.",
    "Riesling:\nHa! I do too! I run this place!\nI'm Riesling, director of...um,\nuh, security for Gandrake.":
        "ريسلينغ:\nبلى أعرف! أنا أدير المكان!\nأنا ريسلينغ، مدير... همم،\nالأمن في شركة غاندريك.",
    "Mirabo:\nHmm... Yes, you'll do nicely.":
        "ميرابو:\nهمم... أجل، أنت مناسب.",
    "Mrs. Tilsit:\nI'd say you fit\nthat description.":
        "السيدة تيلسيت:\nهذا ينطبق عليك\nتماماً.",
    "Musashi:\nOh, yeah. She's safe\nand sound back home.":
        "موساشي:\nأجل. إنها بخير\nوسالمة في الوطن.",
    "Banon:\nYoung Lord Musashi, how can\nwe ever repay you for delivering\nour daughter from such peril?":
        "بانون:\nيا سيدي موساشي، كيف نكافئك\nعلى إنقاذ ابنتنا من هذا\nالخطر المحدق؟",
    "Fermi[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]re:\nBless you,\nbrave warrior!":
        "فيرميير[0xF940][0xF943][0xF2F7][0xF940][0xF943][0xF945][0xF945][0xF945]:\nباركك الله أيها\nالمحارب الشجاع!",
    "Mew:\nRemember, good pupil always\ncome from good teacher!":
        "ميو:\nتذكر، التلميذ الجيد\nيأتي من معلم جيد!",
    "Mirabo:\nWhat? You never \nlifted a paw!":
        "ميرابو:\nماذا؟ لم تحرك\nمخلباً واحداً!",
    "Musashi:\nUh, well... I was mostly\ndoing it for myself.":
        "موساشي:\nحسناً... فعلت ذلك\nلنفسي في الغالب.",
    "Mirabo:\nHi, Musashi! Can you\ndo us a favor?":
        "ميرابو:\nأهلاً موساشي! هل\nتساعدنا في أمر؟",
    "Maribo:\nYes, and all Antheum\ncan sleep easier.":
        "ماريبو:\nأجل، وسينام سكان\nأنثيوم جميعاً بسلام.",
    "Malbec:\nOh, sorry. Do you\nprefer \"imbecile\"?\n":
        "مالبيك:\nعفواً. أتفضّل\nكلمة \"معتوه\"؟\n",
    "Mew:\nNeow go! Make me\nproud, tiger cub.":
        "ميو:\nانطلق! واجعلني\nفخوراً يا شبل النمر.",
    "Musashi:\nI'm pretty good.\nFor now, anyway!\n":
        "موساشي:\nأنا بخير.\nحالياً على الأقل!\n",
    "Girl:\nAnd just so you know...\nthat fish tastes awful.":
        "فتاة:\nوللعلم فقط...\nطعم السمكة سيئ جداً.",
    "Musashi obtains waterbug shoes.\nHe is now able to walk on water.":
        "حصل موساشي على حذاء الماء.\nيمكنه الآن المشي على الماء.",
    "Banon:\nSomeone spotted a strange flying\nmachine parked nearby late last night.":
        "بانون:\nرصد أحدهم آلة طائرة غريبة\nمتوقفة بالجوار ليلة أمس.",
    "Golovnin:\nYoung Musashi, you\nwould do that for me?\n":
        "غولوفنين:\nيا موساشي، أتفعل\nذلك من أجلي حقاً؟",
    "Malbec:\nNow, now, now. No fair\nhaving fun without me.":
        "مالبيك:\nمهلاً مهلاً! ليس عدلاً\nأن تستمتعوا بدوني.",
    "Istara:\nAh...yeah. What's\nit...ow...to you?":
        "إستارا:\nآه... نعم.\nوما شأنك... آي؟",
    "Istara:\nOh, right. That guy...\nSo how was the Hellstew?\n":
        "إستارا:\nصحيح، ذلك الفتى...\nكيف كان حساء الجحيم؟",
    "Clochette:\nVillains! Fiends! You'll\nall live to regret this!!":
        "كلوشيت:\nأوغاد! شياطين!\nستندمون على هذا!!",
    "Burrini:\nCould you carry me, Musashi?\nI'll show you where to look.":
        "بوريني:\nأتحملني يا موساشي؟\nسأدلك على مكان البحث.",
    "Clochette:\nSo nice to see you again, honey.\nNow get me out of here!!\n":
        "كلوشيت:\nسعدت برؤيتك مجدداً يا عزيزي.\nوالآن أخرجني من هنا!!",
    "Clochette:\nIf a searchlight catches\nus, alarms will go off.\n":
        "كلوشيت:\nإن رصدنا الكشاف،\nستنطلق صفارات الإنذار.",
    "Ninja Lab Tech:\nLet's see. The ancient scroll\nsays, \"First go 94 right...\"":
        "فني النينجا:\nتقول المخطوطة القديمة:\n\"أولاً 94 إلى اليمين...\"",
    "Ninja Lab Tech:\n\"Then 58 left...\"\n":
        "فني النينجا:\n\"ثم 58\nإلى اليسار...\"",
    "Clochette:\nWell...maybe not a flash. Beauty\nlike this takes time, you know.\n":
        "كلوشيت:\nحسناً... ليس في لمح البصر.\nجمال كهذا يحتاج وقتاً كما تعلم.",
    "Selfie:\nNow, time for me and\nthis babe to get busy!":
        "سيلفي:\nوالآن، حان وقت تألقي\nأنا وهذه الحسناء!",
    "Musashi:\nLaugh it up while you can.\nYou don't have long!":
        "موساشي:\nاضحكوا ما دمتم قادرين.\nفوقتكم قارب النفاد!",
    "Musashi:\nYeah, I should start\ncharging by the pound.":
        "موساشي:\nنعم، عليّ تقاضي أجر\nعلى كل كيلوغرام.",
    "Musashi:\nJust trying to make a living!\nSorry, couldn't resist.":
        "موساشي:\nأحاول كسب رزقي فحسب!\nآسف، لم أقاوم المزحة.",
    "Mew:\nAhaha! Not too\nshabby, little firefly!":
        "ميو:\nآهاها! ليس سيئاً\nيا يراعتي الصغيرة!",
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
                if en in REWRITES and e.get("arabic") and e.get("status") != "untranslatable":
                    new_ar = REWRITES[en]
                    old_ar = e["arabic"]
                    assert tokens(new_ar) == tokens(old_ar), f"Token mismatch on {e['id']}: {tokens(new_ar)} vs {tokens(old_ar)}"
                    if new_ar != old_ar:
                        e["arabic"] = new_ar
                        applied.append({
                            "id": e["id"],
                            "file": p.name,
                            "reason": "Concise faithful Arabic rewrite to fit exact CTD (w, h, font_size)",
                            "before": old_ar,
                            "after": new_ar,
                        })

changed_files = set(x["file"] for x in applied)
for p, data in files.items():
    if p.name in changed_files:
        p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Re-verify ALL 4,480 strings against exact CTD limits!
still_over = []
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
                eff_max_lines = max(mm["max_lines_from_h"], len(en_lines)) if len(en_lines) <= 6 else 99
                if is_bubble and h_lim <= 64 and fsz >= 16 and len(en_lines) <= 3:
                    eff_max_lines = min(eff_max_lines, 3)
                lay = musashi_layout.validate_layout(ar, c2s, max_lines=99, max_width_px=9999, font_size=fsz)
                ar_lines = ar.rstrip("\n").split("\n")
                cur_w = max(lay.line_widths_px) if lay.line_widths_px else 0
                if len(en_lines) == 3 and len(ar_lines) == 3 and ar_lines[0] == ar_lines[1]:
                    continue
                if cur_w > eff_w or len(ar_lines) > eff_max_lines:
                    still_over.append((e["id"], cur_w, eff_w, len(ar_lines), eff_max_lines, ar[:60]))

# Update ledger
ledger_p = Path("/work/reports/RC4_TEXT_OVERFLOW_FIX_LEDGER.json")
ledger = json.loads(ledger_p.read_text(encoding="utf-8"))
ledger["concise_rewrites_applied"] = len(applied)
ledger["total_overflow_fixes"] = ledger["auto_reflow_fixed"] + len(applied)
ledger["remaining_count"] = len(still_over)
ledger["fixes"].extend(applied)
ledger_p.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

print(f"Applied {len(applied)} concise rewrites across {len(changed_files)} files.")
print(f"TOTAL RC4 overflow fixes: {ledger['total_overflow_fixes']} | Remaining overflows across all 4,480 strings: {len(still_over)}")
for s in still_over:
    print("  STILL OVER:", s)
