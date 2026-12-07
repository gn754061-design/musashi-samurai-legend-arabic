# Phase 2 — Checkpoint Data Format (`CGameWork::backup` / `rollback`)

## `CWorkUnit` Backup & Rollback Layout
`CGameWork::backup()` (`0x00252610`) and `CGameWork::rollback()` (`0x00252780`) operate on 6 `CWorkUnit` arrays (2 groups x [Int, Byte, Flag]) plus `m_pMCWork`:

| Unit Index | Group / Type | Backup Size (`0x002DD2E0`) | Rollback Size (`0x002DD2F8`) | Preserved Tail (Not Rolled Back) |
|---|---|---|---|---|
| 0 | Group 0 Int | `2048` | `1792` | `256` persistent entries |
| 1 | Group 0 Byte | `768` | `640` | `128` persistent entries |
| 2 | Group 0 Flag | `256` | `224` | `32` persistent entries |
| 3 | Group 1 Int | `1024` | `896` | `128` persistent entries |
| 4 | Group 1 Byte | `384` | `320` | `64` persistent entries |
| 5 | Group 1 Flag | `128` | `112` | `16` persistent entries |
| MCWork | `0x002DD2D8` -> `0x002DD2DC` | `0x1B0` bytes (432 B) | `0x1B0` bytes (432 B) | Full player/inventory snapshot |

- **Memory Card Save Format:** Completely untouched. `CGameWork::backup()` / `rollback()` operate strictly in volatile PS2 EE RAM.
- **Crucial Observation:** `CGameWork(1, 0)` (`prev_scene`) is Group 1 Int slot `0` (`< 896`), so it **IS** saved by `CGameWork::backup()` and **IS** restored by `CGameWork::rollback()`!
