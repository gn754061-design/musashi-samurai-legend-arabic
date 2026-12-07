#!/usr/bin/env python3
"""
Musashi: Samurai Legend (SLUS-20983) — Arabic UI Layout & Dynamic HUD Fix V1 Patcher
Builds MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V1.iso
from the verified Modern Respawn V1 base ISO without modifying the base ISO.

Fixes:
  1. Executable (SLUS_209.83 @ 0x0010A9CC, 4 bytes):
     Fixes CFnt::getSize non-proportional ASCII branch (b 0x10a9d8 -> j 0x003AB964) so
     CFnt::getSize adds (m_fontSize / 2) to line width instead of falling through overwritten
     0x0010A9D8. Fixes the missing/clipped Arena countdown timer (%s:%s.%s) and all other
     right-aligned/centered non-proportional ASCII overlays game-wide.
  2. Arena Selection Menu (SY0001.CTD:ct00000:0940..0942):
     Moves Prize label ('الجائزة:') from left-aligned column 0xAC0 into right-aligned column
     0xAC4 alongside the reward icon and item/money name for clean RTL alignment.
  3. Placeholder-Only Lines with Punctuation (9 entries across SY0001, SY1008, SY1500):
     Corrects RTL visual ordering of icons, item placeholders, and trailing punctuation (. / !)
     for Musashi obtains/finds/loses, Pepper swipes, Geldbrenner (x2), and Shiranzo.
  4. Natural Arabic Onigiri Terminology (10 entries across SY0001, SY1000, SY1002):
     Unifies 'أونيغيري' -> 'كرات الأرز' across all 7 food items, shop, and dialogues.
"""

import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS64, CS_MODE_LITTLE_ENDIAN

BUILD = Path(r"C:\Users\reva4\Desktop\game\build") if Path(r"C:\Users\reva4\Desktop\game\build").exists() else Path("/work")
sys.path.insert(0, str(BUILD / "tools"))
import musashi_arabic as ma
import musashi_archive as arc
import musashi_ctd as ctd
import musashi_lz84 as lz

BASE_ISO = BUILD / "MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1.iso"
OUT_ISO  = BUILD / "MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V1.iso"
TRANS_ROOT = BUILD / "translations"

EXPECTED_BASE_SIZE = 1829896192
ELF_ISO_OFFSET = 0x6BA41800
ELF_SIZE = 2983364
VA_TO_FILE = 0x000FF000

UPDATES = {
    "menus/G000_SY0001_CTD_e2e560c7.json": {
        "ct00000.ctd": {
            12: "كرات الأرز بالبرقوق\nكرات الأرز بالبرقوق\nكرات الأرز بالبرقوق",
            13: "كرات الأرز بالأعشاب\nكرات الأرز بالأعشاب\nكرات الأرز بالأعشاب",
            14: "كرات الأرز بالفطر\nكرات الأرز بالفطر\nكرات الأرز بالفطر",
            15: "كرات الأرز بالتونة\nكرات الأرز بالتونة\nكرات الأرز بالتونة",
            16: "كرات الأرز بالسلمون\nكرات الأرز بالسلمون\nكرات الأرز بالسلمون",
            17: "كرات الأرز بالقنفذ\nكرات الأرز بالقنفذ\nكرات الأرز بالقنفذ",
            18: "كرات الأرز بالفوغو\nكرات الأرز بالفوغو\nكرات الأرز بالفوغو",
            865: "هوسوماكي:\nكرات أرز طازجة هنا!",
            909: "غيلدبرينر:\nاكتمل أعظم اختراعاتي حتى\nالآن! متّع ناظريك بهذا...\n!%s",
            914: "غيلدبرينر:\nاكتمل أعظم اختراعاتي حتى\nالآن! متّع ناظريك بهذا...\n!%s",
            925: "شيرانزو:\nلقد وجدت\n!%a",
            940: "[0x8140]",
            941: "الجائزة: [0xF947]%s[0xF946] %S",
            942: "الجائزة: %x[0xF2F4]",
            1060: "حصل موساشي على\n.[0xF959]%a[0xF941] [0xF947]%s[0xF946]",
            1061: "حصل موساشي على\n.[0xF959]%a[0xF941] [0xF947]%s[0xF946]",
            1062: "حصل موساشي على\n.[0xF959][0xF2F4]%s[0xF941]",
            1063: "وجد موساشي\n.[0xF959]%a[0xF941] [0xF947]%s[0xF946]",
        }
    },
    "dialogue/G000_SY1000_CTD_4d39da63.json": {
        "ct210010.ctd": {
            83: "هوسوماكي:\nشكراً لإخراجي. عليّ العودة\nلصنع [0xF950]كرات الأرز[0xF941].\nكرات الأرز المحشوة كما تعلم.",
        }
    },
    "dialogue/G000_SY1008_CTD_c96b20cc.json": {
        "ct001070.ctd": {
            20: "استولى بيبر على\n.[0xF959]%s[0xF941] [0xF947]%s[0xF946]",
        }
    },
    "dialogue/G000_SY1500_CTD_5152c3f4.json": {
        "ct050000.ctd": {
            99: "فقد موساشي\n.[0xF959]%s[0xF941] [0xF947]%s[0xF946]",
        }
    },
}

