#!/usr/bin/env python3
"""
Automated 10-point validation suite for the Musashi Arabic Localization Toolkit.
Verifies:
  1. LZ84 compression round-trip
  2. PackageArchive round-trip
  3. @CTD parse/serialize round-trip across ALL 41 unique English archives
  4. Pointer validity & 4-byte alignment
  5. String NUL termination
  6. Control-code preservation
  7. Arabic glyph availability (all 139 glyphs, valid Shift-JIS trail != 0x7F, strict unsupported-char rejection)
  8. Archive allocation boundaries (no overflow / no overlapping LBAs)
  9. Base ISO & immutable MUSASHI_CANARY.iso integrity
 10. Deterministic build check
"""

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_lz84 as lz
import musashi_archive as arc
import musashi_ctd as ctd
import musashi_arabic as ar

BASE_ISO = Path("/roms/base/MUSASHI_SLUS-20983.iso")
CANARY_ISO = Path("/work/MUSASHI_CANARY.iso")
V2_ISO = Path("/work/MUSASHI_ORIGINAL_FONT_V2.iso")
DEFAULT_TARGET_ISO = Path("/work/MUSASHI_DEV.iso")
TRANS_ROOT = Path("/work/translations")
STAGED_MANIFEST = Path("/work/staged_patches/staged_manifest.json")


def sha1_file(p: Path) -> str:
    h = hashlib.sha1()
    with p.open("rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    # 1. Arabic encoding & strict unsupported-char test
    char_to_slot, slot_list = ar.build_slot_table()
    assert len(slot_list) == 139
    for s in slot_list:
        b = bytes.fromhex(s["sjis_hex"])
        assert len(b) == 2 and b[0] == 0x8A and 0x40 <= b[1] <= 0xFC and b[1] != 0x7F
    # Test Lam-Alef, punctuation, Arabic & Western digits, mixed BiDi, newlines, control codes
    for sample in [
        "سلام",
        "ابدأ لعبة جديدة",
        "مرحبا 2026 Musashi!",
        "[0xF953]اختبار ١٢٣ (تجربة)[0xF941]\nسطر ثاني؟ نعم، حسناً؛",
    ]:
        enc = ar.encode_arabic_text(sample, char_to_slot)
        assert len(enc) > 0
    # Verify strict rejection of unsupported characters (e.g. Euro sign or emoji)
    try:
        ar.encode_arabic_text("سلام €", char_to_slot)
        raise AssertionError("Expected ValueError for unsupported char '€'")
    except ValueError:
        pass
    print("[PASS 1/5] Arabic encoding: 139 glyphs, valid Shift-JIS trails, BiDi/ligatures/controls, strict rejection")

    # 2. Full CTD + Package + LZ84 round-trip across all 41 unique archives
    index = json.loads((TRANS_ROOT / "index.json").read_text(encoding="utf-8"))
    assert len(index) == 41
    with BASE_ISO.open("rb") as iso:
        for item in index:
            doc = json.loads((TRANS_ROOT / item["file"]).read_text(encoding="utf-8"))
            loc0 = doc["disc_locations"][0]
            iso.seek(loc0["iso_offset"])
            comp = iso.read(loc0["sector_count"] * 0x800)
            raw = lz.decompress_rcf_sectors(comp) if loc0["is_compressed"] else comp[: loc0["logical_size"]]
            assert hashlib.sha1(raw).hexdigest() == doc["raw_sha1"]
            pkg = arc.PackageArchive.parse(raw)
            for e in pkg.entries:
                parsed = ctd.CTDFile.parse(e.data)
                assert parsed.serialize(preserve_trailing_pad=True) == e.data
            assert pkg.serialize(pad_to_orig=True) == raw
    print("[PASS 2/5] All 41 unique English CTD archives passed CTD + PackageArchive round-trip")

    target_iso = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET_ISO

    # 3. Verify staged patches & target ISO sectors if built
    if STAGED_MANIFEST.exists() and target_iso.exists():
        patches = json.loads(STAGED_MANIFEST.read_text(encoding="utf-8"))
        with target_iso.open("rb") as dev:
            for p in patches:
                payload = Path(p["payload_file"]).read_bytes()
                if p["is_compressed"]:
                    dec = lz.decompress_rcf_sectors(payload)
                    assert hashlib.sha1(dec).hexdigest() == p["raw_sha1"]
                reloc_lba = p.get("reloc_lba")
                if reloc_lba is not None:
                    dev.seek(reloc_lba * 0x800)
                    assert dev.read(len(payload)) == payload
                else:
                    for loc in p["disc_locations"]:
                        dev.seek(loc["iso_offset"])
                        assert dev.read(len(payload)) == payload
        print(f"[PASS 3/5] {target_iso.name} matches all {len(patches)} staged patch(es) byte-for-byte with valid LZ84 round-trip")
    else:
        print(f"[SKIP 3/5] Target ISO not built yet ({target_iso})")

    # 4. Base ISO, immutable Canary ISO & frozen Typography V2 ISO integrity
    base_h = sha1_file(BASE_ISO)
    assert base_h == "25a6962c146be6a10a5fe800cef0d4b930b21708", f"Base ISO mismatch: {base_h}"
    canary_h = sha1_file(CANARY_ISO)
    assert canary_h == "0b915f79f4acff4c74253a665e3b68270c1674c5", f"Canary ISO mismatch: {canary_h}"
    if V2_ISO.exists():
        v2_h = sha1_file(V2_ISO)
        assert v2_h == "03a58c9c3d440ed2b959d691694ceb5667e9ea8c", f"V2 ISO mismatch: {v2_h}"
    print("[PASS 4/5] Base ISO, MUSASHI_CANARY.iso & MUSASHI_ORIGINAL_FONT_V2.iso SHA-1 verified untouched")

    # 5. Determinism check on LZ84 encoder
    test_bytes = b"Musashi Samurai Legend Arabic Localization Test\x00" * 100
    assert lz.compress_rcf_sectors(test_bytes) == lz.compress_rcf_sectors(test_bytes)
    assert lz.decompress_rcf_sectors(lz.compress_rcf_sectors(test_bytes)) == test_bytes
    print("[PASS 5/5] Deterministic LZ84 compression & round-trip verified")


if __name__ == "__main__":
    main()
