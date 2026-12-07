# Musashi: Samurai Legend (SLUS-20983) — Patch Verification Report (V3 Final)

## Expected Source ISO (Clean Retail USA Dump)
- **Filename:** `MUSASHI_SLUS-20983.iso`
- **Size:** `1,829,896,192` bytes
- **SHA-1:** `25a6962c146be6a10a5fe800cef0d4b930b21708`
- **SHA-256:** `529671ffe91be25e723edeb3fc3b36b9dd0be11a3ef6c446eb678a0dd0360411`

## Verified xdelta3 Patch Suite (100% Round-Trip Verified)

| Patch File | Size | Patch SHA-256 (prefix) | Resulting ISO SHA-1 | Round-Trip |
|---|---:|---|---|---|
| `00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta` | 6,835,989 B | `6ee83a74a896ba61...` | `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2` | **PASS (100%)** |
| `01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta` | 6,835,365 B | `e6d8e3251d6d76d4...` | `03a47b1c37692b301cb0b7474723f2772d425961` | **PASS (100%)** |
| `02_Modern_Camera_Standalone.xdelta` | 6,402 B | `8300d06015fcc2f5...` | `255bc5c1e6c21e339430c605e89ab06f96bd4c9c` | **PASS (100%)** |
| `03_Jump_Cancel_V1_Standalone.xdelta` | 6,573 B | `4225b48ca6e1d9c7...` | `5ebd1e64afe1dde00c819fc72d46f0298bc3b8f4` | **PASS (100%)** |
| `04_Modern_Sprint_V1_Standalone.xdelta` | 6,816 B | `648a54323e2b348b...` | `d5953871cc71f93777431de847bc3797f27c3d6e` | **PASS (100%)** |
| `05_Modern_Respawn_V1_Standalone.xdelta` | 6,619 B | `f87fc5f795a03e70...` | `5080f81bb0cb3cfd994608666be9fb8fde521d57` | **PASS (100%)** |
| `06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta` | 6,602 B | `947f0c979bd2d10c...` | `5fbb80ab268edef2d4f013c035f5bae974ab29d9` | **PASS (100%)** |

## Full Patch Descriptions & Resulting ISO Hashes

### `00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta`
- **Contents:** MASTER ALL-IN-ONE: Full Arabic Localization + Graphics + GAME-BOZZA + UI Fix V1/V2/V3 + Modern Camera + Jump Cancel V1 + Modern Sprint V1 + Modern Respawn V1 + Stability Fixes
- **Patch Size:** `6,835,989` bytes
- **Patch SHA-256:** `6ee83a74a896ba6174d5a984debfee2c4c7e951439c3e7f9ce22fe1e38b2b0f5`
- **Resulting ISO SHA-1:** `2b9a7cf4266c8d4d4d8d87d54e70248dfa1250f2`
- **Resulting ISO SHA-256:** `ccd5e74d7d0889b9b057edc67f119570b18f699e8de55a99fea0b0147d890a51`

### `01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta`
- **Contents:** Arabic Localization Only (4,829 strings, Arabic V2 Font, 159+ Graphics, GAME-BOZZA, UI Fix V1/V2/V3, Stability Fixes — Vanilla Gameplay)
- **Patch Size:** `6,835,365` bytes
- **Patch SHA-256:** `e6d8e3251d6d76d4afd3465f4245b1628313c96862d5061507c724b89f477b7e`
- **Resulting ISO SHA-1:** `03a47b1c37692b301cb0b7474723f2772d425961`
- **Resulting ISO SHA-256:** `41eb728116bf5830def6d57c7d3c129715a7dab2ca989a8b2942a789df0c6ff1`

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
- **Patch Size:** `6,816` bytes
- **Patch SHA-256:** `648a54323e2b348b5814ab019cd5d3b4920fbdc577062c9d83260c2be2d51333`
- **Resulting ISO SHA-1:** `d5953871cc71f93777431de847bc3797f27c3d6e`
- **Resulting ISO SHA-256:** `b6bc2d8af2f2696f06a3550837134164bbb5ddb3f16f75f0e0359e3f67c592e1`

### `05_Modern_Respawn_V1_Standalone.xdelta`
- **Contents:** Standalone Modern Respawn V1 (smart area-entry checkpoints)
- **Patch Size:** `6,619` bytes
- **Patch SHA-256:** `f87fc5f795a03e704bdf65906df1a20dcd9c9f8975fd0cb06a9b202f4dacda54`
- **Resulting ISO SHA-1:** `5080f81bb0cb3cfd994608666be9fb8fde521d57`
- **Resulting ISO SHA-256:** `62b7d69f446584c5acded288f33733874b96ad735314328a0475d340fab60eda`

### `06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta`
- **Contents:** Standalone Stability Fixes (CMemMan::reconstituteHeap + CCamera::lookAt Musashi's Room guard, original 0x01FC0000 heap limit)
- **Patch Size:** `6,602` bytes
- **Patch SHA-256:** `947f0c979bd2d10cb7d1fa61b1792374a1c5d7d26b40e49f006e30a83a519e53`
- **Resulting ISO SHA-1:** `5fbb80ab268edef2d4f013c035f5bae974ab29d9`
- **Resulting ISO SHA-256:** `e3daafcb1cf3db54c66514837c52386e2ca592e50f3d70d20936944beb625cae`
