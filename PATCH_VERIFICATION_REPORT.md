# Musashi: Samurai Legend (SLUS-20983) — Patch Verification Report (V3 Final)

## Expected Source ISO (Clean Retail USA Dump)
- **Filename:** `MUSASHI_SLUS-20983.iso`
- **Size:** `1,829,896,192` bytes
- **SHA-1:** `25a6962c146be6a10a5fe800cef0d4b930b21708`
- **SHA-256:** `529671ffe91be25e723edeb3fc3b36b9dd0be11a3ef6c446eb678a0dd0360411`

## Verified xdelta3 Patch Suite (100% Round-Trip Verified)

| Patch File | Size | Patch SHA-256 (prefix) | Resulting ISO SHA-1 | Round-Trip |
|---|---:|---|---|---|
| `00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta` | 6,836,001 B | `f7739a9e1b405a07...` | `b5a70f2aaca5995d0f91c307350e1f618af21ca9` | **PASS (100%)** |
| `01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta` | 6,835,370 B | `97dc09bfe7410b34...` | `c151737182102822013980b8e88c4081dfaf59cc` | **PASS (100%)** |
| `02_Modern_Camera_Standalone.xdelta` | 6,402 B | `8300d06015fcc2f5...` | `255bc5c1e6c21e339430c605e89ab06f96bd4c9c` | **PASS (100%)** |
| `03_Jump_Cancel_V1_Standalone.xdelta` | 6,573 B | `4225b48ca6e1d9c7...` | `5ebd1e64afe1dde00c819fc72d46f0298bc3b8f4` | **PASS (100%)** |
| `04_Modern_Sprint_V1_Standalone.xdelta` | 6,804 B | `7303cc59deeaa119...` | `6ac88c042003afb987bc56907b38b9af86168856` | **PASS (100%)** |
| `05_Modern_Respawn_V1_Standalone.xdelta` | 6,619 B | `5c07964e57c311b9...` | `6c10e6b3bce921b34e3b890811ad11ecbcfd5b63` | **PASS (100%)** |
| `06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta` | 6,602 B | `947f0c979bd2d10c...` | `5fbb80ab268edef2d4f013c035f5bae974ab29d9` | **PASS (100%)** |

## Full Patch Descriptions & Resulting ISO Hashes

### `00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta`
- **Contents:** MASTER ALL-IN-ONE: Full Arabic Localization + Graphics + GAME-BOZZA + UI Fix V1/V2/V3 + Modern Camera + Jump Cancel V1 + Modern Sprint V1 + Modern Respawn V1 + Stability Fixes
- **Patch Size:** `6,836,001` bytes
- **Patch SHA-256:** `f7739a9e1b405a07a0d6388ff082a66ee7ecddee6be1e2dbc959cddc7d5ef23f`
- **Resulting ISO SHA-1:** `b5a70f2aaca5995d0f91c307350e1f618af21ca9`
- **Resulting ISO SHA-256:** `9c2760088236af1f9d669d48e23a133ffc1517077d656b08216c4b139e8c95a9`

### `01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta`
- **Contents:** Arabic Localization Only (4,829 strings, Arabic V2 Font, 159+ Graphics, GAME-BOZZA, UI Fix V1/V2/V3, Stability Fixes — Vanilla Gameplay)
- **Patch Size:** `6,835,370` bytes
- **Patch SHA-256:** `97dc09bfe7410b34aebcbfcd6d148243dba3717b99d250c7f83fa75f2196455e`
- **Resulting ISO SHA-1:** `c151737182102822013980b8e88c4081dfaf59cc`
- **Resulting ISO SHA-256:** `a990852013f85e03369eaf4d595c895babd231ff3e281da64b9b8b046293c949`

### `02_Modern_Camera_Standalone.xdelta`
- **Contents:** Standalone Modern Camera Controls (right-stick axis modernization)
- **Patch Size:** `6,402` bytes
- **Patch SHA-256:** `8300d06015fcc2f5489b105fc83ca70b34bb581be52ecbef25d91e7df26748ad`
- **Resulting ISO SHA-1:** `255bc5c1e6c21e339430c605e89ab06f96bd4c9c`
- **Resulting ISO SHA-256:** `93db605b1ebee3f0b5811dfbf494b6b8392173fa8cc23a04382d765af94aa182`

### `03_Jump_Cancel_V1_Standalone.xdelta`
- **Contents:** Standalone Jump Cancel V1 (attack-to-jump cancel)
- **Patch Size:** `6,573` bytes
- **Patch SHA-256:** `4225b48ca6e1d9c7791690e2c0cdcef60e22bd823a7d47310c59e375a2a52b39`
- **Resulting ISO SHA-1:** `5ebd1e64afe1dde00c819fc72d46f0298bc3b8f4`
- **Resulting ISO SHA-256:** `106501145d20632ccfc0abecf001dfda4d3653a2e1d45d082cb644928bc03c93`

### `04_Modern_Sprint_V1_Standalone.xdelta`
- **Contents:** Standalone Modern Sprint V1 (L3 toggle 1.5x sprint)
- **Patch Size:** `6,804` bytes
- **Patch SHA-256:** `7303cc59deeaa1197d5a9ce748349b780984d083ee333f2e87b2311b754a54d6`
- **Resulting ISO SHA-1:** `6ac88c042003afb987bc56907b38b9af86168856`
- **Resulting ISO SHA-256:** `715587d2f35f97c6ce59afe8d20548a929fc28ba4b2f869e23ec7ffdc6d2759c`

### `05_Modern_Respawn_V1_Standalone.xdelta`
- **Contents:** Standalone Modern Respawn V1 (smart area-entry checkpoints)
- **Patch Size:** `6,619` bytes
- **Patch SHA-256:** `5c07964e57c311b92578f05ea46a9aa3019bb441edd13974ba12ff7a76a97133`
- **Resulting ISO SHA-1:** `6c10e6b3bce921b34e3b890811ad11ecbcfd5b63`
- **Resulting ISO SHA-256:** `ef8e5196385195ef5618b0710109fb2b2758fc6738fcc141d1bd721aff01cb20`

### `06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta`
- **Contents:** Standalone Stability Fixes (CMemMan::reconstituteHeap + CCamera::lookAt Musashi's Room guard, original 0x01FC0000 heap limit)
- **Patch Size:** `6,602` bytes
- **Patch SHA-256:** `947f0c979bd2d10cb7d1fa61b1792374a1c5d7d26b40e49f006e30a83a519e53`
- **Resulting ISO SHA-1:** `5fbb80ab268edef2d4f013c035f5bae974ab29d9`
- **Resulting ISO SHA-256:** `e3daafcb1cf3db54c66514837c52386e2ca592e50f3d70d20936944beb625cae`
