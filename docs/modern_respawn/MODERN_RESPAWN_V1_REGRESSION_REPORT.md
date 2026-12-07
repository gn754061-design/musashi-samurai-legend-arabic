# Musashi: Samurai Legend (SLUS-20983) — Modern Respawn V1 Regression Report

| Existing System | Verification Method | Status |
|---|---|---|
| Arabic Localization & Connected V2 Font | Patcher byte assertion (`0x003AB800`) + live Arabic Game Over / Continue UI screenshot | **PASS** |
| Localized Artwork & Loading Screen | 0 non-ELF bytes modified in ISO (all 159 archive records byte-identical to Sprint V1) | **PASS** |
| Modern Camera | Patcher byte assertion (`0x001CDCC4`, `0x001CDCD4`) + live camera integrity post-respawn | **PASS** |
| Jump Cancel V1 | Patcher byte assertion (`0x001DFEA8`, `0x003AB700`) + live post-respawn test (`state 4 -> 6`) | **PASS** |
| Modern Sprint V1 | Patcher byte assertion (`0x001DDC88..0x003AB5FF`) + live death-while-sprinting reset (`1 -> 0`) + post-respawn `1.500x` speed (`48.0 -> 72.0`) | **PASS** |
| Audio & Voice | 0 audio bytes modified (strict compliance) | **PASS** |
| Memory Card Save Format | 0 save-format bytes modified; `CGameWork::backup()` uses volatile RAM only | **PASS** |
