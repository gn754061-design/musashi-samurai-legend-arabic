# Arabic Dynamic Count-Independent Dialogue Fix & Hosomaki Audit (`SLUS-20983`)

## 1. Elgie Rescue-Count Dialogue (`SY1012.CTD:ct001110.ctd`, 2 Disc Copies)
### Problem (`media_1796616907373_e2a667fd.jpg`)
Previously, Elgie's fortune-telling lines used `أرى [0xF950]%x[0xF941] محتجزين في [الموقع].`, which is grammatically ungrammatical in Arabic when `%x == 1` (`أرى 1 محتجزين`) or `%x == 2` (`أرى 2 محتجزين`).

### Count-Independent Arabic Solution (All 5 Locations)
Replaced all 5 Elgie rescue-count entries in `G000_SY1012_CTD_bb2c5cca.json` and fanned out to **both EN disc copies** (`G000 m1012 rec 1 @ 0x15341800` and `G100 m111 rec 21 @ 0x46620000`), preserving `[0xF950]%x[0xF941]` (red number highlight) and clean speech-bubble line breaks:

| Entry | Location | New Count-Independent Arabic | Valid for 1, 2, 3..10, 11+? |
|---|---|---|---|
| `ct001110[0007]` | Wellspring Woods / Nebulium Tower | `أليجي:\nعدد المحتجزين في غابة الينبوع\nأو برج النيبوليوم: [0xF950]%x[0xF941]` | Yes (all counts) |
| `ct001110[0008]` | Roquefort Mine | `أليجي:\nعدد المحتجزين في\nمنجم روكفور: [0xF950]%x[0xF941]` | Yes (all counts) |
| `ct001110[0009]` | Mt. Terroir | `أليجي:\nعدد المحتجزين في\nجبل تيروار: [0xF950]%x[0xF941]` | Yes (all counts) |
| `ct001110[0010]` | Picodon Jungle | `أليجي:\nعدد المحتجزين في\nأدغال بيكودون: [0xF950]%x[0xF941]` | Yes (all counts) |
| `ct001110[0011]` | Mouna Temple | `أليجي:\nعدد المحتجزين في\nمعبد مونا: [0xF950]%x[0xF941]` | Yes (all counts) |

## 2. Hosomaki Dialogue Review (`media_1796616907331_70cb8c7a.jpg`)
- **Location:** `SY1000.CTD:ct210010.ctd[0083]`
- **Text:** `هوسوماكي:\nشكراً لإنقاذي! عليّ العودة\nلصنع [0xF950]كرات الأرز[0xF941] المحشوة.`
- **Audit Verdict:** Clean grammar, centered inside speech bubble, generous margins, zero clipping, red highlight `[0xF950]كرات الأرز[0xF941]` intact. **Left untouched (no defect).**
