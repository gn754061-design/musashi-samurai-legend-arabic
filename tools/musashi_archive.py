#!/usr/bin/env python3
"""
Production container archive parser & serializer for Musashi: Samurai Legend (SLUS-20983).
Handles 32-byte directory packages (SY0001.VTM, SY0001.CTD, and all 230 English .CTD packages).
"""

import struct
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class PackageEntry:
    name: str
    rel_offset: int
    z1: int
    z2: int
    size: int
    data: bytes


@dataclass
class PackageArchive:
    entries: List[PackageEntry]
    dir_size: int
    orig_total_size: int

    @classmethod
    def parse(cls, raw: bytes) -> "PackageArchive":
        entries: List[PackageEntry] = []
        off = 0
        min_rel = len(raw)
        while off + 32 <= len(raw):
            nb = raw[off : off + 16]
            if all(b == 0 for b in nb):
                break
            name = nb.split(b"\x00")[0].decode("ascii")
            rel, z1, z2, sz = struct.unpack_from("<IIII", raw, off + 16)
            if rel < min_rel:
                min_rel = rel
            entries.append(PackageEntry(name=name, rel_offset=rel, z1=z1, z2=z2, size=sz, data=raw[rel : rel + sz]))
            off += 32
        dir_size = min_rel if entries else 0
        return cls(entries=entries, dir_size=dir_size, orig_total_size=len(raw))

    def serialize(self, align: int = 16, pad_to_orig: bool = True) -> bytes:
        # Build directory + 16-byte aligned subfiles
        out = bytearray(self.dir_size)
        for idx, e in enumerate(self.entries):
            # Align payload start to 16 bytes
            while len(out) % align != 0:
                out.append(0)
            rel = len(out)
            sz = len(e.data)
            out.extend(e.data)
            name_b = e.name.encode("ascii")[:15].ljust(16, b"\x00")
            struct.pack_into("<16sIIII", out, idx * 32, name_b, rel, e.z1, e.z2, sz)

        # Pad final size to 16-byte boundary (and orig_total_size if smaller, so CRcf logical_size stays exact!)
        while len(out) % 16 != 0:
            out.append(0)
        if pad_to_orig and len(out) < self.orig_total_size:
            out.extend(b"\x00" * (self.orig_total_size - len(out)))
        return bytes(out)