def find_json_by_prefix(prefix: str) -> Path:
    hits = list(TRANS_ROOT.rglob(f"{prefix}*.json"))
    assert len(hits) == 1, f"Expected 1 JSON for {prefix}, got {hits}"
    return hits[0]

def sha_file(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while True:
            ch = f.read(4 * 1024 * 1024)
            if not ch: break
            h1.update(ch); h256.update(ch)
    return h1.hexdigest(), h256.hexdigest()

def main():
    assert BASE_ISO.exists(), f"Base ISO not found: {BASE_ISO}"
    assert BASE_ISO.stat().st_size == EXPECTED_BASE_SIZE, "Unexpected base ISO size"

    # Resolve dynamic JSON filenames for SY1002, SY1008, SY1500
    resolved_updates = {}
    resolved_updates[find_json_by_prefix("G000_SY0001_CTD")] = UPDATES["menus/G000_SY0001_CTD_e2e560c7.json"]
    resolved_updates[find_json_by_prefix("G000_SY1000_CTD")] = UPDATES["dialogue/G000_SY1000_CTD_4d39da63.json"]
    resolved_updates[find_json_by_prefix("G000_SY1002_CTD")] = {
        "ct001010.ctd": {
            6: "فيرميير:\nكل كرات الأرز التي تصنعها تعيد صحتك،\nلكن سمك الفوغو فاخر بحق!\nأنصحك بتجربته إن استطعت.",
        }
    }
    resolved_updates[find_json_by_prefix("G000_SY1008_CTD")] = UPDATES["dialogue/G000_SY1008_CTD_c96b20cc.json"]
    resolved_updates[find_json_by_prefix("G000_SY1500_CTD")] = UPDATES["dialogue/G000_SY1500_CTD_5152c3f4.json"]

    print(f"[1/5] Copying base ISO -> {OUT_ISO.name} ...")
    shutil.copyfile(BASE_ISO, OUT_ISO)

    # 2. Patch SLUS_209.83 @ 0x0010A9CC (4 bytes) and assert all prior patches intact
    with OUT_ISO.open("r+b") as iso:
        iso.seek(ELF_ISO_OFFSET)
        elf = bytearray(iso.read(ELF_SIZE))

        preserved = {
            "Arabic V2 Font Table": (0x003AB800, 0x05080908),
            "Arabic getSize Hook":  (0x0010A9D4, 0x080EAE50),
            "Arabic getSize Tail1": (0x003AB964, 0x08042A77),
            "Arabic getSize Tail2": (0x003AB968, 0x02228821),
            "Modern Camera 1":      (0x001CDCC4, 0x46000547),
            "Modern Camera 2":      (0x001CDCD4, 0x46000507),
            "Jump Cancel V1":       (0x001DFEA8, 0x0C0EADC0),
            "Sprint V1 Hook1":      (0x001DDC88, 0x0C0EACE0),
            "Sprint V1 Cave":       (0x003AB380, 0x27BDFFE0),
            "Respawn V1 Hook1":     (0x0024EF3C, 0x080EAC00),
            "Respawn V1 Hook2":     (0x0024E798, 0x080EAC20),
        }
        for name, (va, exp) in preserved.items():
            got = struct.unpack_from("<I", elf, va - VA_TO_FILE)[0]
            assert got == exp, f"Preservation check failed for {name} @ 0x{va:08X}: got 0x{got:08X}, expected 0x{exp:08X}"

        orig_10a9cc = struct.unpack_from("<II", elf, 0x0010A9CC - VA_TO_FILE)
        assert orig_10a9cc == (0x10000002, 0x00021043), f"Unexpected 0x0010A9CC orig bytes: {tuple(hex(x) for x in orig_10a9cc)}"

        # Patch 0x0010A9CC: b 0x10a9d8 -> j 0x003AB964
        j_3ab964 = (0x02 << 26) | ((0x003AB964 >> 2) & 0x03FFFFFF)
        struct.pack_into("<I", elf, 0x0010A9CC - VA_TO_FILE, j_3ab964)

        iso.seek(ELF_ISO_OFFSET)
        iso.write(elf)

    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 | CS_MODE_LITTLE_ENDIAN)
    print("[2/5] Executable patch verified via Capstone (CFnt::getSize 0x0010A9C8..0x0010A9DC):")
    for va in range(0x0010A9C8, 0x0010A9E0, 4):
        w = bytes(elf[va - VA_TO_FILE : va - VA_TO_FILE + 4])
        ins = list(md.disasm(w, va))[0]
        print(f"  0x{va:08X}: {struct.unpack('<I', w)[0]:08X}  {ins.mnemonic:8s} {ins.op_str}")

    # 3. Update JSONs and patch all disc locations of SY0001, SY1000, SY1002, SY1008, SY1500
    char_to_slot, _ = ma.build_slot_table()
    total_entries = 0
    total_disc_locs = 0

    with OUT_ISO.open("r+b") as iso:
        for jp, sub_updates in resolved_updates.items():
            j = json.loads(jp.read_text(encoding="utf-8"))
            # Update JSON source entries
            for sf in j["subfiles"]:
                sfn = sf["subfile"]
                if sfn in sub_updates:
                    for e in sf["entries"]:
                        if e["index"] in sub_updates[sfn]:
                            e["arabic"] = sub_updates[sfn][e["index"]]
                            total_entries += 1
            jp.write_text(json.dumps(j, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

            # Patch EVERY disc location of this archive (reading live CRcf header for relocated LBAs!)
            for loc in j["disc_locations"]:
                rec_off = loc["member_lba"] * 0x800 + loc["record_index"] * 48
                iso.seek(rec_off + 16)
                cur_lsz, _id, _unk, _type, cur_scnt, cur_rel_lba, cur_comp = struct.unpack("<IIIIIII", iso.read(28))
                live_off = (loc["member_lba"] + cur_rel_lba) * 0x800
                iso.seek(live_off)
                comp = iso.read(cur_scnt * 0x800)
                raw = lz.decompress_rcf_sectors(comp) if cur_comp else comp[:cur_lsz]
                pkg = arc.PackageArchive.parse(raw)
                for pe in pkg.entries:
                    if pe.name in sub_updates:
                        c = ctd.CTDFile.parse(pe.data)
                        for idx, new_ar in sub_updates[pe.name].items():
                            centered = (pe.name == "ct00000.ctd" and idx in (1060, 1061, 1062, 1063)) or (pe.name == "ct001070.ctd" and idx == 20) or (pe.name == "ct050000.ctd" and idx == 99)
                            enc = ma.encode_arabic_text(new_ar, char_to_slot, right_align_multiline=(not centered))
                            c.strings_raw[idx] = enc
                            if loc == j["disc_locations"][0] and pe.name == "ct00000.ctd" and idx in (909, 940, 941, 942, 1060):
                                print(f"  Encoded {pe.name}[{idx}]: {enc!r}")
                        pe.data = c.serialize(preserve_trailing_pad=True)
                new_raw = pkg.serialize(align=16, pad_to_orig=True)
                if cur_comp:
                    new_comp = lz.compress_rcf_sectors(new_raw, cur_scnt)
                    assert len(new_comp) == cur_scnt * 0x800, f"Compressed overflow in {jp.name}"
                    iso.seek(live_off)
                    iso.write(new_comp)
                else:
                    assert len(new_raw) <= cur_scnt * 0x800, f"Uncompressed overflow in {jp.name}"
                    iso.seek(live_off)
                    iso.write(new_raw.ljust(cur_scnt * 0x800, b"\x00"))
                if len(new_raw) != cur_lsz:
                    iso.seek(rec_off + 16)
                    iso.write(struct.pack("<I", len(new_raw)))
                    print(f"  Updated CRcf logical_size for {jp.name} @ 0x{rec_off:X}: {cur_lsz} -> {len(new_raw)} B (fits in {cur_scnt} sectors)")
                total_disc_locs += 1

    print(f"[3/5] Patched {total_entries} CTD entries across {total_disc_locs} disc archive locations.")

    sha1, sha256 = sha_file(OUT_ISO)
    print(f"[4/5] Output ISO Built Successfully!")
    print(f"  Path   : {OUT_ISO}")
    print(f"  Size   : {OUT_ISO.stat().st_size:,} bytes")
    print(f"  SHA-1  : {sha1}")
    print(f"  SHA-256: {sha256}")

if __name__ == "__main__":
    main()
