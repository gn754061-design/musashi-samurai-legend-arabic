# Phase 3 — Regional Checkpoint Comparison (NTSC-U vs PAL / JP)

## Local Media Verification
Audit of `/roms`, `/roms/base`, `/roms/archive`, `/roms/incoming`, and `C:\Users\reva4\Desktop\game` confirmed that **only the NTSC-U ISO (`SLUS-20983`)** is present locally. No PAL (`SLES-53430`) or Japanese (`SLPM-65957`) ISO or executable is available for binary diffing.

## Verification Status
- **NTSC-U (`SLUS-20983`):** Fully disassembled and verified (`preSetupAtel`, `setAnchor`, `retake`, `setAreaScene`, `CCheckPoint`).
- **PAL / JP Binary Comparison:** **Not performed** (no local PAL/JP dumps available). Modern Respawn V1 is engineered directly from verified `SLUS-20983` native symbols and runtime behavior rather than unverified regional assumptions.
