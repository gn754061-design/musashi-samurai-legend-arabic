# Musashi: Samurai Legend (PS2 — SLUS-20983) — التعريب العربي الكامل والتحسينات الحديثة

> **تعريب GAME-BOZZA** — تعريب عربي كامل واحترافي للعبة **Musashi: Samurai Legend** على جهاز PlayStation 2 (النسخة الأمريكية `SLUS-20983`) مع باتش ماستر شامل وباتشات مفصّلة لكل إضافة، جميعها مفحوصة ومطابقة بنسبة 100% عبر `xdelta3`.
>
> **Patch Only — No Copyrighted Game Data:** This repository distributes **only binary delta patches (`.xdelta`), PCSX2 `.pnach` patches, original translation catalogs, tooling, and documentation**. No ISO, ROM, BIOS, or copyrighted game assets are included.

---

## الباتشات المتوفرة (`patches/` و `pnach/`)

جميع ملفات `.xdelta` تُطبَّق مباشرة على النسخة الأمريكية الأصلية النظيفة (`MUSASHI_SLUS-20983.iso`) وتم التحقق من مطابقتها **100% Byte-for-Byte (Round-Trip Verified)**:

### 1. الباتش الرئيسي الشامل (Master All-in-One)
| الملف | الوصف | الحجم | SHA-1 للنسخة الناتجة |
|---|---|---|---|
| [`patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta`](patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta) | **الباقة الكاملة (موصى بها):** التعريب العربي الكامل (4,829 نص) + خط عربي متناسب V2 + أكثر من 159 رسومية معرّبة (بما فيها 24 نسخة من `نقطة الحفظ`) + `تعريب GAME-BOZZA` + إصلاحات الواجهة والمتاجر V1/V2/V3 + الكاميرا الحديثة + إلغاء القفز V1 + الركض الحديث L3 V1 + نقاط الحفظ الذكية V1 + إصلاحات استقرار الذاكرة وحماية كاميرا غرفة موساشي (مع الحفاظ على الحد الأصلي للذاكرة `0x01FC0000`) | `6.52 MiB` | `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2` |

### 2. الباتشات المفصّلة لكل إضافة (Modular Standalone Patches)
كل باتش أدناه مستقل تماماً ويمكن تطبيقه مباشرة على النسخة الأصلية النظيفة:

| # | الملف | الإضافة | الحجم | SHA-1 للنسخة الناتجة |
|---|---|---|---|---|
| 01 | [`01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta`](patches/01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta) | **التعريب العربي فقط (أسلوب لعب أصلي 100%):** الترجمة الكاملة + الخط + الرسوميات + `GAME-BOZZA` + إصلاحات الواجهة V1/V2/V3 + إصلاحات الاستقرار (دون تعديلات الكاميرا/القفز/الركض/نقاط الحفظ) | `6.52 MiB` | `03a47b1c37692b301cb0b7474723f2772d425961` |
| 02 | [`02_Modern_Camera_Standalone.xdelta`](patches/02_Modern_Camera_Standalone.xdelta) | **الكاميرا الحديثة (Modern Camera):** تعديل محوري عصا التحكم اليمنى (`CPlayer::exeCamRStick`) لتوافق الألعاب الحديثة | `6.4 KB` | `255bc5c1e6c21e339430c605e89ab06f96bd4c9c` |
| 03 | [`03_Jump_Cancel_V1_Standalone.xdelta`](patches/03_Jump_Cancel_V1_Standalone.xdelta) | **إلغاء القفز (Jump Cancel V1):** إمكانية إلغاء أنيميشن الهجوم بالقفز لاستجابة قتالية أسرع | `6.6 KB` | `5ebd1e64afe1dde00c819fc72d46f0298bc3b8f4` |
| 04 | [`04_Modern_Sprint_V1_Standalone.xdelta`](patches/04_Modern_Sprint_V1_Standalone.xdelta) | **الركض الحديث (Modern Sprint V1):** تفعيل/إلغاء الركض السريع (`1.5x`) بضغطة `L3` | `6.8 KB` | `d5953871cc71f93777431de847bc3797f27c3d6e` |
| 05 | [`05_Modern_Respawn_V1_Standalone.xdelta`](patches/05_Modern_Respawn_V1_Standalone.xdelta) | **نقاط العودة الذكية (Modern Respawn V1):** حفظ نقطة عودة تلقائية عند دخول كل منطقة فرعية مع الحفاظ الكامل على بلورات الحفظ الأصلية | `6.6 KB` | `5080f81bb0cb3cfd994608666be9fb8fde521d57` |
| 06 | [`06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta`](patches/06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta) | **إصلاحات الاستقرار (Stability Fixes):** إصلاح `CMemMan::reconstituteHeap()` (منع تجمد التحميل وانهيار `m_pMallocPrev`) + حماية `CCamera::lookAt()` (منع شاشة غرفة موساشي الزرقاء) مع الحفاظ على حد الذاكرة الأصلي `0x01FC0000` | `6.6 KB` | `5fbb80ab268edef2d4f013c035f5bae974ab29d9` |

