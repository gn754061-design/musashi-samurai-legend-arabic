#!/usr/bin/env python3
"""
Production native LZ84 codec for Musashi: Samurai Legend (SLUS-20983).
Exact reimplementation of:
  - ExpandData__FPUcT0 (ELF VA 0x00102b08): 256-byte Scratchpad ring buffer (wp=1),
    MSB-first bitstream: 1 + 8-bit literal; 0 + 8-bit ring offset (0=EOF) + 4-bit length (+2).
  - CRcf decompression loop (ELF VA 0x00100308..0x00100354): 2-sector (0x1000) chunk stride.
"""

from typing import Optional, Tuple


def expand_data_chunk(data: bytes, start_pos: int = 0) -> Tuple[bytes, int]:
    """Decompress one ExpandData__FPUcT0 chunk starting at start_pos."""
    ring = bytearray(256)
    wp = 1
    out = bytearray()
    bitbuf = 0
    nbits = 0
    pos = start_pos
    n = len(data)

    def get_bits(k: int) -> Optional[int]:
        nonlocal bitbuf, nbits, pos
        while nbits < k:
            if pos >= n:
                return None
            bitbuf = (bitbuf << 8) | data[pos]
            pos += 1
            nbits += 8
        nbits -= k
        return (bitbuf >> nbits) & ((1 << k) - 1)

    while True:
        flag = get_bits(1)
        if flag is None:
            break
        if flag == 1:
            b = get_bits(8)
            if b is None:
                break
            out.append(b)
            ring[wp] = b
            wp = (wp + 1) & 0xFF
        else:
            off = get_bits(8)
            if off is None or off == 0:
                break
            ln = get_bits(4)
            if ln is None:
                break
            ln += 2
            src = off & 0xFF
            for _ in range(ln):
                b = ring[src]
                src = (src + 1) & 0xFF
                out.append(b)
                ring[wp] = b
                wp = (wp + 1) & 0xFF
    return bytes(out), pos


def decompress_rcf_sectors(comp_bytes: bytes) -> bytes:
    """Decompress a CRcf compressed payload (2-sector / 0x1000 chunk stride)."""
    if len(comp_bytes) % 0x800 != 0:
        raise ValueError(f"Input length {len(comp_bytes)} is not 0x800 sector-aligned")
    out = bytearray()
    sect_cnt = len(comp_bytes) // 0x800
    offset = 0
    while sect_cnt > 0:
        blk, _ = expand_data_chunk(comp_bytes, offset)
        out.extend(blk)
        offset += 0x1000
        sect_cnt -= 2
    return bytes(out)


def compress_rcf_sectors(raw_bytes: bytes, target_sectors: Optional[int] = None) -> bytes:
    """
    Compress raw_bytes into CRcf 2-sector (0x1000-byte) ExpandData chunks.
    Raises OverflowError if target_sectors is set and compressed output exceeds it.
    """
    out_chunks = bytearray()
    n = len(raw_bytes)
    i = 0
    MAX_BITS = 0x1000 * 8 - 9  # reserve 9 bits for EOF (0 + 00000000)

    while i < n:
        ring = bytearray(256)
        valid = bytearray(256)
        wp = 1
        bits = []
        total_bits = 0

        def find_best_match(pos, cur_ring, cur_valid, cur_wp):
            b_len = 0
            b_off = 0
            max_l = min(17, n - pos)
            if max_l >= 2:
                b0 = raw_bytes[pos]
                b1 = raw_bytes[pos + 1]
                for off in range(1, 256):
                    if not cur_valid[off] or cur_ring[off] != b0:
                        continue
                    next_idx = (off + 1) & 0xFF
                    if next_idx == cur_wp:
                        c1 = b0
                    elif cur_valid[next_idx]:
                        c1 = cur_ring[next_idx]
                    else:
                        continue
                    if c1 != b1:
                        continue
                    if (cur_wp - off) & 0xFF < max_l:
                        sim_ring = cur_ring[:]
                        sim_valid = cur_valid[:]
                        s_wp = cur_wp
                        s_src = off
                        ln = 0
                        while ln < max_l and sim_valid[s_src] and sim_ring[s_src] == raw_bytes[pos + ln]:
                            sim_ring[s_wp] = sim_ring[s_src]
                            sim_valid[s_wp] = 1
                            s_wp = (s_wp + 1) & 0xFF
                            s_src = (s_src + 1) & 0xFF
                            ln += 1
                    else:
                        ln = 2
                        src = (off + 2) & 0xFF
                        while ln < max_l and cur_valid[src] and cur_ring[src] == raw_bytes[pos + ln]:
                            src = (src + 1) & 0xFF
                            ln += 1
                    if ln > b_len:
                        b_len = ln
                        b_off = off
                        if b_len == max_l:
                            break
            return b_len, b_off

        while i < n:
            best_len, best_off = find_best_match(i, ring, valid, wp)

            # 1-byte lazy matching: if emitting 1 literal yields a match at i+1 that is
            # at least 2 bytes longer (saving >= 5 bits net), defer the match.
            if 2 <= best_len <= 15 and i + 1 < n and total_bits + 9 + 13 <= MAX_BITS:
                old_r = ring[wp]
                old_v = valid[wp]
                ring[wp] = raw_bytes[i]
                valid[wp] = 1
                next_len, _ = find_best_match(i + 1, ring, valid, (wp + 1) & 0xFF)
                ring[wp] = old_r
                valid[wp] = old_v
                if next_len >= best_len + 2:
                    best_len = 0

            if best_len >= 2:
                if total_bits + 13 > MAX_BITS:
                    break
                bits.append(((best_off << 4) | (best_len - 2), 13))
                total_bits += 13
                src = best_off
                for _ in range(best_len):
                    b = ring[src]
                    src = (src + 1) & 0xFF
                    ring[wp] = b
                    valid[wp] = 1
                    wp = (wp + 1) & 0xFF
                i += best_len
            else:
                if total_bits + 9 > MAX_BITS:
                    break
                b = raw_bytes[i]
                bits.append((0x100 | b, 9))
                total_bits += 9
                ring[wp] = b
                valid[wp] = 1
                wp = (wp + 1) & 0xFF
                i += 1

        bits.append((0, 9))  # EOF sentinel: flag=0, off=0
        chunk = bytearray()
        acc = 0
        acc_bits = 0
        for val, nb in bits:
            acc = (acc << nb) | val
            acc_bits += nb
            while acc_bits >= 8:
                acc_bits -= 8
                chunk.append((acc >> acc_bits) & 0xFF)
        if acc_bits > 0:
            chunk.append((acc << (8 - acc_bits)) & 0xFF)

        if i < n:
            assert len(chunk) <= 0x1000
            chunk.extend(b"\x00" * (0x1000 - len(chunk)))
        else:
            pad_to = max(0x800, ((len(chunk) + 0x7FF) // 0x800) * 0x800)
            chunk.extend(b"\x00" * (pad_to - len(chunk)))
        out_chunks.extend(chunk)

    if target_sectors is not None:
        target_bytes = target_sectors * 0x800
        if len(out_chunks) > target_bytes:
            raise OverflowError(
                f"Compressed size {len(out_chunks)} ({len(out_chunks)//0x800} sectors) "
                f"exceeds allocation {target_bytes} ({target_sectors} sectors)"
            )
        if len(out_chunks) < target_bytes:
            out_chunks.extend(b"\x00" * (target_bytes - len(out_chunks)))
    return bytes(out_chunks)
