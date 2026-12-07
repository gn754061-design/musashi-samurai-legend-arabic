# Phase 8 — Code Cave Map (`.sndata` Shared Patch Layout)

| VA Range | Size | Owner | Status |
|---|---|---|---|
| `0x003AA000..0x003AAFFF` | 4,096 B | Free (zeroed) | Unused |
| **`0x003AB000..0x003AB07F`** | **128 B** | **Modern Respawn V1 — Hook 1 (`preSetupAtel` auto-anchor)** | **Allocated** |
| **`0x003AB080..0x003AB13F`** | **192 B** | **Modern Respawn V1 — Hook 2 (`setAreaScene` `prev_scene` & Sprint reset)** | **Allocated** |
| `0x003AB140..0x003AB37F` | 576 B | Free (zeroed) | Unused |
| `0x003AB380..0x003AB5FF` | 640 B | Modern Sprint V1 (code + `g_sprint_active` @ `0x003AB5F0`) | Preserved |
| `0x003AB700..0x003AB7C3` | 196 B | Jump Cancel V1 | Preserved |
| `0x003AB800..0x003AB96B` | 364 B | Arabic V2 proportional font & glyph metrics | Preserved |