### 3. ملفات `.pnach` المعيارية لمحاكي PCSX2 (`pnach/`)
للراغبين في تفعيل/تعطيل أي إضافة بشكل مستقل فوق باتش `01_Arabic_Localization_Only` (أو فوق النسخة الإنجليزية الأصلية):
- `pnach/02_Modern_Camera.pnach`
- `pnach/03_Jump_Cancel_V1.pnach`
- `pnach/04_Modern_Sprint_V1.pnach`
- `pnach/05_Modern_Respawn_V1.pnach`
- `pnach/06_Stability_Fixes_Heap_And_Room_Camera.pnach`

---

## النسخة الأصلية المطلوبة (Expected Retail Source ISO)
- **Game:** Musashi: Samurai Legend (USA — `SLUS-20983`)
- **Size:** `1,829,896,192` bytes
- **SHA-1:** `25a6962c146be6a10a5fe800cef0d4b930b21708`
- **SHA-256:** `529671ffe91be25e723edeb3fc3b36b9dd0be11a3ef6c446eb678a0dd0360411`

## طريقة تطبيق الباتش (How to Apply)

### باستخدام Delta Patcher (واجهة رسومية - Windows/Linux/macOS)
1. افتح **Delta Patcher** (أو `xdeltaUI`).
2. في خانة **Original file** اختر نسختك الأصلية `MUSASHI_SLUS-20983.iso`.
3. في خانة **XDelta patch** اختر الباتش المطلوب (مثلاً `patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta`).
4. اضغط **Apply patch**.

### باستخدام سطر الأوامر (`xdelta3`)
```bash
xdelta3 -d -s MUSASHI_SLUS-20983.iso patches/00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta MUSASHI_ARABIC_MASTER.iso
```

---

## أبرز المميزات والتحسينات (Highlights)
- **تعريب شامل:** 4,829 نصاً (القوائم، الحوارات، القصة، المتاجر، الحلبة، بطاقة الذاكرة، وحوارات أليجي بصيغة مستقلة عن العدد) عبر جميع نسخ القرص المتكررة.
- **خط عربي متناسب V2:** 139 شكلاً عربياً متصلاً + ربط لام-ألف + جدول عرض متناسب مدمج (`SLUS_209.83`) دون توسيع للقرص.
- **تعريب الرسوميات:** أكثر من 159 خامة TIM2 معرّبة بما فيها شاشة البداية (`تعريب GAME-BOZZA`)، الحلبة، النهاية، وجميع الـ 24 نسخة من رسومية `نقطة الحفظ` (`EF2230.EVT` + `EF2230.RTM`).
- **إصلاحات الواجهة والمتاجر V3:** إصلاح تداخل قوائم المتاجر وظهور أحرف `W`/`X`، اختصار الملكية إلى `لديك: %d`، إصلاح تأكيد شراء المعدات (`%#a` + محاذاة إحصائيات `قوة/دفاع/تركيز/حظ` بالترتيب العربي الصحيح).
- **الاستقرار والأمان:** الحفاظ الصارم على حد الذاكرة الأصلي (`0x01FC0000`) + إصلاح `CMemMan::reconstituteHeap()` + حماية `CCamera::lookAt()` (مُختبرة لـ 20 دورة دخول/خروج لغرفة موساشي بدون أي تسريب ذاكرة أو أخطاء).
  - *(حالة الفحص: مجتاز بالكامل على PCSX2؛ اختبار جهاز PS2 الحقيقي لا يزال `PENDING`.)*

---

## هيكل المستودع (Repository Layout)
- `patches/` — الباتش الماستر والباتشات الستة المفصّلة (`.xdelta`).
- `pnach/` — ملفات التعديل المعيارية لمحاكي PCSX2.
- `translations/` — كتالوجات الترجمة العربية (41 ملف JSON)، المسرد (`glossary.json`)، ودليل الأسلوب.
- `tools/` — جميع أدوات الاستخراج والضغط (LZ84)، التشكيل العربي، البناء، الفحص الآلي، ومراقبة الذاكرة.
- `docs/` — سجل المشروع الكامل (`ROMHACK.md`) وجميع تقارير التحليل والفحص (`ui_fix_v3/`, `full_game_memory_stability/`, `modern_respawn/`, `modern_sprint/`).
- `screenshots/` — لقطات تحقق بصرية من PCSX2.
- `PATCH_VERIFICATION_REPORT.md` و `CHECKSUMS_SHA256.txt` — تقرير وبصمات التحقق الكاملة.

## التراخيص (Licenses)
- الأدوات والترجمة والوثائق مرخّصة تحت رخصة [MIT License](LICENSE).
- خط DejaVu مستخدم وفق رخصته المرفقة في [DEJAVU_FONT_LICENSE.txt](DEJAVU_FONT_LICENSE.txt).
