# Musashi: Samurai Legend (SLUS-20983) — Modern Respawn V1 Patch Map

Executable: `SLUS_209.83` (ISO Offset `0x6BA41800`, `file_offset = VA - 0x000FF000`, `PT_LOAD[0]` `0x00100000` `RWE`).

| Patch Region | EE VA Range | ELF Offset | Size | Original Bytes | Patched Purpose |
|---|---|---|---|---|---|
| Hook 1 (`CGame::preSetupAtel`) | `0x0024EF3C..0x0024EF43` | `0x14FF3C` | 8 B | `12200004 3C02002E` | `j 0x003AB000; nop` |
| Hook 2 (`CGame::setAreaScene`) | `0x0024E798..0x0024E79F` | `0x14F798` | 8 B | `10400005 0200302D` | `j 0x003AB080; nop` |
| Cave 1 (Auto-Anchor Guard) | `0x003AB000..0x003AB04F` | `0x2AC000` | 80 B | All `0x00` | Area 1–6 sub-area/boss auto-anchor (`cur != anchor`, excl. Area 0/7 & RideAndSlash) |
| Cave 2 (`prev_scene` + Sprint Reset) | `0x003AB080..0x003AB0D3` | `0x2AC080` | 84 B | All `0x00` | Clears `g_sprint_active` (`0x003AB5F0 = 0`), preserves `prev_scene` on non-crystal Area 1–6 retakes |
