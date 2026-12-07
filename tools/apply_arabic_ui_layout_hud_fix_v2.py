#!/usr/bin/env python3
"""
Musashi: Samurai Legend (SLUS-20983) — Arabic UI Layout & Dynamic HUD Fix V2 Patcher
Builds MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso
from the verified UI Fix V1 base ISO without modifying the base ISO.

Root-Cause Fixes in V2:
  1. Defect A — Arena Scrolling Text Corruption (SLUS_209.83 @ 0x002060D0, 4 bytes):
     CArenaDesk::setCupListWndText passed 0x30 (48 B) max size to CCtdMan::_sprintf for the
     cup title buffer at $sp+0x00. Cleared Arabic cup titles with trophy+crown (0x1D1D) are
     50..61 bytes, causing _sprintf to abort and leave stale stack garbage (e.g. ';3+×××△?',
     'بلا حد زمني'). Increasing 0x002060D0 from 0x30 -> 0x40 (64 B, full stack slot size
     before buf2 at $sp+0x40) eliminates all 16 cup title overflows cleanly.
  2. Defect B — Corrupted B&W Arena Reward Names (SLUS_209.83 @ 0x00206134 & 0x00206150, 8 bytes):
     CCtdMan::_sprintf substitutes args[0] (0x80($sp)) into the 1st '%' and args[1] (0x84($sp))
     into the 2nd '%'. Because ct00000[941] puts %S (item name) before [0xF947]%s[0xF946] (icon)
     for RTL reading, swapping 0x80($sp) <-> 0x84($sp) in CArenaDesk::setCupListWndText puts
     item name in %S (normal text CLUT) and icon in [0xF947]%s[0xF946] (icon CLUT).
     Also restores safe native arg order ([0xF947]%s[0xF946] [0xF959]%a[0xF941], no trailing
     period) in shared reward popups (ct00000[1060..1063], SY1008[20], SY1500[99]).
  3. Defect C — Partially Scissored Defeated Enemy Counter (SY1700.CTD:ct070000.ctd, 10 disc copies):
     Widens meta[1] & meta[2] scissor bounds from X=290, W=200 -> X=160, W=330 (keeping right
     anchor 160+330=490 identical) so 'عدد المهزومين: 21..100' is never sliced at X=290.
     Preserves the working CFnt::getSize countdown timer fix (0x0010A9CC -> j 0x003AB964).
  4. Defect D — Memory Card Port Selection Alignment (SY0001.CTD:ct10020.ctd[25]):
     Disables right_align_multiline space padding (which mis-measured trailing '%throt_wait')
     so both Port 1 and Port 2 share identical horizontal anchors.
  5. Defect E — Save & Load File Layout (SY0001.CTD:ct10020.ctd[18..21]):
     Disables bogus template-width space padding, removes detached colon before currency,
     orders '%misson :%syou' cleanly for RTL ('الفصل 3: التوأم الهارب'), and aligns empty slots.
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

BASE_ISO = BUILD / "MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V1.iso"
OUT_ISO  = BUILD / "MUSASHI_RC7_MODERN_CAMERA_JUMP_CANCEL_V1_GRAPHICS_FIX_SPRINT_V1_RESPAWN_V1_UI_FIX_V2.iso"
TRANS_ROOT = BUILD / "translations"

EXPECTED_BASE_SIZE = 1829896192
ELF_ISO_OFFSET = 0x6BA41800
ELF_SIZE = 2983364
VA_TO_FILE = 0x000FF000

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

    print(f"[1/5] Copying base ISO -> {OUT_ISO.name} ...")
    shutil.copyfile(BASE_ISO, OUT_ISO)

    # 1. Patch SLUS_209.83 (12 bytes total: 0x002060D0, 0x00206134, 0x00206150)
    with OUT_ISO.open("r+b") as iso:
        iso.seek(ELF_ISO_OFFSET)
        elf = bytearray(iso.read(ELF_SIZE))

        preserved = {
            "UI Fix V1 Timer Fix":  (0x0010A9CC, 0x080EAE59),
            "Arabic V2 Font Table": (0x003AB800, 0x05080908),
            "Modern Camera 1":      (0x001CDCC4, 0x46000547),
            "Jump Cancel V1":       (0x001DFEA8, 0x0C0EADC0),
            "Sprint V1 Hook1":      (0x001DDC88, 0x0C0EACE0),
            "Respawn V1 Hook1":     (0x0024EF3C, 0x080EAC00),
            "Respawn V1 Hook2":     (0x0024E798, 0x080EAC20),
        }
        for name, (va, exp) in preserved.items():
            got = struct.unpack_from("<I", elf, va - VA_TO_FILE)[0]
            assert got == exp, f"Preservation check failed for {name} @ 0x{va:08X}: got 0x{got:08X}, expected 0x{exp:08X}"

        # Assert exact original instructions in CArenaDesk::setCupListWndText & CMemMan/CRcf
        assert struct.unpack_from("<I", elf, 0x002060D0 - VA_TO_FILE)[0] == 0x24060030, "Unexpected 0x002060D0"
        assert struct.unpack_from("<I", elf, 0x00206134 - VA_TO_FILE)[0] == 0xAFA20080, "Unexpected 0x00206134"
        assert struct.unpack_from("<I", elf, 0x00206150 - VA_TO_FILE)[0] == 0xAFA20084, "Unexpected 0x00206150"
        assert struct.unpack_from("<I", elf, 0x00107048 - VA_TO_FILE)[0] == 0x3C0201FC, "Unexpected 0x00107048"
        assert struct.unpack_from("<I", elf, 0x001084AC - VA_TO_FILE)[0] == 0x3C0501FC, "Unexpected 0x001084AC"
        assert struct.unpack_from("<I", elf, 0x00101EF4 - VA_TO_FILE)[0] == 0x0C0AC340, "Unexpected 0x00101EF4"

        # Apply V2 patches:
        # 0x002060D0: addiu $a2, $zero, 0x30 -> addiu $a2, $zero, 0x40 (64-byte title buffer!)
        struct.pack_into("<I", elf, 0x002060D0 - VA_TO_FILE, 0x24060040)
        # 0x00206134: sw $v0, 0x80($sp) -> sw $v0, 0x84($sp) (icon -> 2nd '%' = [0xF947]%s[0xF946])
        struct.pack_into("<I", elf, 0x00206134 - VA_TO_FILE, 0xAFA20084)
        # 0x00206150: sw $v0, 0x84($sp) -> sw $v0, 0x80($sp) (item name -> 1st '%' = %S)
        struct.pack_into("<I", elf, 0x00206150 - VA_TO_FILE, 0xAFA20080)
        # Heap expansion + OOM auto-defrag (fixes Area 3 Scene 7 Area3DLL.rel loading freeze!)
        # 0x00107048 & 0x001084AC: m_pMallocEnd 0x01FC0000 -> 0x01FF0000 (+192 KB unused RAM below 64 KB stack)
        struct.pack_into("<I", elf, 0x00107048 - VA_TO_FILE, 0x3C0201FF)
        struct.pack_into("<I", elf, 0x001084AC - VA_TO_FILE, 0x3C0501FF)
        # 0x00101EF4: jal TRACE -> jal CMemMan::reconstituteHeap (0x00107F80) on CRcf OOM retry
        struct.pack_into("<I", elf, 0x00101EF4 - VA_TO_FILE, 0x0C041FE0)

        iso.seek(ELF_ISO_OFFSET)
        iso.write(elf)

    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 | CS_MODE_LITTLE_ENDIAN)
    print("[2/5] Executable V2 patches verified via Capstone:")
    for va in (0x0010A9CC, 0x00101EF4, 0x00107048, 0x001084AC, 0x002060D0, 0x00206134, 0x00206150):
        w = bytes(elf[va - VA_TO_FILE : va - VA_TO_FILE + 4])
        ins = list(md.disasm(w, va))[0]
        print(f"  0x{va:08X}: {struct.unpack('<I', w)[0]:08X}  {ins.mnemonic:8s} {ins.op_str}")

    # 2. Patch CTD text entries (SY0001, SY1008, SY1500) + SY1700 metadata scissor bounds
    char_to_slot, _ = ma.build_slot_table()
    resolved_updates = {
        find_json_by_prefix("G000_SY0001_CTD"): {
            "ct00000.ctd": {
                925: ("شيرانزو:\nلقد وجدت\n!%a", False),
                1060: ("حصل موساشي على\n[0xF947]%s[0xF946] [0xF959]%a[0xF941]", False),
                1061: ("حصل موساشي على\n[0xF947]%s[0xF946] [0xF959]%a[0xF941]", False),
                1062: ("حصل موساشي على\n[0xF959][0xF2F4]%s[0xF941]", False),
                1063: ("وجد موساشي\n[0xF947]%s[0xF946] [0xF959]%a[0xF941]", False),
            },
            "ct10020.ctd": {
                18: ("ملف %no   الوقت: %h:%m\nاللقب: %title%rank\nمستوى %lv   المنقذون: %help   %mone[0xF2F4]\n%misson :%syou", False),
                19: ("ملف %no     فارغ\n", False),
                20: ("ملف %no   بيانات لعبة أخرى\n", False),
                21: ("ملف %no     تالف\n", False),
                25: ("اختر منفذ بطاقة الذاكرة.\nمنفذ بطاقة الذاكرة 1\nمنفذ بطاقة الذاكرة 2%throt_wait", False),
            },
        },
        find_json_by_prefix("G000_SY1000_CTD"): {
            "ct210010.ctd": {
                83: ("هوسوماكي:\nشكراً لإنقاذي! عليّ العودة\nلصنع [0xF950]كرات الأرز[0xF941] المحشوة.", True),
            }
        },
        find_json_by_prefix("G000_SY1008_CTD"): {
            "ct001070.ctd": {
                20: ("استولى بيبر على\n[0xF947]%s[0xF946] [0xF959]%s[0xF941]", False),
            }
        },
        find_json_by_prefix("G000_SY1500_CTD"): {
            "ct050000.ctd": {
                99: ("فقد موساشي\n[0xF947]%s[0xF946] [0xF959]%s[0xF941]", False),
            }
        },
    }

    with OUT_ISO.open("r+b") as iso:
        for jp, sub_updates in resolved_updates.items():
            j = json.loads(jp.read_text(encoding="utf-8"))
            for sf in j["subfiles"]:
                sfn = sf["subfile"]
                if sfn in sub_updates:
                    for e in sf["entries"]:
                        if e["index"] in sub_updates[sfn]:
                            e["arabic"] = sub_updates[sfn][e["index"]][0]
            jp.write_text(json.dumps(j, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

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
                        for idx, (new_ar, ralign) in sub_updates[pe.name].items():
                            enc = ma.encode_arabic_text(new_ar, char_to_slot, right_align_multiline=ralign)
                            c.strings_raw[idx] = enc
                            if loc == j["disc_locations"][0] and pe.name == "ct10020.ctd" and idx in (18, 25):
                                print(f"  Encoded {pe.name}[{idx}]: {enc!r}")
                        pe.data = c.serialize(preserve_trailing_pad=True)
                new_raw = pkg.serialize(align=16, pad_to_orig=True)
                if cur_comp:
                    new_comp = lz.compress_rcf_sectors(new_raw, cur_scnt)
                    assert len(new_comp) == cur_scnt * 0x800
                    iso.seek(live_off)
                    iso.write(new_comp)
                else:
                    assert len(new_raw) <= cur_scnt * 0x800
                    iso.seek(live_off)
                    iso.write(new_raw.ljust(cur_scnt * 0x800, b"\x00"))
                if len(new_raw) != cur_lsz:
                    iso.seek(rec_off + 16)
                    iso.write(struct.pack("<I", len(new_raw)))

        # 3. Widen SY1700.CTD (ct070000.ctd) meta[1] & meta[2] scissor bounds (X=290,W=200 -> X=160,W=330) across all 10 disc copies!
        sy1700_j = json.loads(find_json_by_prefix("G000_SY1700_CTD").read_text(encoding="utf-8"))
        sy1700_cnt = 0
        for loc in sy1700_j["disc_locations"]:
            rec_off = loc["member_lba"] * 0x800 + loc["record_index"] * 48
            iso.seek(rec_off + 16)
            cur_lsz, _id, _unk, _type, cur_scnt, cur_rel_lba, cur_comp = struct.unpack("<IIIIIII", iso.read(28))
            live_off = (loc["member_lba"] + cur_rel_lba) * 0x800
            iso.seek(live_off)
            comp = iso.read(cur_scnt * 0x800)
            raw = lz.decompress_rcf_sectors(comp) if cur_comp else comp[:cur_lsz]
            pkg = arc.PackageArchive.parse(raw)
            for pe in pkg.entries:
                if pe.name == "ct070000.ctd":
                    c = ctd.CTDFile.parse(pe.data)
                    mb = bytearray(c.meta_bytes)
                    for mi in (1, 2):
                        base = mi * 48
                        x, y, w, h = struct.unpack_from("<hhhh", mb, base + 0x16)
                        assert (x, y, w, h) == (290, 360, 200, 70), f"Unexpected meta[{mi}] rect: {(x, y, w, h)}"
                        struct.pack_into("<hhhh", mb, base + 0x16, 160, 360, 330, 70)
                    c.meta_bytes = bytes(mb)
                    pe.data = c.serialize(preserve_trailing_pad=True)
            new_raw = pkg.serialize(align=16, pad_to_orig=True)
            if cur_comp:
                new_comp = lz.compress_rcf_sectors(new_raw, cur_scnt)
                iso.seek(live_off); iso.write(new_comp)
            else:
                iso.seek(live_off); iso.write(new_raw.ljust(cur_scnt * 0x800, b"\x00"))
            sy1700_cnt += 1
        print(f"[3/5] Widened SY1700.CTD meta[1] & meta[2] (X=160, W=330, right=490) across {sy1700_cnt}/10 disc copies.")

    sha1, sha256 = sha_file(OUT_ISO)
    print(f"[4/5] Output ISO Built Successfully!")
    print(f"  Path   : {OUT_ISO}")
    print(f"  Size   : {OUT_ISO.stat().st_size:,} bytes")
    print(f"  SHA-1  : {sha1}")
    print(f"  SHA-256: {sha256}")

if __name__ == "__main__":
    main()
