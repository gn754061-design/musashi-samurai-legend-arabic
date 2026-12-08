![Banner](screenshots/repo_banner.png)

# موساشي: أسطورة الساموراي — التعريب العربي الكامل والتحسينات الحديثة
# MUSASHI: SAMURAI LEGEND (PS2 — SLUS-20983) — Arabic Localization & Modernization

[![Release](https://img.shields.io/github/v/release/gn754061-design/musashi-samurai-legend-arabic?label=Download%20xdelta3%20Patches&color=blue)](https://github.com/gn754061-design/musashi-samurai-legend-arabic/releases/latest)
[![Platform](https://img.shields.io/badge/Platform-PlayStation%202%20(SLUS--20983)-informational.svg)]()
[![Language: Arabic](https://img.shields.io/badge/Language-Arabic%20%D8%A7%D9%84%D8%B9%D8%B1%D8%A8%D9%8A%D8%A9-gold.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **تعريب GAME-BOZZA** — مشروع تعريب عربي كامل واحترافي للعبة **Musashi: Samurai Legend** على جهاز **PlayStation 2** (النسخة الأمريكية `SLUS-20983`) مع تحسينات حديثة لأسلوب اللعب وإصلاحات جذرية لاستقرار الذاكرة والكاميرا، بباتش **Master شامل** وباتشات **مفصّلة مستقلة** لكل إضافة، جميعها مفحوصة ومطابقة بنسبة **100% Byte-for-Byte**.
>
> **Patch Only — No Copyrighted Game Data:** This repository distributes **only binary delta patches (`.xdelta`), PCSX2 `.pnach` patches, original translation catalogs, tooling, and documentation**. No ISO, ROM, BIOS, or copyrighted game assets are included.

---

## لقطات من التعريب / Screenshots

| القائمة الرئيسية (`تعريب GAME-BOZZA`) | شاشة الخيارات بالعربية |
| :---: | :---: |
| ![Title & Main Menu](screenshots/01_title_game_bozza.png) | ![Options Menu](screenshots/03_options_menu_arabic.png) |

| الحوارات القصصية بالعربية (RTL) | قائمة الإيقاف المؤقت |
| :---: | :---: |
| ![Story Dialogue](screenshots/04_story_dialogue_arabic.png) | ![Pause Menu](screenshots/05_pause_menu_arabic.png) |

| واجهة المتاجر المُصلحة (UI Fix V3 — `لديك: 0`) | غرفة موساشي (بعد 20 دورة استقرار) |
| :---: | :---: |
| ![Shop UI V3 Fixed](screenshots/06_shop_ui_v3_fixed.png) | ![Musashi Room V3](screenshots/07_musashi_room_v3.png) |

| القائمة الرئيسية (النسخة الكاملة) | رسومية نقطة الحفظ المعرّبة (`نقطة الحفظ` — 24 نسخة) |
| :---: | :---: |
| ![Main Menu](screenshots/02_main_menu_arabic.png) | ![Checkpoint Arabic](screenshots/08_checkpoint_arabic.png) |

---

## تحميل الباتشات / Download Patches

- **التحميل المباشر من الإصدار الرسمي:** [GitHub Release `v3.1-ps3-compat`](https://github.com/gn754061-design/musashi-samurai-legend-arabic/releases/tag/v3.1-ps3-compat)
- جميع ملفات `.xdelta` تُطبَّق مباشرة على النسخة الأمريكية الأصلية النظيفة (`MUSASHI_SLUS-20983.iso`) وتم التحقق من مطابقتها **100% Round-Trip**.

### 1. الباتش الرئيسي الشامل (Master All-in-One — موصى به)
| الملف | الوصف | الحجم | SHA-1 للنسخة الناتجة |
|---|---|---|---|
| [`patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta`](patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta) | **الباقة الكاملة:** التعريب العربي الكامل (4,829 نص) + خط عربي متناسب V2 + أكثر من 159 رسومية معرّبة (بما فيها 24 نسخة من `نقطة الحفظ`) + `تعريب GAME-BOZZA` + إصلاحات الواجهة والمتاجر V1/V2/V3 + الكاميرا الحديثة + إلغاء القفز V1 + الركض الحديث L3 V1 + نقاط العودة الذكية V1 + إصلاحات استقرار الذاكرة وحماية كاميرا غرفة موساشي (بحد الذاكرة الأصلي `0x01FC0000`) | `6.52 MiB` | `b5a70f2aaca5995d0f91c307350e1f618af21ca9` |

### 2. الباتشات المفصّلة لكل إضافة (Modular Standalone Patches)
| # | الملف | الإضافة | الحجم | SHA-1 للنسخة الناتجة |
|---|---|---|---|---|
| 01 | [`01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta`](patches/01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta) | **التعريب العربي فقط (لعب أصلي 100%):** الترجمة الكاملة + الخط + الرسوميات + `GAME-BOZZA` + إصلاحات الواجهة V1/V2/V3 + إصلاحات الاستقرار (دون تعديلات أسلوب اللعب) | `6.52 MiB` | `c151737182102822013980b8e88c4081dfaf59cc` |
| 02 | [`02_Modern_Camera_Standalone.xdelta`](patches/02_Modern_Camera_Standalone.xdelta) | **الكاميرا الحديثة (Modern Camera):** تعديل محوري العصا اليمنى (`CPlayer::exeCamRStick`) | `6.4 KB` | `255bc5c1e6c21e339430c605e89ab06f96bd4c9c` |
| 03 | [`03_Jump_Cancel_V1_Standalone.xdelta`](patches/03_Jump_Cancel_V1_Standalone.xdelta) | **إلغاء القفز (Jump Cancel V1):** إمكانية إلغاء أنيميشن الهجوم بالقفز لاستجابة قتالية أسرع | `6.6 KB` | `5ebd1e64afe1dde00c819fc72d46f0298bc3b8f4` |
| 04 | [`04_Modern_Sprint_V1_Standalone.xdelta`](patches/04_Modern_Sprint_V1_Standalone.xdelta) | **الركض الحديث (Modern Sprint V1):** تفعيل/إلغاء الركض السريع (`1.5x`) بضغطة `L3` | `6.8 KB` | `6ac88c042003afb987bc56907b38b9af86168856` |
| 05 | [`05_Modern_Respawn_V1_Standalone.xdelta`](patches/05_Modern_Respawn_V1_Standalone.xdelta) | **نقاط العودة الذكية (Modern Respawn V1):** حفظ نقطة عودة تلقائية عند دخول كل منطقة فرعية مع الحفاظ على بلورات الحفظ الأصلية | `6.6 KB` | `6c10e6b3bce921b34e3b890811ad11ecbcfd5b63` |
| 06 | [`06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta`](patches/06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta) | **إصلاحات الاستقرار (Stability Fixes):** إصلاح `CMemMan::reconstituteHeap()` + حماية `CCamera::lookAt()` لغرفة موساشي (مع الحفاظ على حد الذاكرة الأصلي `0x01FC0000`) | `6.6 KB` | `5fbb80ab268edef2d4f013c035f5bae974ab29d9` |

### 3. ملفات `.pnach` المعيارية لمحاكي PCSX2 (`pnach/`)
للراغبين في دمج أو تفعيل/تعطيل أي إضافة بشكل مستقل فوق باتش `01_Arabic_Localization_Only` أو فوق النسخة الإنجليزية:
- [`pnach/02_Modern_Camera.pnach`](pnach/02_Modern_Camera.pnach)
- [`pnach/03_Jump_Cancel_V1.pnach`](pnach/03_Jump_Cancel_V1.pnach)
- [`pnach/04_Modern_Sprint_V1.pnach`](pnach/04_Modern_Sprint_V1.pnach)
- [`pnach/05_Modern_Respawn_V1.pnach`](pnach/05_Modern_Respawn_V1.pnach)
- [`pnach/06_Stability_Fixes_Heap_And_Room_Camera.pnach`](pnach/06_Stability_Fixes_Heap_And_Room_Camera.pnach)

---

## النسخة الأصلية المطلوبة / Required Base ISO

- **Title:** Musashi: Samurai Legend (USA — `SLUS-20983`)
- **Size:** `1,829,896,192` bytes
- **SHA-1:** `25a6962c146be6a10a5fe800cef0d4b930b21708`
- **SHA-256:** `529671ffe91be25e723edeb3fc3b36b9dd0be11a3ef6c446eb678a0dd0360411`

## طريقة تطبيق الباتش / How to Apply

### 1. عبر واجهة رسومية (Delta Patcher / xdeltaUI)
1. افتح **[Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases)**.
2. في خانة **Original file** اختر نسختك الأصلية النظيفة `MUSASHI_SLUS-20983.iso`.
3. في خانة **XDelta patch** اختر الباتش المطلوب (مثلاً `patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta`).
4. اضغط **Apply patch**.

### 2. عبر سطر الأوامر (`xdelta3`)
```bash
xdelta3 -d -s MUSASHI_SLUS-20983.iso patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta MUSASHI_ARABIC_MASTER.iso
```

---

## أبرز المميزات والتفاصيل التقنية / Highlights

- **تعريب شامل:** 4,829 نصاً (القوائم، القصة، الحوارات، المتاجر، الحلبة، بطاقة الذاكرة، وحوارات أليجي بصيغة مستقلة عن العدد) مُطبَّقة على جميع نسخ القرص المتكررة.
- **خط عربي متناسب V2 (`SLUS_209.83`):** 139 شكلاً عربياً متصلاً + ربط لام-ألف + جدول عرض متناسب مدمج دون توسيع للقرص.
- **تعريب الرسوميات (159+ خامة TIM2):** شاشة البداية (`تعريب GAME-BOZZA`)، الحلبة، النهاية، الشاشات التعليمية، وجميع النسخ الـ 24 من رسومية `نقطة الحفظ` (`EF2230.EVT` + `EF2230.RTM`).
- **إصلاحات الواجهة والمتاجر V3:** إصلاح تداخل قوائم المتاجر وظهور أحرف `W`/`X`، اختصار الملكية إلى `لديك: %d`، إصلاح تأكيد شراء المعدات (`%#a` + محاذاة إحصائيات `قوة/دفاع/تركيز/حظ` بالترتيب العربي الصحيح).
- **الاستقرار والأمان:** الحفاظ الصارم على حد الذاكرة الأصلي (`0x01FC0000`) + إصلاح `CMemMan::reconstituteHeap()` + حماية `CCamera::lookAt()` لغرفة موساشي (مُختبرة لـ 20 دورة دخول/خروج بدون أي تسريب ذاكرة أو أخطاء).
  - *(حالة الفحص: مجتاز بالكامل على PCSX2؛ اختبار جهاز PS2 الحقيقي لا يزال `PENDING`.)*

---

## هيكل المستودع / Repository Structure

```text
musashi-samurai-legend-arabic/
├── patches/                      # Master + 6 standalone modular .xdelta patches (100% verified)
├── pnach/                        # 5 modular PCSX2 .pnach files
├── screenshots/                  # repo_banner.png + 8 clean live PCSX2 showcase screenshots
├── translations/                 # 41 Arabic JSON catalogs, glossary.json, STYLE_GUIDE_AR.md
├── tools/                        # LZ84, CTD, TIM2, Arabic encoder, patch builders & QA scripts
├── docs/                         # ROMHACK.md + full UI Fix V3, stability, sprint & respawn reports
├── PATCH_VERIFICATION_REPORT.md  # Full round-trip hash verification report
├── CHECKSUMS_SHA256.txt          # SHA-256 checksums for all patches
├── DEJAVU_FONT_LICENSE.txt       # DejaVu font license
└── LICENSE                       # MIT License
```

## التراخيص / Licenses
- الأدوات البرمجية والترجمة والوثائق مرخّصة تحت [MIT License](LICENSE).
- خط DejaVu مستخدم وفق رخصته المرفقة في [DEJAVU_FONT_LICENSE.txt](DEJAVU_FONT_LICENSE.txt).
