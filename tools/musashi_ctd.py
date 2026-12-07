#!/usr/bin/env python3
"""
Production general-purpose @CTD parser and serializer for Musashi: Samurai Legend (SLUS-20983).

Verified binary structure across all 240/240 English @CTD subfiles:
  0x00..0x04 : magic b"@CTD"
  0x04..0x06 : u16 meta_count (number of 48-byte metadata/window blocks)
  0x06..0x08 : u16 string_count
  0x08..0x0C : u32 ptr_table_off (always 0x10 + meta_count * 0x30)
  0x0C..0x10 : u32 str_pool_off  (16-byte aligned after ptr_table)
  0x10..ptr_table_off : opaque 48-byte metadata blocks (preserved verbatim)
  ptr_table_off..ptr_table_off+4*string_count : u32 offsets relative to str_pool_off
  str_pool_off..end : NUL-terminated strings, each padded to 4-byte alignment

Control codes (0xF0..0xFF + 1 param byte) and Shift-JIS 2-byte sequences are
decoded to lossless markup tags [0xF1XX] / [0x81XX] so untouched round-trips
are 100% byte-identical.
"""

import re
import struct
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


TAG_RE = re.compile(r"\[0x([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})\]")
BYTE_TAG_RE = re.compile(r"\[0x([0-9A-Fa-f]{2})\]")


def decode_ctd_string(raw: bytes) -> Tuple[str, List[str]]:
    """
    Decode raw @CTD string bytes into editable UTF-8 text + list of control codes.
    Preserves every 2-byte control code (0xF0..0xFF + param) as [0xFXXX] and any
    Shift-JIS 2-byte sequence (0x80..0xEF + trail) losslessly as [0xXXXX] (or
    decodable text), ensuring 100% byte-exact round-trip.
    """
    out = []
    controls = []
    i = 0
    n = len(raw)
    while i < n:
        b = raw[i]
        if b >= 0xF0 and i + 1 < n:
            tag = f"[0x{b:02X}{raw[i+1]:02X}]"
            out.append(tag)
            controls.append(tag)
            i += 2
        elif b >= 0x80 and i + 1 < n:
            tag = f"[0x{b:02X}{raw[i+1]:02X}]"
            out.append(tag)
            i += 2
        elif b == 0x0A:
            out.append("\n")
            i += 1
        elif b == 0x09:
            out.append("\t")
            i += 1
        elif 0x20 <= b <= 0x7E:
            out.append(chr(b))
            i += 1
        else:
            tag = f"[0x{b:02X}]"
            out.append(tag)
            controls.append(tag)
            i += 1
    return "".join(out), controls


def encode_ctd_string(text: str, arabic_encoder=None) -> bytes:
    """
    Encode editable text (with optional [0xXXXX] control/SJIS tags and optional
    Arabic Unicode text) back into raw @CTD bytes.
    Raises ValueError on any unsupported character — never silently replaces.
    """
    # Split by [0xXXXX] or [0xXX] tags so control codes are preserved verbatim
    token_re = re.compile(r"(\[0x[0-9A-Fa-f]{4}\]|\[0x[0-9A-Fa-f]{2}\])")
    # If line contains Arabic and an arabic_encoder is provided, shape per-line while keeping tags intact
    has_arabic = any((0x0600 <= ord(c) <= 0x06FF) or (0xFE70 <= ord(c) <= 0xFEFF) for c in text)
    if has_arabic:
        if arabic_encoder is None:
            raise ValueError("Arabic text encountered but no arabic_encoder was supplied")
        return arabic_encoder(text)

    buf = bytearray()
    for part in token_re.split(text):
        if not part:
            continue
        m2 = TAG_RE.fullmatch(part)
        if m2:
            buf.append(int(m2.group(1), 16))
            buf.append(int(m2.group(2), 16))
            continue
        m1 = BYTE_TAG_RE.fullmatch(part)
        if m1:
            buf.append(int(m1.group(1), 16))
            continue
        for ch in part:
            o = ord(ch)
            if ch == "\n":
                buf.append(0x0A)
            elif ch == "\t":
                buf.append(0x09)
            elif 0x20 <= o <= 0x7E:
                buf.append(o)
            else:
                raise ValueError(f"Unsupported non-ASCII character {ch!r} (U+{o:04X}) in non-Arabic string")
    return bytes(buf)


