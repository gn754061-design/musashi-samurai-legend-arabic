# Musashi: Samurai Legend (SLUS-20983) — Modern Respawn V1 Implementation Report

## Build Artifacts
- **Verified Base ISO (untouched):** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1.iso`
  - Size: `1,829,896,192` bytes | `SHA-1`: `f958c0655954b1fa5a19ec5dbffe7c6b64e0220b`
- **Output ISO:** `MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso`
  - Size: `1,829,896,192` bytes
  - `SHA-1`: `66513b883e95ea2613f8db6d266a4236a343551e`
  - `SHA-256`: `6937a828b7cdc40407fb0c2a4376742f56c17e897f5b1826a6f3636f8eed6388`
- **Reproducible Patcher:** `/work/tools/apply_modern_respawn_v1.py`

## Patch Summary
- **Total Patched Bytes:** `180` bytes (`16` bytes in `.text` + `164` bytes in `.sndata` code cave `0x003AB000..0x003AB0D3`).
- **Preserved Features Verified by Patcher Assertions:**
  - Arabic V2 connected font & proportional metrics (`0x003AB800..0x003AB96B`)
  - Localized artwork & loading screen (all 159 archive records untouched)
  - Modern Camera (`0x001CDCC4`, `0x001CDCD4`)
  - Jump Cancel V1 (`0x001DFEA8`, `0x003AB700..0x003AB7C3`)
  - Modern Sprint V1 (`0x001DDC88`, `0x001CE0EC`, `0x001DFB1C`, `0x002725EC`, `0x003AB380..0x003AB5FF`)
  - Audio & Memory Card save format (0 bytes modified)
