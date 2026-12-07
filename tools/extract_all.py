#!/usr/bin/env python3
"""
Extract all 41 unique English .CTD archives (230 disc locations) from the base ISO
into categorized, reversible translation JSON files under /work/translations/.
Does NOT perform any bulk translation.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musashi_lz84 as lz
import musashi_archive as arc
import musashi_ctd as ctd

ISO_PATH = Path("/roms/base/MUSASHI_SLUS-20983.iso")
TRANS_ROOT = Path("/work/translations")
MANIFEST_PATH = TRANS_ROOT / "manifest.json"


def categorize(archive_name: str, subfile_name: str, sample_texts: list[str]) -> str:
    joined = "\n".join(sample_texts[:20])
    if archive_name == "SY0001.CTD":
        if subfile_name == "ct00000.ctd":
            return "menus"
        return "system"
    if archive_name.startswith("SY"):
        if "Tutorial" in joined or "Press" in joined or "button" in joined:
            return "tutorials"
        return "dialogue"
    return "dialogue"


def detect_speaker(text: str):
    lines = text.split("\n")
    if len(lines) >= 2 and lines[0].endswith(":") and 1 <= len(lines[0]) <= 24:
        return lines[0][:-1]
    return None


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    en_ctds = manifest["english_ctd_records"]

    # Group all 230 disc records by unique raw SHA-1
    groups_by_hash = {}
    raw_by_hash = {}

    with ISO_PATH.open("rb") as iso:
        for rec in en_ctds:
            iso.seek(rec["iso_offset"])
            comp = iso.read(rec["sector_count"] * 0x800)
            dec = lz.decompress_rcf_sectors(comp) if rec["is_compressed"] else comp[: rec["logical_size"]]
            h = hashlib.sha1(dec).hexdigest()
            raw_by_hash[h] = dec
            groups_by_hash.setdefault(h, []).append(rec)

    index_entries = []
    total_strings = 0
    roundtrip_passed = 0

    for h, recs in sorted(groups_by_hash.items(), key=lambda kv: (kv[1][0]["group"], kv[1][0]["abs_lba"])):
        primary = recs[0]
        raw = raw_by_hash[h]
        pkg = arc.PackageArchive.parse(raw)

        # Verify byte-exact CTD + PackageArchive round-trip for every single archive
        subfiles_out = []
        for entry in pkg.entries:
            parsed = ctd.CTDFile.parse(entry.data)
            reserialized = parsed.serialize(preserve_trailing_pad=True)
            assert reserialized == entry.data, f"CTD round-trip failed on {primary['name']}/{entry.name}"

            entries_json = []
            sample_texts = []
            for sidx, sraw in enumerate(parsed.strings_raw):
                text, controls = ctd.decode_ctd_string(sraw)
                assert ctd.encode_ctd_string(text) == sraw, f"String encode round-trip failed on {primary['name']}/{entry.name}#{sidx}"
                if len(sample_texts) < 20 and text.strip():
                    sample_texts.append(text)
                entries_json.append({
                    "id": f"{primary['name']}:{entry.name}:{sidx:04d}",
                    "index": sidx,
                    "original": text,
                    "arabic": "",
                    "control_codes": controls,
                    "speaker": detect_speaker(text),
                    "context": f"{primary['group']}/m{primary['member_id']}/{primary['name']}/{entry.name}",
                    "validation": "untouched",
                })
                total_strings += 1

            subfiles_out.append({
                "subfile": entry.name,
                "string_count": len(entries_json),
                "entries": entries_json,
                "category": categorize(primary["name"], entry.name, sample_texts),
            })

        # Verify whole package round-trip
        assert pkg.serialize(pad_to_orig=True) == raw, f"Package round-trip failed on {primary['name']}"
        roundtrip_passed += 1

        cat = subfiles_out[0]["category"] if subfiles_out else "system"
        out_dir = TRANS_ROOT / cat
        out_dir.mkdir(parents=True, exist_ok=True)
        safe_stem = f"{primary['group']}_{primary['name'].replace('.', '_')}_{h[:8]}"
        out_file = out_dir / f"{safe_stem}.json"

        doc = {
            "archive_id": safe_stem,
            "primary_name": primary["name"],
            "raw_sha1": h,
            "logical_size": primary["logical_size"],
            "is_compressed": primary["is_compressed"],
            "sector_count": primary["sector_count"],
            "disc_locations": [
                {
                    "group": r["group"],
                    "member_id": r["member_id"],
                    "member_lba": r["member_lba"],
                    "record_index": r["record_index"],
                    "name": r["name"],
                    "abs_lba": r["abs_lba"],
                    "iso_offset": r["iso_offset"],
                    "sector_count": r["sector_count"],
                    "is_compressed": r["is_compressed"],
                    "logical_size": r["logical_size"],
                }
                for r in recs
            ],
            "subfiles": subfiles_out,
        }
        out_file.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
        index_entries.append({
            "archive_id": safe_stem,
            "category": cat,
            "file": str(out_file.relative_to(TRANS_ROOT)),
            "primary_name": primary["name"],
            "raw_sha1": h,
            "disc_copies": len(recs),
            "subfile_count": len(subfiles_out),
            "string_count": sum(s["string_count"] for s in subfiles_out),
        })

    (TRANS_ROOT / "index.json").write_text(json.dumps(index_entries, indent=2), encoding="utf-8")
    print(f"[PASS] Extracted {len(index_entries)} unique English CTD archives ({len(en_ctds)} disc copies), {total_strings} strings.")
    print(f"[PASS] 100% byte-exact @CTD + PackageArchive round-trip passed on {roundtrip_passed}/{len(index_entries)} archives.")


if __name__ == "__main__":
    main()