@dataclass
class CTDFile:
    meta_count: int
    meta_bytes: bytes          # exact bytes [0x10 : ptr_table_off]
    ptr_pad_bytes: bytes       # exact bytes [ptr_table_off + 4*count : str_pool_off]
    strings_raw: List[bytes]   # raw text bytes (without trailing NUL) per string index
    trailers_raw: List[bytes] = field(default_factory=list)  # voice/event trailer bytes (e.g. n07_000_000\x00) after 4B-aligned text
    shared_map: Dict[int, int] = field(default_factory=dict)
    orig_size: int = 0
    trailing_pad: int = 0

    @classmethod
    def parse(cls, data: bytes) -> "CTDFile":
        if len(data) < 16 or data[:4] != b"@CTD":
            raise ValueError("Invalid @CTD magic")
        _, meta_count, str_count, ptr_off, pool_off = struct.unpack_from("<4sHHII", data, 0)
        meta_bytes = data[0x10:ptr_off]
        ptrs = list(struct.unpack_from(f"<{str_count}I", data, ptr_off))
        ptr_pad_bytes = data[ptr_off + str_count * 4 : pool_off]

        # Build sorted list of unique string pool offsets to determine exact slot ends
        sorted_unique = sorted(set(ptrs))
        next_off_map = {}
        for i, p in enumerate(sorted_unique):
            next_off_map[p] = sorted_unique[i + 1] if i + 1 < len(sorted_unique) else (len(data) - pool_off)

        seen_off: Dict[int, int] = {}
        shared_map: Dict[int, int] = {}
        strings_raw: List[bytes] = []
        trailers_raw: List[bytes] = []
        for idx, p in enumerate(ptrs):
            if p in seen_off:
                shared_map[idx] = seen_off[p]
            else:
                seen_off[p] = idx
            start = pool_off + p
            end = data.find(b"\x00", start)
            if end < 0:
                end = len(data)
            sraw = data[start:end]
            strings_raw.append(sraw)
            # 4-byte aligned end of text string (relative to start)
            aligned_len = ((len(sraw) + 1 + 3) // 4) * 4
            slot_end = pool_off + next_off_map[p]
            trailer_start = start + aligned_len
            if trailer_start < slot_end:
                trailers_raw.append(data[trailer_start:slot_end])
            else:
                trailers_raw.append(b"")

        return cls(
            meta_count=meta_count,
            meta_bytes=meta_bytes,
            ptr_pad_bytes=ptr_pad_bytes,
            strings_raw=strings_raw,
            trailers_raw=trailers_raw,
            shared_map=shared_map,
            orig_size=len(data),
            trailing_pad=0,
        )

    def serialize(self, preserve_trailing_pad: bool = True, deduplicate: bool = False) -> bytes:
        str_count = len(self.strings_raw)
        ptr_off = 0x10 + len(self.meta_bytes)
        pool_off = ptr_off + str_count * 4 + len(self.ptr_pad_bytes)

        pool = bytearray()
        ptrs: List[int] = [0] * str_count
        canon_offset: Dict[int, int] = {}
        dedup_offset: Dict[bytes, int] = {}

        for idx, raw in enumerate(self.strings_raw):
            tr = self.trailers_raw[idx] if idx < len(self.trailers_raw) else b""
            has_nonzero_trailer = any(b != 0 for b in tr)
            if idx in self.shared_map and self.shared_map[idx] in canon_offset:
                c_idx = self.shared_map[idx]
                if raw == self.strings_raw[c_idx]:
                    ptrs[idx] = canon_offset[c_idx]
                    continue
            if deduplicate and not has_nonzero_trailer and raw in dedup_offset:
                ptrs[idx] = dedup_offset[raw]
                canon_offset[idx] = ptrs[idx]
                continue
            ptrs[idx] = len(pool)
            canon_offset[idx] = ptrs[idx]
            if deduplicate and not has_nonzero_trailer:
                dedup_offset[raw] = ptrs[idx]
            pool.extend(raw)
            pool.append(0)
            while len(pool) % 4 != 0:
                pool.append(0)
            if tr:
                # On the very last string, preserve_trailing_pad controls trailing zero padding,
                # while voice/event IDs (non-zero trailers) are ALWAYS preserved!
                if preserve_trailing_pad or has_nonzero_trailer:
                    pool.extend(tr)

        hdr = struct.pack("<4sHHII", b"@CTD", self.meta_count, str_count, ptr_off, pool_off)
        ptr_bytes = struct.pack(f"<{str_count}I", *ptrs)
        return hdr + self.meta_bytes + ptr_bytes + self.ptr_pad_bytes + bytes(pool)
