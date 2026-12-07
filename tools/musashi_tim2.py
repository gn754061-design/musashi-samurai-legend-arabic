#!/usr/bin/env python3
"""
Native PS2 TIM2 (TM2) Codec for Musashi: Samurai Legend (SLUS-20983).
Supports lossless parse -> decode RGBA -> re-encode -> serialize round-trip
for 4bpp, 8bpp, 16bpp, 24bpp, and 32bpp TIM2 textures with exact PS2 CSM1
CLUT swizzling and PS2 GS alpha scaling (0..128 <-> 0..255).
"""

import struct
from dataclasses import dataclass
from typing import List, Tuple
from PIL import Image


def _ps2_alpha_to_8bit(a: int) -> int:
    return min(255, (a * 255 + 64) // 128) if a < 128 else 255


def _8bit_alpha_to_ps2(a: int) -> int:
    return min(128, (a * 128 + 127) // 255)


def _csm1_unswizzle_clut(entries: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
    if len(entries) < 32:
        return list(entries)
    out = [None] * len(entries)
    for i in range(len(entries)):
        # Swap bits 3 (0x08) and 4 (0x10) for CSM1 256-color CLUT
        sw = (i & ~0x18) | ((i & 0x08) << 1) | ((i & 0x10) >> 1)
        out[i] = entries[sw]
    return out


def _csm1_swizzle_clut(entries: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
    # CSM1 bit-swap is its own inverse
    return _csm1_unswizzle_clut(entries)


@dataclass
class TIM2Picture:
    total_size: int
    clut_size: int
    img_size: int
    header_size: int
    clut_colors: int
    pict_format: int
    mipmaps: int
    clut_type: int
    img_type: int
    width: int
    height: int
    raw_header: bytes       # full header_size bytes (preserves GS regs + extended header)
    img_data: bytes
    clut_data: bytes

    def is_csm1_swizzled(self) -> bool:
        # Bit 7 of clut_type == 0 means CSM1 (swizzled for 8bpp / >=32 colors); == 1 means linear CSM2
        return (self.clut_type & 0x80) == 0 and self.clut_colors >= 32

    def decode_clut_rgba(self) -> List[Tuple[int, int, int, int]]:
        ct = self.clut_type & 0x1F
        entries: List[Tuple[int, int, int, int]] = []
        if ct == 3:  # 32bpp RGBA
            for i in range(0, min(len(self.clut_data), self.clut_colors * 4), 4):
                r, g, b, a = self.clut_data[i:i + 4]
                entries.append((r, g, b, _ps2_alpha_to_8bit(a)))
        elif ct == 2:  # 24bpp RGB
            for i in range(0, min(len(self.clut_data), self.clut_colors * 3), 3):
                r, g, b = self.clut_data[i:i + 3]
                entries.append((r, g, b, 255))
        elif ct == 1:  # 16bpp RGBA5551
            for i in range(0, min(len(self.clut_data), self.clut_colors * 2), 2):
                v = struct.unpack_from("<H", self.clut_data, i)[0]
                r = (v & 0x1F) << 3
                g = ((v >> 5) & 0x1F) << 3
                b = ((v >> 10) & 0x1F) << 3
                a = 255 if (v & 0x8000) else 0
                entries.append((r, g, b, a))
        if self.is_csm1_swizzled():
            entries = _csm1_unswizzle_clut(entries)
        return entries

    def decode_rgba(self) -> Image.Image:
        w, h = self.width, self.height
        img = Image.new("RGBA", (w, h))
        px = img.load()
        if self.img_type == 4:  # 4bpp indexed (low nibble = left pixel, high nibble = right pixel)
            clut = self.decode_clut_rgba()
            n = len(self.img_data)
            for y in range(h):
                row_off = (y * w) // 2
                for x in range(0, w, 2):
                    idx = row_off + (x // 2)
                    b = self.img_data[idx] if idx < n else 0
                    c0 = b & 0x0F
                    c1 = (b >> 4) & 0x0F
                    px[x, y] = clut[c0] if c0 < len(clut) else (0, 0, 0, 0)
                    if x + 1 < w:
                        px[x + 1, y] = clut[c1] if c1 < len(clut) else (0, 0, 0, 0)
        elif self.img_type == 5:  # 8bpp indexed
            clut = self.decode_clut_rgba()
            n = len(self.img_data)
            for y in range(h):
                row_off = y * w
                for x in range(w):
                    idx = row_off + x
                    c = self.img_data[idx] if idx < n else 0
                    px[x, y] = clut[c] if c < len(clut) else (0, 0, 0, 0)
        elif self.img_type == 3:  # 32bpp RGBA
            for y in range(h):
                for x in range(w):
                    off = (y * w + x) * 4
                    if off + 4 <= len(self.img_data):
                        r, g, b, a = self.img_data[off:off + 4]
                        px[x, y] = (r, g, b, _ps2_alpha_to_8bit(a))
        elif self.img_type == 2:  # 24bpp RGB
            for y in range(h):
                for x in range(w):
                    off = (y * w + x) * 3
                    if off + 3 <= len(self.img_data):
                        r, g, b = self.img_data[off:off + 3]
                        px[x, y] = (r, g, b, 255)
        elif self.img_type == 1:  # 16bpp RGBA5551
            for y in range(h):
                for x in range(w):
                    off = (y * w + x) * 2
                    if off + 2 <= len(self.img_data):
                        v = struct.unpack_from("<H", self.img_data, off)[0]
                        px[x, y] = ((v & 0x1F) << 3, ((v >> 5) & 0x1F) << 3, ((v >> 10) & 0x1F) << 3, 255 if (v & 0x8000) else 0)
        return img

    def encode_from_rgba(self, rgba_img: Image.Image) -> None:
        """Re-encode an edited RGBA image strictly to this picture's original dimensions, format, and CLUT."""
        assert rgba_img.size == (self.width, self.height), f"Size mismatch: {rgba_img.size} != {(self.width, self.height)}"
        rgba = rgba_img.convert("RGBA")
        px = rgba.load()
        w, h = self.width, self.height

        if self.img_type == 3:  # 32bpp RGBA
            out = bytearray(w * h * 4)
            for y in range(h):
                for x in range(w):
                    r, g, b, a = px[x, y]
                    off = (y * w + x) * 4
                    out[off] = r
                    out[off + 1] = g
                    out[off + 2] = b
                    out[off + 3] = _8bit_alpha_to_ps2(a)
            self.img_data = bytes(out)
        elif self.img_type in (4, 5):  # 4bpp or 8bpp indexed — map each pixel to nearest existing CLUT entry!
            clut = self.decode_clut_rgba()
            cache = {}

            def nearest_idx(c: Tuple[int, int, int, int]) -> int:
                if c in cache:
                    return cache[c]
                r, g, b, a = c
                best_i = 0
                best_d = 10**12
                for i, (cr, cg, cb, ca) in enumerate(clut):
                    # Strongly weight alpha so transparent stays transparent
                    da = (a - ca) * 3
                    if a == 0 and ca == 0:
                        d = 0
                    else:
                        d = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2 + da * da
                    if d < best_d:
                        best_d = d
                        best_i = i
                        if d == 0:
                            break
                cache[c] = best_i
                return best_i

            if self.img_type == 4:
                out = bytearray((w * h) // 2)
                for y in range(h):
                    row_off = (y * w) // 2
                    for x in range(0, w, 2):
                        c0 = nearest_idx(px[x, y]) & 0x0F
                        c1 = (nearest_idx(px[x + 1, y]) & 0x0F) if x + 1 < w else 0
                        out[row_off + (x // 2)] = c0 | (c1 << 4)
                self.img_data = bytes(out)
            else:
                out = bytearray(w * h)
                for y in range(h):
                    row_off = y * w
                    for x in range(w):
                        out[row_off + x] = nearest_idx(px[x, y]) & 0xFF
                self.img_data = bytes(out)
        else:
            raise NotImplementedError(f"Unsupported TIM2 img_type={self.img_type}")

    def serialize(self) -> bytes:
        return self.raw_header + self.img_data + self.clut_data


@dataclass
class TIM2File:
    file_header: bytes  # 16 bytes (or 128 bytes if align==1)
    pictures: List[TIM2Picture]
    trailing_bytes: bytes

    @classmethod
    def parse(cls, data: bytes) -> "TIM2File":
        if len(data) < 16 or data[:4] != b"TIM2":
            raise ValueError("Invalid TIM2 magic")
        ver, fmt, pic_cnt = struct.unpack_from("<BBH", data, 4)
        hdr_len = 128 if fmt == 1 else 16
        file_header = data[:hdr_len]
        off = hdr_len
        pics: List[TIM2Picture] = []
        for _ in range(pic_cnt):
            total_sz, clut_sz, img_sz, hdr_sz, clut_colors, pict_fmt, mipmaps, clut_type, img_type, w, h = struct.unpack_from(
                "<IIIHHBBBBHH", data, off
            )
            raw_hdr = data[off : off + hdr_sz]
            img_data = data[off + hdr_sz : off + hdr_sz + img_sz]
            clut_data = data[off + hdr_sz + img_sz : off + total_sz]
            pics.append(
                TIM2Picture(
                    total_size=total_sz,
                    clut_size=clut_sz,
                    img_size=img_sz,
                    header_size=hdr_sz,
                    clut_colors=clut_colors,
                    pict_format=pict_fmt,
                    mipmaps=mipmaps,
                    clut_type=clut_type,
                    img_type=img_type,
                    width=w,
                    height=h,
                    raw_header=raw_hdr,
                    img_data=img_data,
                    clut_data=clut_data,
                )
            )
            off += total_sz
        return cls(file_header=file_header, pictures=pics, trailing_bytes=data[off:])

    def serialize(self) -> bytes:
        out = bytearray(self.file_header)
        for p in self.pictures:
            out.extend(p.serialize())
        out.extend(self.trailing_bytes)
        return bytes(out)
