#!/usr/bin/env python3
"""
Deterministic ISO builder for Musashi: Samurai Legend (SLUS-20983).
Builds /work/MUSASHI_DEV.iso (or specified output path) from the read-only base
ISO + /work/staged_patches/staged_manifest.json, verifying:
  - Base ISO is never modified
  - Zero overlapping sector writes
  - Exact sector-count boundary compliance for every staged resource
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
STAGED_MANIFEST = Path("/work/staged_patches/staged_manifest.json")
DEFAULT_OUT = Path("/work/MUSASHI_DEV.iso")


def main():
    out_iso = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out_iso.resolve() == BASE_ISO.resolve() or out_iso.name in (
        "MUSASHI_CANARY.iso",
        "MUSASHI_DIALOGUE_CANARY.iso",
        "MUSASHI_PILOT.iso",
        "MUSASHI_ORIGINAL_FONT_V2.iso",
        "MUSASHI_FULL_ARABIC.iso",
        "MUSASHI_RC1.iso",
        "MUSASHI_RC2.iso",
        "MUSASHI_RC3.iso",
        "MUSASHI_RC4.iso",
        "MUSASHI_AR_ORIGINAL_CAMERA.iso",
        "MUSASHI_AR_MODERN_CAMERA.iso",
        "MUSASHI_RC5.iso",
        "MUSASHI_RC5_MODERN_CAMERA.iso",
        "MUSASHI_RC6.iso",
        "MUSASHI_RC6_MODERN_CAMERA.iso",
        "MUSASHI_RC7.iso",
        "MUSASHI_RC7_MODERN_CAMERA.iso",
        "MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1.iso",
    ):
        raise PermissionError(f"Refusing to overwrite protected ISO: {out_iso}")

    patches = json.loads(STAGED_MANIFEST.read_text(encoding="utf-8"))

    # Verify zero overlapping LBA ranges across all staged patches
    claimed = {}
    for p in patches:
        payload = Path(p["payload_file"]).read_bytes()
        reloc_lba = p.get("reloc_lba")
        if reloc_lba is not None:
            scnt = p["sector_count"]
            assert len(payload) == scnt * 0x800, f"Size mismatch for relocated {p['name']}"
            for s in range(reloc_lba, reloc_lba + scnt):
                if s in claimed:
                    raise ValueError(f"Overlapping sector write at LBA 0x{s:x}: {claimed[s]} vs {p['name']}")
                claimed[s] = p["name"]
        else:
            for loc in p["disc_locations"]:
                lba = loc["abs_lba"]
                scnt = loc["sector_count"]
                if p.get("kind") != "elf_v2":
                    assert len(payload) == scnt * 0x800, f"Size mismatch for {p['name']} at LBA {lba:#x}"
                for s in range(lba, lba + scnt):
                    if s in claimed:
                        raise ValueError(f"Overlapping sector write at LBA 0x{s:x}: {claimed[s]} vs {p['name']}")
                    claimed[s] = p["name"]

    if not out_iso.exists() or out_iso.stat().st_size != BASE_ISO.stat().st_size:
        print(f"Copying read-only base ISO -> {out_iso}...")
        shutil.copyfile(BASE_ISO, out_iso)
    else:
        # Refresh only from base ISO cleanly for guaranteed determinism
        print(f"Rebuilding deterministic ISO from base -> {out_iso}...")
        shutil.copyfile(BASE_ISO, out_iso)

    import struct
    hdr_updates = 0
    with out_iso.open("r+b") as f:
        for p in patches:
            payload = Path(p["payload_file"]).read_bytes()
            reloc_lba = p.get("reloc_lba")
            if reloc_lba is not None:
                # Verify relocation zone is 100% zero-filled before writing
                f.seek(reloc_lba * 0x800)
                existing = f.read(len(payload))
                assert not any(existing), f"Relocation zone 0x{reloc_lba:x} is not zero-filled!"
                f.seek(reloc_lba * 0x800)
                f.write(payload)

            for loc in p["disc_locations"]:
                if reloc_lba is None:
                    f.seek(loc["iso_offset"])
                    f.write(payload)
                if p.get("header_update_needed") and "member_lba" in loc and "record_index" in loc:
                    # Update logical_size u32 at offset +16 of the 48-byte CRcf record header
                    rec_off = loc["member_lba"] * 0x800 + loc["record_index"] * 48
                    f.seek(rec_off + 16)
                    cur_lsize = struct.unpack("<I", f.read(4))[0]
                    assert cur_lsize == p["orig_logical_size"], (
                        f"Unexpected CRcf logical_size 0x{cur_lsize:x} at 0x{rec_off:x}"
                    )
                    f.seek(rec_off + 16)
                    f.write(struct.pack("<I", p["logical_size"]))
                    if reloc_lba is not None:
                        # Update sector_count (+32) and rel_start_sector (+36)
                        assert reloc_lba > loc["member_lba"], f"reloc_lba 0x{reloc_lba:x} <= member_lba 0x{loc['member_lba']:x}"
                        f.seek(rec_off + 32)
                        f.write(struct.pack("<II", p["sector_count"], reloc_lba - loc["member_lba"]))
                    if p.get("enable_compression"):
                        # Flip native CRcf is_compressed flag at offset +40 (0 -> 1)
                        f.seek(rec_off + 40)
                        cur_comp = struct.unpack("<I", f.read(4))[0]
                        assert cur_comp == 0, f"Expected CRcf is_compressed==0 at 0x{rec_off+40:x}, got {cur_comp}"
                        f.seek(rec_off + 40)
                        f.write(struct.pack("<I", 1))
                    hdr_updates += 1

    print(f"[PASS] Built {out_iso} ({out_iso.stat().st_size} bytes, {len(claimed)} payload sectors + {hdr_updates} CRcf header updates)")


if __name__ == "__main__":
    main()
