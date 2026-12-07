# Phase 8 — Memory Budget

- **Executable Segment:** `PT_LOAD[0]` (`0x00100000`, `RWE`, `FileSiz = 0x2D0990`, `MemSiz = 0x5B3A3C`).
- **Allocated Code Cave:** `0x003AB000..0x003AB1FF` (`512` bytes reserved; ~`180` bytes used) inside `.sndata` (`0x003AA000..0x003AB37F`, `4,992` bytes verified all-zero).
- **Dynamic Heap Overhead:** `0` bytes (reuses native `CGameWork::backup()` / `CCollUtil::_backupChipStatus()` static buffers).
- **Save Data Overhead:** `0` bytes (Memory Card format 100% unchanged).
- **Audio / IOP Overhead:** `0` bytes (zero audio modifications).
