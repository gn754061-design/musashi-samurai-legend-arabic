#!/usr/bin/env python3
"""
Batch 1 Production Arabic Translation — SY0001.CTD (Main Menus, Pause/Status/Equipment UI,
Options/Settings, Controller Setup, Save/Load/Memory Card Messages, and Core System/Sword/Stat UI).
Follows translations/STYLE_GUIDE_AR.md and translations/glossary.json strictly.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_arabic as ar
import musashi_layout as lay

SYS_JSON = Path("/work/translations/menus/G000_SY0001_CTD_e2e560c7.json")

# 1. ct10000.ctd — Pause menu, Equipment, Status, Options, Controller, System warnings
CT10000_TR = {
    0: "الأدوات",
    1: "المعدات",
    2: "المهارات",
    3: "الخريطة",
    4: "الحالة",
    5: "قائمة الإنقاذ",
    6: "تلميحات",
    7: "الخيارات",
    8: "مساعدة",
    9: "المال: [0xF2F4]%p10mone",
    14: "الصحة",
    16: "الطاقة",
    18: "القوة",
    20: "الدفاع",
    22: "التركيز",
    24: "الحظ",
    27: "استخدام",
    28: "أدوات مهمة",
    29: "آثار",
    30: "الأسلحة",
    31: "إكسسوارات",
    32: "قطع",
    33: "استخدام",
    34: "تخلص",
    35: "إلغاء",
    36: "اليد اليمنى",
    37: "اليد اليسرى",
    38: "إكسسوارات",
    39: "إزالة الإكسسوار",
    40: "الصحة",
    42: "الطاقة",
    44: "القوة",
    46: "الدفاع",
    48: "التركيز",
    50: "الحظ",
    52: "الخبرة",
    54: "الخبرة للمستوى التالي",
    56: "أحسنت يا موساشي!",
    57: "لقد تقدمت خطوة جديدة",
    58: "نحو الإتقان.",
    59: "سأطور كل القدرات بالتساوي.",
    60: "سأقوي هجومي.",
    61: "سأقوي دفاعي.",
    62: "سأطور مهارة النسخ.",
    63: "دعني أختار بنفسي.",
    64: "سأقرر لاحقاً.",
    65: "الاهتزاز",
    66: "الصوت",
    67: "اختيار المهارة تلقائياً",
    68: "الخريطة",
    69: "استعادة الإعدادات الأصلية",
    70: "التحكم",
    71: "تشغيل",
    72: "إيقاف",
    73: "أحادي",
    74: "ستيريو",
    75: "لا شيء",
    76: "هذا الأمر غير متاح.",
    77: "اضغط زر البداية",
    78: "لعبة جديدة",
    79: "متابعة",
    80: "الخيارات",
    82: "تشغيل",
    83: "إيقاف",
    84: "تشغيل",
    85: "إيقاف",
    87: "النمط A",
    88: "النمط B",
    95: "تفعيل إعدادات التحكم\nللنمط A؟",
    96: "تفعيل إعدادات التحكم\nللنمط B؟",
    97: "\n\nنعم\nلا",
    98: "النمط A",
    99: "النمط B",
    100: "لم يتم العثور على يد التحكم\nDUALSHOCK[0xF2F3]2 في المنفذ 1.",
    101: "لم يتم العثور على قرص\nMusashi[0xF2F3]: Samurai Legend.",
}

# 2. ct10020.ctd — Save / Load / Format / Memory Card system dialogs
CT10020_TR = {
    0: "اختر خانة الحفظ.",
    1: "اختر منفذ بطاقة الذاكرة.",
    2: "جارٍ فحص منفذ بطاقة الذاكرة %s...",
    3: "اختر خانة الحفظ في بطاقة الذاكرة (منفذ %s).",
    4: "جارٍ حفظ البيانات في بطاقة الذاكرة (منفذ %s)...",
    5: "اختر البيانات للتحميل من بطاقة الذاكرة (منفذ %s).",
    6: "جارٍ تحميل البيانات من بطاقة الذاكرة (منفذ %s)...",
    7: "جارٍ تهيئة بطاقة الذاكرة (منفذ %s)...",
    8: "فشل تحميل البيانات.",
    9: "لا توجد بيانات محفوظة في المنفذ %s.",
    10: "حفظ البيانات في بطاقة الذاكرة.",
    11: "فشل حفظ البيانات في بطاقة الذاكرة.",
    12: "المساحة غير كافية في بطاقة الذاكرة (منفذ %s).",
    13: "تم حفظ البيانات.",
    14: "تهيئة بطاقة الذاكرة.",
    15: "فشل تهيئة بطاقة الذاكرة.",
    16: "لا توجد بطاقة ذاكرة في المنفذ %s.",
    17: "لا توجد بطاقة ذاكرة في المنفذ %s.",
    19: "ملف %no[0x8140][0x8140][0x8140][0x8140][0x8140]فارغ\n",
    20: "ملف %no[0x8140]  [0x8140]بيانات لعبة أخرى\n",
    21: "ملف %no[0x8140][0x8140]  [0x8140]تالف[0x8140][0x8140]\n",
    22: "النظام",
    23: "اللعبة",
    24: "النظام واللعبة",
    25: "اختر منفذ بطاقة الذاكرة.\nمنفذ بطاقة الذاكرة 1\nمنفذ بطاقة الذاكرة 2%throt_wait",
    26: "هل تريد بدء اللعبة على أي حال؟%yn_wait",
    27: "جارٍ فحص بطاقة الذاكرة في المنفذ %s...\nلا تنزع بطاقة الذاكرة أو يد التحكم\nDUALSHOCK[0xF2F3]2.%no_wait",
    28: "تم تبديل بطاقة الذاكرة\nفي المنفذ %s.%key_wait",
    29: "لا توجد بطاقة ذاكرة\nفي المنفذ %s.%key_wait",
    30: "خانة الحفظ المختارة في المنفذ %s\nتحتوي على بيانات %name.\nهل تريد استبدالها؟%yn_wait%def1",
    31: "العودة إلى اللعبة\nدون حفظ البيانات؟%yn_wait%def1",
    32: "المساحة غير كافية في المنفذ %s.\nتحتاج %Scyapa KB لبيانات النظام\nو %Dcyapa KB لبيانات اللعبة\nلحفظ بيانات %name.%key_wait",
    33: "المساحة غير كافية في المنفذ %s.\nتحتاج %Scyapa KB على الأقل\nلحفظ بيانات %name.%key_wait",
    34: "المساحة غير كافية في المنفذ %s.\nتحتاج %Dcyapa KB على الأقل\nلحفظ بيانات %name.%key_wait",
    35: "البيانات في بطاقة الذاكرة\n(منفذ %s) تالفة.%key_wait",
    36: "لا توجد بطاقة ذاكرة في المنفذ 1 أو 2.\nتحتاج %Scyapa KB للنظام و %Dcyapa KB للعبة\nلحفظ بيانات %name.%key_wait",
    37: "لا توجد بيانات %name\nفي المنفذ %s.%key_wait",
    38: "جارٍ حفظ بيانات %name في المنفذ %s...\nلا تنزع بطاقة الذاكرة أو يد التحكم\nDUALSHOCK[0xF2F3]2.%no_wait",
    39: "حفظ بيانات %name في\nبطاقة الذاكرة (منفذ %s)؟%yn_wait",
    40: "المساحة غير كافية في المنفذ %s.\nتحتاج %m KB على الأقل\nلحفظ بيانات %name.%key_wait",
    41: "فشل حفظ البيانات في\nبطاقة الذاكرة (منفذ %s).%key_wait",
    42: "جارٍ فحص المساحة الفارغة في\nبطاقة الذاكرة (منفذ %s)...%no_wait",
    43: "تم حفظ البيانات في\nبطاقة الذاكرة (منفذ %s).%key_wait%sec5",
    44: "بيانات %name في المنفذ %s تالفة.\nهل تريد استبدال الملف؟%yn_wait",
    45: "لم يتم تحميل بيانات النظام من\nالمنفذ %s. هل تريد استبدال الملف؟%yn_wait",
    46: "جارٍ تحميل بيانات %name من المنفذ %s...\nلا تنزع بطاقة الذاكرة أو يد التحكم\nDUALSHOCK[0xF2F3]2.%no_wait",
    47: "تم تحميل البيانات من\nبطاقة الذاكرة (منفذ %s).%key_wait%sec2",
    48: "فشل تحميل البيانات من\nبطاقة الذاكرة (منفذ %s).%key_wait",
    49: "البيانات تالفة.%key_wait",
    50: "فشل التحميل. بيانات اللعبة\nالمحفوظة تالفة.%key_wait\n",
    51: "بيانات النظام في بطاقة الذاكرة\n(منفذ %s) تالفة.%key_wait",
    52: "لا توجد بيانات %name.%key_wait",
    53: "تعذر التحميل. لم يتم العثور\nعلى بيانات لعبة محفوظة.%key_wait",
    54: "بطاقة الذاكرة في المنفذ %s\nغير مهيأة. هل تريد تهيئتها؟%yn_wait%def1",
    55: "جارٍ تهيئة بطاقة الذاكرة في المنفذ %s...\nلا تنزع بطاقة الذاكرة أو يد التحكم\nDUALSHOCK[0xF2F3]2.%no_wait",
    56: "تمت تهيئة بطاقة الذاكرة\nفي المنفذ %s.%key_wait%sec5",
    57: "فشل تهيئة بطاقة الذاكرة\nفي المنفذ %s.%key_wait",
    58: "موساشي 2\nبيانات النظام",
    59: "موساشي 2\nبيانات اللعبة",
    60: "\n\nنعم\nلا",
}

# 3. ct00000.ctd — Core sword/weapon descriptions, stat help, key menu strings
CT00000_TR = {
    243: "سيف موساشي المفضل. حاد وسريع.",
    244: "سيف مجداف بقوة الإعصار الدوامي. (50 MP)",
    245: "سيف بقوة الأرض: طعنة الزلزال. (10 MP)",
    246: "سيف بقوة الماء: انفجار الماء. (15 MP)",
    247: "سيف بقوة النار: انفجار النار. (15 MP)",
    248: "سيف بقوة الريح: عاصفة الريح. (15 MP)",
    249: "سيف الفراغ: محارب الظل. يستهلك MP تدريجياً.",
    272: "هدية ميسيلا. تنصف استهلاك MP للمجداف العظيم.",
    756: "الصحة الحالية. يُهزم موساشي إذا وصلت إلى صفر.",
    758: "القوة تحدد حجم الضرر الذي يسببه موساشي.",
    759: "الدفاع يحدد مقدار الضرر الذي يتحمله موساشي.",
    760: "التركيز يسهّل على موساشي تعلم مهارات الأعداء.",
    762: "يكسب موساشي خبرة إضافية عند هزيمة كل عدو.",
    772: "تفعيل أو إيقاف اهتزاز يد التحكم.",
    773: "تعديل توزيع أزرار يد التحكم.",
    774: "تعديل إعدادات الصوت.",
    775: "الاختيار التلقائي للمهارات عند [0xF950]تشغيل[0xF941] الميزة.",
    776: "إظهار أو إخفاء الخريطة المصغرة.",
    777: "استعادة جميع الإعدادات إلى قيمها الأصلية.",
}


def extract_placeholders(s: str) -> set[str]:
    return set(re.findall(r"%[A-Za-z0-9_+]+|\[0x[0-9A-Fa-f]{4}\]", s))


def main():
    char_to_slot, _ = ar.build_slot_table()
    doc = json.loads(SYS_JSON.read_text(encoding="utf-8"))
    sf_map = {sf["subfile"]: sf for sf in doc["subfiles"]}
    unresolved = []
    applied = 0

    for sf_name, tr_dict in [
        ("ct10000.ctd", CT10000_TR),
        ("ct10020.ctd", CT10020_TR),
        ("ct00000.ctd", CT00000_TR),
    ]:
        entries = sf_map[sf_name]["entries"]
        for idx, ar_text in tr_dict.items():
            e = entries[idx]
            orig = e["original"]
            # Check all %placeholders and [0xXXXX] control codes preserved (ignoring decorative [0x8140] fullwidth spaces)
            orig_ph = {p for p in extract_placeholders(orig) if p != "[0x8140]"}
            ar_ph = {p for p in extract_placeholders(ar_text) if p != "[0x8140]"}
            missing = orig_ph - ar_ph
            if missing:
                raise ValueError(f"Missing placeholders {missing} in {e['id']}: orig={orig!r} -> ar={ar_text!r}")
            # Validate encoding + proportional layout
            res = lay.validate_layout(ar_text, char_to_slot, max_lines=6, max_width_px=440)
            if not res.ok:
                unresolved.append({"id": e["id"], "errors": res.errors, "arabic": ar_text})
            e["arabic"] = ar_text
            e["validation"] = "approved" if res.ok else "layout_error"
            applied += 1

    SYS_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    Path("/work/reports/BATCH01_UNRESOLVED_ISSUES.json").write_text(
        json.dumps({"total_applied": applied, "unresolved_count": len(unresolved), "issues": unresolved}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"[PASS] Applied {applied} Batch 1 translations to SY0001.CTD (unresolved layout issues: {len(unresolved)})")


if __name__ == "__main__":
    main()
