#!/usr/bin/env python3
"""
Import translated entries from /work/translations/ into staged native binary
patches under /work/staged_patches/, enforcing:
  - Strict Arabic encoding (no silent character replacement)
  - Control-code preservation
  - Exact CRcf logical_size & sector_count capacity checks (no silent overflow)
  - Automatic fan-out to all duplicate disc LBAs for each modified archive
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
import musashi_layout as lay

ISO_PATH = Path("/roms/base/MUSASHI_SLUS-20983.iso")
TRANS_ROOT = Path("/work/translations")
STAGED_DIR = Path("/work/staged_patches")
V2_BASELINE = Path("/work/milestones/typography_v2_approved")


def main():
    STAGED_DIR.mkdir(parents=True, exist_ok=True)
    char_to_slot, _ = ar.build_slot_table()
    wtable = lay.get_proportional_width_table()
    ar_widths = lay.get_arabic_proportional_widths()

    def arabic_enc(s: str) -> bytes:
        raw = ar.encode_arabic_text(s, char_to_slot, right_align_multiline=False, wtable=wtable)
        lines = raw.split(b"\n")
        if len(lines) <= 1:
            return raw
        widths = [lay.measure_encoded_line_px(ln) for ln in lines]
        max_w = max(widths)
        aligned = []
        for ln, w in zip(lines, widths):
            if w > 0 and w < max_w:
                pad = (max_w - w + 4) // 8
                aligned.append((b" " * pad) + ln)
            else:
                aligned.append(ln)
        return b"\n".join(aligned)

    index = json.loads((TRANS_ROOT / "index.json").read_text(encoding="utf-8"))
    staged_patches = []

    with ISO_PATH.open("rb") as iso:
        # 1. Stage RC7 refined-joining VTM (or RC4 sharpened-hamza VTM or V2 baseline)
        rc7_vtm_path = STAGED_DIR / "rc7_vtm_comp.bin"
        rc4_vtm_path = STAGED_DIR / "rc4_vtm_comp.bin"
        if rc7_vtm_path.exists():
            mod_vtm_comp = rc7_vtm_path.read_bytes()
        elif rc4_vtm_path.exists():
            mod_vtm_comp = rc4_vtm_path.read_bytes()
        else:
            mod_vtm_comp = (V2_BASELINE / "SY0001_VTM_v2_approved.bin").read_bytes()
        mod_vtm_raw = lz.decompress_rcf_sectors(mod_vtm_comp)
        assert len(mod_vtm_raw) == 0x742C0

        vtm_bin = STAGED_DIR / "SY0001_VTM_arabic.bin"
        vtm_bin.write_bytes(mod_vtm_comp)
        staged_patches.append({
            "kind": "font_vtm",
            "name": "SY0001.VTM",
            "payload_file": str(vtm_bin),
            "raw_sha1": hashlib.sha1(mod_vtm_raw).hexdigest(),
            "comp_sha1": hashlib.sha1(mod_vtm_comp).hexdigest(),
            "logical_size": 0x742C0,
            "sector_count": 0xBB,
            "is_compressed": 1,
            "disc_locations": [{"group": "G000", "member_id": 1, "abs_lba": 0x29DB4, "iso_offset": 0x29DB4 * 0x800, "sector_count": 0xBB}],
        })

        # 1b. Always stage the FROZEN APPROVED V2 proportional-width SLUS_209.83 ELF (LBA 881795)
        elf_v2 = (V2_BASELINE / "SLUS_209.83.v2_patched").read_bytes()
        elf_bin = STAGED_DIR / "SLUS_209.83.v2_patched"
        elf_bin.write_bytes(elf_v2)
        staged_patches.append({
            "kind": "elf_v2",
            "name": "SLUS_209.83",
            "payload_file": str(elf_bin),
            "raw_sha1": hashlib.sha1(elf_v2).hexdigest(),
            "comp_sha1": hashlib.sha1(elf_v2).hexdigest(),
            "logical_size": len(elf_v2),
            "sector_count": (len(elf_v2) + 0x7FF) // 0x800,
            "is_compressed": 0,
            "disc_locations": [{"group": "ELF", "member_id": 0, "abs_lba": 881795, "iso_offset": 881795 * 0x800, "sector_count": (len(elf_v2) + 0x7FF) // 0x800}],
        })

        # 2. Scan all translation JSON files for any non-empty "arabic" translations
        # Verified 100%-zero-filled unallocated relocation zone after SLUS_209.83 (0xd7a34..0xda23f, 10,251 sectors)
        next_reloc_lba = 0xD7B00
        for item in index:
            jpath = TRANS_ROOT / item["file"]
            doc = json.loads(jpath.read_text(encoding="utf-8"))
            modified_count = sum(
                1 for sf in doc["subfiles"] for e in sf["entries"] if e.get("arabic", "").strip()
            )
            if modified_count == 0:
                continue

            # Read original raw package from first disc location
            loc0 = doc["disc_locations"][0]
            iso.seek(loc0["iso_offset"])
            orig_comp = iso.read(loc0["sector_count"] * 0x800)
            orig_raw = lz.decompress_rcf_sectors(orig_comp) if loc0["is_compressed"] else orig_comp[: loc0["logical_size"]]
            assert hashlib.sha1(orig_raw).hexdigest() == doc["raw_sha1"]

            pkg = arc.PackageArchive.parse(orig_raw)
            sf_by_name = {sf["subfile"]: sf for sf in doc["subfiles"]}

            for entry in pkg.entries:
                sf = sf_by_name[entry.name]
                parsed = ctd.CTDFile.parse(entry.data)
                for e in sf["entries"]:
                    ar_txt = e.get("arabic", "")
                    if not ar_txt.strip():
                        continue
                    # Verify control codes preserved (exempting ONLY English/French accent-compositing macros)
                    FRENCH_ACCENT_CODES = {"[0xF940]", "[0xF943]", "[0xF944]", "[0xF945]", "[0xF2F7]", "[0xF1F9]"}
                    for cc in e.get("control_codes", []):
                        if cc in FRENCH_ACCENT_CODES:
                            continue
                        if cc not in ar_txt:
                            raise ValueError(f"Missing control code {cc} in translation of {e['id']}")
                    encoded = ctd.encode_ctd_string(ar_txt, arabic_encoder=arabic_enc)
                    parsed.strings_raw[e["index"]] = encoded

                new_sub = parsed.serialize(preserve_trailing_pad=False, deduplicate=True)
                entry.data = new_sub

            new_raw = pkg.serialize(pad_to_orig=True)
            new_logical_size = len(new_raw)
            header_update_needed = (new_logical_size != doc["logical_size"])
            enable_compression = False
            out_is_compressed = doc["is_compressed"]
            reloc_lba = None
            out_sector_count = doc["sector_count"]

            if doc["is_compressed"]:
                comp_unbounded = lz.compress_rcf_sectors(new_raw, target_sectors=None)
                assert lz.decompress_rcf_sectors(comp_unbounded) == new_raw
                need_sectors = len(comp_unbounded) // 0x800
                if need_sectors <= doc["sector_count"]:
                    new_payload = comp_unbounded.ljust(doc["sector_count"] * 0x800, b"\x00")
                else:
                    new_payload = comp_unbounded
                    out_sector_count = need_sectors
                    reloc_lba = next_reloc_lba
                    next_reloc_lba += out_sector_count
                    header_update_needed = True
            else:
                target_bytes = doc["sector_count"] * 0x800
                if new_logical_size > target_bytes:
                    comp_unbounded = lz.compress_rcf_sectors(new_raw, target_sectors=None)
                    assert lz.decompress_rcf_sectors(comp_unbounded) == new_raw
                    enable_compression = True
                    out_is_compressed = 1
                    header_update_needed = True
                    need_sectors = len(comp_unbounded) // 0x800
                    if need_sectors <= doc["sector_count"]:
                        new_payload = comp_unbounded.ljust(doc["sector_count"] * 0x800, b"\x00")
                    else:
                        new_payload = comp_unbounded
                        out_sector_count = need_sectors
                        reloc_lba = next_reloc_lba
                        next_reloc_lba += out_sector_count
                else:
                    new_payload = new_raw.ljust(target_bytes, b"\x00")

            out_bin = STAGED_DIR / f"{doc['archive_id']}.bin"
            out_bin.write_bytes(new_payload)
            staged_patches.append({
                "kind": "ctd",
                "archive_id": doc["archive_id"],
                "name": doc["primary_name"],
                "modified_strings": modified_count,
                "payload_file": str(out_bin),
                "raw_sha1": hashlib.sha1(new_raw).hexdigest(),
                "comp_sha1": hashlib.sha1(new_payload).hexdigest(),
                "orig_logical_size": doc["logical_size"],
                "logical_size": new_logical_size,
                "header_update_needed": header_update_needed,
                "enable_compression": enable_compression,
                "orig_sector_count": doc["sector_count"],
                "sector_count": out_sector_count,
                "reloc_lba": reloc_lba,
                "is_compressed": out_is_compressed,
                "disc_locations": doc["disc_locations"],
            })
            tags = []
            if enable_compression:
                tags.append("LZ84 ENABLED")
            if reloc_lba is not None:
                tags.append(f"RELOC@0x{reloc_lba:x} ({doc['sector_count']}->{out_sector_count}s)")
            tag_str = (" [" + ", ".join(tags) + "]") if tags else ""
            print(f"[STAGED] {doc['archive_id']} ({modified_count} strings) -> {len(doc['disc_locations'])} disc copies, logical_size 0x{doc['logical_size']:x}->0x{new_logical_size:x}, {out_sector_count} sectors{tag_str}")

    # 1c. Stage localized TIM2 artwork .RTM archives if present
    art_manifest = Path("/work/staged_artwork/artwork_manifest.json")
    if art_manifest.exists():
        art_patches = json.loads(art_manifest.read_text(encoding="utf-8"))
        staged_patches.extend(art_patches)
        print(f"[STAGED] Loaded {len(art_patches)} localized TIM2 artwork .RTM patch(es)")

    (STAGED_DIR / "staged_manifest.json").write_text(json.dumps(staged_patches, indent=2), encoding="utf-8")
    print(f"[PASS] Staged {len(staged_patches)} resource patch(es) in {STAGED_DIR}")


if __name__ == "__main__":
    main()
