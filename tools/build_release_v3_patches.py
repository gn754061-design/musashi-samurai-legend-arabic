#!/usr/bin/env python3
"""
Builds and 100% round-trip verifies the complete Musashi: Samurai Legend (SLUS-20983)
Release V3 Patch Suite (Master All-in-One + 6 Modular Standalone Patches + 5 PCSX2 .pnach files).

Follows patching/SKILL.md strictly:
  - Every patch is generated against the untouched retail USA ISO (MUSASHI_SLUS-20983.iso).
  - Every single .xdelta patch is decoded back against the clean retail ISO and verified
    byte-for-byte via SHA-1 and SHA-256 against the exact target build.
  - Zero copyrighted ISO/ROM data is shipped in the release directory.
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import time
from pathlib import Path

ORIG_ISO   = Path("/roms/base/MUSASHI_SLUS-20983.iso")
MASTER_ISO = Path("/work/MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_UI_FIX_V3_1_PS3_COMPAT.iso")
OUT_DIR    = Path("/work/release_v3_final")
PATCH_DIR  = OUT_DIR / "patches"
PNACH_DIR  = OUT_DIR / "pnach"
TMP_DIR    = Path("/tmp/v3_patch_tmp")

EXPECTED_ORIG_SHA1   = "25a6962c146be6a10a5fe800cef0d4b930b21708"
EXPECTED_MASTER_SHA1 = "b5a70f2aaca5995d0f91c307350e1f618af21ca9"

ELF_ISO_OFFSET = 0x6BA41800
ELF_SIZE       = 2983364
VA_TO_FILE     = 0x000FF000

# Exact mutually-exclusive ELF VA ranges (start_va, end_va_exclusive) for each modular feature
FEATURE_RANGES = {
    "modern_camera": [
        (0x001CDCC4, 0x001CDCD8),  # CPlayer::exeCamRStick right-stick axis negation (2 bytes)
    ],
    "jump_cancel_v1": [
        (0x001DFEA8, 0x001DFEB0),  # Hook in CPlayer::exeAtk / jump cancel check
        (0x003AB700, 0x003AB7D0),  # Jump Cancel V1 code cave
    ],
    "modern_sprint_v1": [
        (0x001CE0EC, 0x001CE0F0),  # Hook 2
        (0x001DDC88, 0x001DDC8C),  # Hook 1
        (0x001DFB1C, 0x001DFB20),  # Hook 3
        (0x002725EC, 0x002725F0),  # Hook 4
        (0x003AB380, 0x003AB590),  # Modern Sprint V1 code cave (PS3-safe: g_sprint_active in .bss 0x003D09C0, lui+mtc1 1.5f)
    ],
    "modern_respawn_v1": [
        (0x0024E798, 0x0024E7A0),  # Hook 2 (retake prev_scene preservation + sprint clear)
        (0x0024EF3C, 0x0024EF44),  # Hook 1 (area-entry smart checkpoint anchor)
        (0x003AB000, 0x003AB0D8),  # Modern Respawn V1 code caves
    ],
    "stability_fixes": [
        (0x00101EF4, 0x00101EF8),  # CRcf OOM -> jal CMemMan::reconstituteHeap
        (0x0010805C, 0x00108060),  # CMemMan::reconstituteHeap -> j 0x003AB9A0
        (0x003AB9A0, 0x003AB9D0),  # 48B m_pMallocPrev NULL-deref fix
        (0x00115914, 0x00115918),  # CCamera::lookAt -> jal 0x003AB100
        (0x003AB100, 0x003AB15C),  # 92B zero-length/NaN lookAt guard (Musashi's Room fix)
    ],
}

def sha_file(path: Path):
    h1, h256 = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as f:
        while True:
            ch = f.read(8 * 1024 * 1024)
            if not ch:
                break
            h1.update(ch)
            h256.update(ch)
    return h1.hexdigest(), h256.hexdigest()

def copy_elf_ranges(src_elf: bytes, dst_elf: bytearray, ranges):
    for va_start, va_end in ranges:
        off0 = va_start - VA_TO_FILE
        off1 = va_end - VA_TO_FILE
        dst_elf[off0:off1] = src_elf[off0:off1]

def write_pnach(path: Path, title: str, desc: str, orig_elf: bytes, master_elf: bytes, ranges):
    lines = [
        f"gametitle=Musashi: Samurai Legend (SLUS-20983)",
        f"comment={title} — {desc}",
        "",
    ]
    cnt = 0
    for va_start, va_end in ranges:
        for va in range(va_start, va_end, 4):
            off = va - VA_TO_FILE
            w0 = struct.unpack_from("<I", orig_elf, off)[0]
            w1 = struct.unpack_from("<I", master_elf, off)[0]
            if w0 != w1:
                lines.append(f"patch=1,EE,{va:08X},extended,{w1:08X}")
                cnt += 1
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  [PNACH] {path.name} ({cnt} word writes)", flush=True)

def build_and_verify_xdelta(patch_name: str, target_iso: Path, label: str):
    t0 = time.time()
    t_sha1, t_sha256 = sha_file(target_iso)
    patch_path = PATCH_DIR / patch_name
    rebuilt = TMP_DIR / "rebuilt_verify.iso"
    if patch_path.exists():
        patch_path.unlink()
    if rebuilt.exists():
        rebuilt.unlink()

    print(f"\n[PATCH] Encoding {patch_name} ...", flush=True)
    subprocess.run(
        ["xdelta3", "-e", "-9", "-f", "-s", str(ORIG_ISO), str(target_iso), str(patch_path)],
        check=True,
    )
    p_sha1, p_sha256 = sha_file(patch_path)
    p_size = patch_path.stat().st_size

    print(f"[VERIFY] Decoding {patch_name} against clean retail ISO ...", flush=True)
    subprocess.run(
        ["xdelta3", "-d", "-f", "-s", str(ORIG_ISO), str(patch_path), str(rebuilt)],
        check=True,
    )
    r_sha1, r_sha256 = sha_file(rebuilt)
    rebuilt.unlink()
    assert r_sha1 == t_sha1 and r_sha256 == t_sha256, (
        f"ROUND-TRIP MISMATCH for {patch_name}! expected {t_sha1}, got {r_sha1}"
    )
    dt = round(time.time() - t0, 1)
    print(f"  [PASS] {patch_name} ({p_size:,d} B, {dt}s) -> target SHA-1 {t_sha1} VERIFIED 100%!", flush=True)
    return {
        "patch_file": patch_name,
        "label": label,
        "patch_size": p_size,
        "patch_sha1": p_sha1,
        "patch_sha256": p_sha256,
        "target_sha1": t_sha1,
        "target_sha256": t_sha256,
        "verified_roundtrip": True,
    }

def main():
    PATCH_DIR.mkdir(parents=True, exist_ok=True)
    PNACH_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    print("[INIT] Verifying base & master ISOs...", flush=True)
    orig_sha1, orig_sha256 = sha_file(ORIG_ISO)
    assert orig_sha1 == EXPECTED_ORIG_SHA1, f"Orig ISO mismatch: {orig_sha1}"
    master_sha1, master_sha256 = sha_file(MASTER_ISO)
    assert master_sha1 == EXPECTED_MASTER_SHA1, f"Master ISO mismatch: {master_sha1}"
    print(f"  Retail Base ISO: {orig_sha1} / {orig_sha256}", flush=True)
    print(f"  Master V3 ISO:   {master_sha1} / {master_sha256}", flush=True)

    with ORIG_ISO.open("rb") as f:
        f.seek(ELF_ISO_OFFSET)
        orig_elf = f.read(ELF_SIZE)
    with MASTER_ISO.open("rb") as f:
        f.seek(ELF_ISO_OFFSET)
        master_elf = f.read(ELF_SIZE)

    # Generate modular PCSX2 .pnach files first
    print("\n[PNACH] Generating modular PCSX2 .pnach files...", flush=True)
    pnach_specs = [
        ("02_Modern_Camera.pnach", "Modern Camera Controls", "Inverts right-stick manual camera axes in CPlayer::exeCamRStick", FEATURE_RANGES["modern_camera"]),
        ("03_Jump_Cancel_V1.pnach", "Jump Cancel V1", "Allows cancelling attack recovery into jump", FEATURE_RANGES["jump_cancel_v1"]),
        ("04_Modern_Sprint_V1.pnach", "Modern Sprint V1 (L3 Toggle)", "L3 toggle 1.5x sprint speed & animation", FEATURE_RANGES["modern_sprint_v1"]),
        ("05_Modern_Respawn_V1.pnach", "Modern Respawn V1", "Smart area-entry checkpoints preserving crystals", FEATURE_RANGES["modern_respawn_v1"]),
        ("06_Stability_Fixes_Heap_And_Room_Camera.pnach", "Stability Fixes (Heap + Musashi Room Guard)", "CMemMan::reconstituteHeap OOM + NULL-deref fix + CCamera::lookAt zero-length guard (original 0x01FC0000 heap limit)", FEATURE_RANGES["stability_fixes"]),
    ]
    for fn, title, desc, rngs in pnach_specs:
        write_pnach(PNACH_DIR / fn, title, desc, orig_elf, master_elf, rngs)

    results = []

    # 00: MASTER ALL-IN-ONE
    results.append(build_and_verify_xdelta(
        "00_MUSASHI_SLUS-20983_ARABIC_MASTER_ALL_IN_ONE.xdelta",
        MASTER_ISO,
        "MASTER ALL-IN-ONE: Full Arabic Localization + Graphics + GAME-BOZZA + UI Fix V1/V2/V3 + Modern Camera + Jump Cancel V1 + Modern Sprint V1 + Modern Respawn V1 + Stability Fixes",
    ))

    # 01: Arabic Localization Only (Vanilla Gameplay + Stability Fixes)
    tmp_iso = TMP_DIR / "tmp_target.iso"
    shutil.copyfile(MASTER_ISO, tmp_iso)
    elf_01 = bytearray(master_elf)
    for k in ("modern_camera", "jump_cancel_v1", "modern_sprint_v1", "modern_respawn_v1"):
        copy_elf_ranges(orig_elf, elf_01, FEATURE_RANGES[k])
    with tmp_iso.open("r+b") as f:
        f.seek(ELF_ISO_OFFSET)
        f.write(elf_01)
    results.append(build_and_verify_xdelta(
        "01_Arabic_Localization_Only_Vanilla_Gameplay.xdelta",
        tmp_iso,
        "Arabic Localization Only (4,829 strings, Arabic V2 Font, 159+ Graphics, GAME-BOZZA, UI Fix V1/V2/V3, Stability Fixes — Vanilla Gameplay)",
    ))
    tmp_iso.unlink()

    # 02..06: Standalone Modular Feature Patches (each directly on clean retail ISO!)
    standalone_specs = [
        ("02_Modern_Camera_Standalone.xdelta", "modern_camera", "Standalone Modern Camera Controls (right-stick axis modernization)"),
        ("03_Jump_Cancel_V1_Standalone.xdelta", "jump_cancel_v1", "Standalone Jump Cancel V1 (attack-to-jump cancel)"),
        ("04_Modern_Sprint_V1_Standalone.xdelta", "modern_sprint_v1", "Standalone Modern Sprint V1 (L3 toggle 1.5x sprint)"),
        ("05_Modern_Respawn_V1_Standalone.xdelta", "modern_respawn_v1", "Standalone Modern Respawn V1 (smart area-entry checkpoints)"),
        ("06_Stability_Fixes_Heap_And_Room_Camera_Standalone.xdelta", "stability_fixes", "Standalone Stability Fixes (CMemMan::reconstituteHeap + CCamera::lookAt Musashi's Room guard, original 0x01FC0000 heap limit)"),
    ]
    for pname, key, label in standalone_specs:
        shutil.copyfile(ORIG_ISO, tmp_iso)
        elf_m = bytearray(orig_elf)
        copy_elf_ranges(master_elf, elf_m, FEATURE_RANGES[key])
        with tmp_iso.open("r+b") as f:
            f.seek(ELF_ISO_OFFSET)
            f.write(elf_m)
        results.append(build_and_verify_xdelta(pname, tmp_iso, label))
        tmp_iso.unlink()

    shutil.rmtree(TMP_DIR, ignore_errors=True)

    # Write CHECKSUMS_SHA256.txt & PATCH_VERIFICATION_REPORT.md
    csum_lines = [
        f"# Expected Retail Base ISO (SLUS-20983, USA, 1,829,896,192 bytes)",
        f"# SHA-1:   {orig_sha1}",
        f"# SHA-256: {orig_sha256}",
        "",
    ]
    for r in results:
        csum_lines.append(f"{r['patch_sha256']}  patches/{r['patch_file']}")
    (OUT_DIR / "CHECKSUMS_SHA256.txt").write_text("\n".join(csum_lines) + "\n", encoding="utf-8")

    md = [
        "# Musashi: Samurai Legend (SLUS-20983) — Patch Verification Report (V3 Final)",
        "",
        "## Expected Source ISO (Clean Retail USA Dump)",
        "- **Filename:** `MUSASHI_SLUS-20983.iso`",
        "- **Size:** `1,829,896,192` bytes",
        f"- **SHA-1:** `{orig_sha1}`",
        f"- **SHA-256:** `{orig_sha256}`",
        "",
        "## Verified xdelta3 Patch Suite (100% Round-Trip Verified)",
        "",
        "| Patch File | Size | Patch SHA-256 (prefix) | Resulting ISO SHA-1 | Round-Trip |",
        "|---|---:|---|---|---|",
    ]
    for r in results:
        md.append(
            f"| `{r['patch_file']}` | {r['patch_size']:,d} B | `{r['patch_sha256'][:16]}...` | `{r['target_sha1']}` | **PASS (100%)** |"
        )
    md.extend([
        "",
        "## Full Patch Descriptions & Resulting ISO Hashes",
        "",
    ])
    for r in results:
        md.extend([
            f"### `{r['patch_file']}`",
            f"- **Contents:** {r['label']}",
            f"- **Patch Size:** `{r['patch_size']:,d}` bytes",
            f"- **Patch SHA-256:** `{r['patch_sha256']}`",
            f"- **Resulting ISO SHA-1:** `{r['target_sha1']}`",
            f"- **Resulting ISO SHA-256:** `{r['target_sha256']}`",
            "",
        ])
    (OUT_DIR / "PATCH_VERIFICATION_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    (OUT_DIR / "patch_manifest.json").write_text(json.dumps({
        "base_iso": {"name": "MUSASHI_SLUS-20983.iso", "size": 1829896192, "sha1": orig_sha1, "sha256": orig_sha256},
        "patches": results,
    }, indent=2), encoding="utf-8")
    print("\n[ALL DONE] Generated & 100% round-trip verified ALL 7 xdelta3 patches + 5 .pnach files!", flush=True)

if __name__ == "__main__":
    main()
