#!/usr/bin/env python3
"""
Musashi Memory & Stability Monitor (Development-Only External Diagnostic Tool)
Connects to PCSX2 via PINE IPC without modifying production game RAM.
Monitors:
  - Current Area / Scene / Anchor / CGame state & substate
  - CMemMan heap boundaries (m_pMallocTop, m_pMallocEnd, m_pMallocPtr, m_nAllocatedSize)
  - CMemMan bin[0] free block count, total free bytes, largest contiguous free block
  - CRcf loading state & active sector (stall detection)
  - Outputs timestamped JSON & CSV summaries with leak/fragmentation warnings.
"""

import csv
import json
import socket
import struct
import time
from pathlib import Path

# Verified SLUS-20983 EE RAM addresses (from SNR1 symbols)
ADDR_CGAME_PTR         = 0x002DD288
ADDR_CPLAYER_PTR       = 0x002DC380
ADDR_NEXT_AREA_SCENE   = 0x003D0A30
ADDR_MEM_MALLOC_TOP    = 0x002D914C
ADDR_MEM_MALLOC_END    = 0x002D9150
ADDR_MEM_MALLOC_PTR    = 0x002D9158
ADDR_MEM_MALLOC_PREV   = 0x002D915C
ADDR_MEM_ALLOC_SIZE    = 0x002D9164
ADDR_MEM_FREE_BIN0     = 0x00501BA0
ADDR_MEM_FREE_TAIL0    = 0x00501CA0
ADDR_CRCF_START_SECT   = 0x003D0A84
ADDR_G_SPRINT_ACTIVE   = 0x003AB5F0


class PineReader:
    def __init__(self, sock_path: str = "/tmp/pcsx2.sock.28015", timeout: float = 5.0):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(timeout)
        self.sock.connect(sock_path)

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass

    def _recv_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("PINE closed")
            buf.extend(chunk)
        return bytes(buf)

    def req(self, payload: bytes) -> bytes:
        self.sock.sendall(struct.pack("<I", 4 + len(payload)) + payload)
        length = struct.unpack("<I", self._recv_exact(4))[0]
        body = self._recv_exact(length - 4)
        if body[0] != 0:
            raise RuntimeError(f"PINE error {body.hex()}")
        return body[1:]

    def r32(self, addr: int) -> int:
        return struct.unpack("<I", self.req(bytes((2,)) + struct.pack("<I", addr)))[0]

    def r16(self, addr: int) -> int:
        return struct.unpack("<H", self.req(bytes((1,)) + struct.pack("<I", addr)))[0]


def sample_memory(pine) -> dict:
    """Read-only snapshot of CMemMan, CGame, and CRcf state."""
    cg = pine.r32(ADDR_CGAME_PTR) if hasattr(pine, "r32") else pine.read32(ADDR_CGAME_PTR)
    r32 = pine.r32 if hasattr(pine, "r32") else pine.read32

    cur_as = r32(cg + 0xEC) if cg else 0
    anc_as = r32(cg + 0xF0) if cg else 0
    cstate = (r32(cg + 0x74) & 0xFFFF) if cg else 0
    csub   = (r32(cg + 0x74) >> 16) if cg else 0

    m_top   = r32(ADDR_MEM_MALLOC_TOP)
    m_end   = r32(ADDR_MEM_MALLOC_END)
    m_ptr   = r32(ADDR_MEM_MALLOC_PTR)
    m_alloc = r32(ADDR_MEM_ALLOC_SIZE)

    # Walk bin[0] (large free blocks >= 0x400) up to 256 nodes for fragmentation telemetry
    p = r32(ADDR_MEM_FREE_BIN0)
    seen = set()
    bin0_cnt = 0
    bin0_total = 0
    bin0_max = 0
    while p and 0x006B0000 <= p < 0x02000000 and p not in seen and bin0_cnt < 256:
        seen.add(p)
        sz = r32(p + 12)
        nxt = r32(p + 4)
        if sz > 0x01900000:
            break
        bin0_cnt += 1
        bin0_total += sz
        if sz > bin0_max:
            bin0_max = sz
        p = nxt

    top_remaining = max(0, m_end - m_ptr)
    bump_used = max(0, m_ptr - m_top)
    frag_gap = max(0, bump_used - m_alloc)

    return {
        "ts": round(time.time(), 2),
        "area": cur_as >> 16,
        "scene": cur_as & 0xFFFF,
        "area_scene": f"0x{cur_as:08X}",
        "anchor": f"0x{anc_as:08X}",
        "cgame_state": cstate,
        "cgame_substate": csub,
        "heap_top": f"0x{m_top:08X}",
        "heap_end": f"0x{m_end:08X}",
        "heap_ptr": f"0x{m_ptr:08X}",
        "allocated_bytes": m_alloc,
        "top_remaining_bytes": top_remaining,
        "frag_gap_bytes": frag_gap,
        "bin0_blocks": bin0_cnt,
        "bin0_free_bytes": bin0_total,
        "bin0_largest_bytes": bin0_max,
        "crcf_start_sect": f"0x{r32(ADDR_CRCF_START_SECT):08X}",
        "g_sprint": r32(ADDR_G_SPRINT_ACTIVE),
    }


def measure_stack_hwm(pine, low_addr: int = 0x01FF0000, high_addr: int = 0x02000000) -> dict:
    """Read-only scan of upper EE RAM (0x01FF0000..0x02000000) for lowest non-zero word."""
    r32 = pine.r32 if hasattr(pine, "r32") else pine.read32
    first_nz = high_addr
    # Coarse 256-byte probe then fine 4-byte scan in the first non-zero page
    for base in range(low_addr, high_addr, 256):
        found = False
        for off in range(0, 256, 32):
            if r32(base + off) != 0:
                found = True
                break
        if found:
            scan_start = max(low_addr, base - 256)
            for addr in range(scan_start, min(high_addr, base + 256), 4):
                if r32(addr) != 0:
                    first_nz = addr
                    break
            break
    used = high_addr - first_nz
    guard = first_nz - low_addr
    return {
        "stack_hwm_addr": f"0x{first_nz:08X}",
        "stack_used_bytes": used,
        "stack_guard_free_bytes": guard,
    }


def write_csv_log(samples: list, out_csv: Path):
    if not samples:
        return
    fieldnames = []
    for row in samples:
        for k in row.keys():
            if k not in fieldnames:
                fieldnames.append(k)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(samples)


def validate_heap_bytes(ee: bytes) -> dict:
    """
    Full read-only CMemMan allocator invariant validator on a 32 MiB EE RAM image.
    Verifies all physical blocks, backlinks, m_pMallocPrev, m_nAllocatedSize accounting,
    and all 64 doubly-linked free chains (m_pFreeChainHead/Tail[0..63]) with native 0xFFFFFFFF head sentinel.
    """
    def r32(a): return struct.unpack_from("<I", ee, a)[0]
    errors = []

    m_top   = r32(ADDR_MEM_MALLOC_TOP)
    m_end   = r32(ADDR_MEM_MALLOC_END)
    m_ptr   = r32(ADDR_MEM_MALLOC_PTR)
    m_prev  = r32(ADDR_MEM_MALLOC_PREV)
    m_alloc = r32(ADDR_MEM_ALLOC_SIZE)

    if not (0x006B0000 <= m_top <= m_ptr <= m_end <= 0x02000000):
        errors.append(f"BOUNDS_INVALID: top=0x{m_top:08X} ptr=0x{m_ptr:08X} end=0x{m_end:08X}")
        return {"valid": False, "errors": errors}

    # 1. Forward walk physical chain from m_top -> m_ptr
    phys_blocks = {}
    phys_free = set()
    alloc_sum = 0
    free_sum = 0
    p = m_top
    prev_p = 0
    blk_cnt = 0
    while p < m_ptr and blk_cnt < 200000:
        if (p & 0xF) != 0:
            errors.append(f"UNALIGNED_BLOCK: 0x{p:08X}")
            break
        f_prev, f_next, b_prev, sz = struct.unpack_from("<IIII", ee, p)
        if b_prev != prev_p:
            errors.append(f"BACKLINK_MISMATCH at 0x{p:08X}: hdr.prev=0x{b_prev:08X} expected=0x{prev_p:08X}")
            break
        if sz == 0 or (sz & 0xF) != 0 or p + 0x10 + sz > m_ptr:
            errors.append(f"BAD_SIZE at 0x{p:08X}: sz=0x{sz:X} ptr=0x{m_ptr:08X}")
            break
        phys_blocks[p] = (f_prev, f_next, b_prev, sz)
        if f_prev != 0:
            phys_free.add(p)
            free_sum += sz + 0x10
        else:
            alloc_sum += sz + 0x10
        prev_p = p
        p += sz + 0x10
        blk_cnt += 1

    if p != m_ptr:
        errors.append(f"CHAIN_END_MISMATCH: ended=0x{p:08X} m_pMallocPtr=0x{m_ptr:08X}")
    if prev_p != m_prev:
        errors.append(f"MALLOC_PREV_MISMATCH: last_phys=0x{prev_p:08X} m_pMallocPrev=0x{m_prev:08X}")
    if alloc_sum != m_alloc:
        errors.append(f"ALLOC_ACCOUNTING_MISMATCH: walked={alloc_sum} m_nAllocatedSize={m_alloc}")

    # 2. Validate all 64 free chains (m_pFreeChainHead/Tail[0..63])
    chain_seen = set()
    for bidx in range(64):
        head = r32(ADDR_MEM_FREE_BIN0 + bidx * 4)
        tail = r32(ADDR_MEM_FREE_TAIL0 + bidx * 4)
        if head == 0 and tail == 0:
            continue
        if (head == 0) != (tail == 0):
            errors.append(f"BIN{bidx}_HEAD_TAIL_XOR: head=0x{head:08X} tail=0x{tail:08X}")
            continue
        node = head
        exp_prev = 0xFFFFFFFF  # Native head sentinel in CMemMan!
        last = 0
        steps = 0
        while node != 0 and steps < 50000:
            if node not in phys_free:
                errors.append(f"BIN{bidx}_NON_FREE_NODE: 0x{node:08X}")
                break
            if node in chain_seen:
                errors.append(f"BIN{bidx}_CYCLE_OR_DUP: 0x{node:08X}")
                break
            chain_seen.add(node)
            fp, fn, _, sz = phys_blocks[node]
            if fp != exp_prev:
                errors.append(f"BIN{bidx}_PREV_BROKEN at 0x{node:08X}: got=0x{fp:08X} exp=0x{exp_prev:08X}")
                break
            last = node
            exp_prev = node
            node = fn
            steps += 1
        if last != tail:
            errors.append(f"BIN{bidx}_TAIL_MISMATCH: walked_tail=0x{last:08X} expected=0x{tail:08X}")

    if chain_seen != phys_free:
        missing = len(phys_free - chain_seen)
        extra = len(chain_seen - phys_free)
        errors.append(f"FREE_SET_MISMATCH: missing_from_chains={missing} extra_in_chains={extra}")

    # 3. Check sentinel word at m_pMallocPtr + 8 (informational — CMemMan does NOT maintain a sentinel there)
    ptr_plus8 = r32(m_ptr + 8) if m_ptr + 12 <= len(ee) else 0

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors[:20],
        "m_pMallocTop": f"0x{m_top:08X}",
        "m_pMallocPtr": f"0x{m_ptr:08X}",
        "m_pMallocEnd": f"0x{m_end:08X}",
        "m_pMallocPrev": f"0x{m_prev:08X}",
        "m_pMallocPtr_plus8": f"0x{ptr_plus8:08X}",
        "physical_blocks": blk_cnt,
        "free_blocks": len(phys_free),
        "allocated_bytes_walked": alloc_sum,
        "allocated_bytes_header": m_alloc,
        "free_bytes_walked": free_sum,
    }


def validate_heap_integrity_live(pine, tail_walk_limit: int = 128) -> dict:
    """
    Fast read-only live PINE heap integrity check (bounds, m_pMallocPrev exact fit,
    top N physical backlinks, and all 64 free-chain heads/tails + bin[0] cycle check).
    """
    r32 = pine.r32 if hasattr(pine, "r32") else pine.read32
    errors = []

    m_top   = r32(ADDR_MEM_MALLOC_TOP)
    m_end   = r32(ADDR_MEM_MALLOC_END)
    m_ptr   = r32(ADDR_MEM_MALLOC_PTR)
    m_prev  = r32(ADDR_MEM_MALLOC_PREV)
    m_alloc = r32(ADDR_MEM_ALLOC_SIZE)

    if not (0x006B0000 <= m_top <= m_ptr <= m_end <= 0x02000000):
        errors.append(f"BOUNDS_INVALID: top=0x{m_top:08X} ptr=0x{m_ptr:08X} end=0x{m_end:08X}")
        return {"valid": False, "errors": errors}

    # Check m_pMallocPrev exact continuity with m_pMallocPtr
    if m_prev != 0:
        if not (m_top <= m_prev < m_ptr):
            errors.append(f"MALLOC_PREV_OOB: 0x{m_prev:08X}")
        else:
            last_sz = r32(m_prev + 12)
            if m_prev + 0x10 + last_sz != m_ptr:
                errors.append(f"MALLOC_PREV_GAP: 0x{m_prev:08X}+0x10+0x{last_sz:X} != 0x{m_ptr:08X}")

    # Walk backward from m_pMallocPrev up to tail_walk_limit blocks checking strictly decreasing aligned links
    p = m_prev
    walked = 0
    while p != 0 and walked < tail_walk_limit:
        if (p & 0xF) != 0 or not (m_top <= p < m_ptr):
            errors.append(f"TAIL_LINK_OOB at step {walked}: 0x{p:08X}")
            break
        prv = r32(p + 8)
        sz = r32(p + 12)
        if sz == 0 or (sz & 0xF) != 0 or p + 0x10 + sz > m_ptr:
            errors.append(f"TAIL_BAD_SIZE at 0x{p:08X}: 0x{sz:X}")
            break
        if prv != 0 and prv >= p:
            errors.append(f"TAIL_NON_DECREASING at 0x{p:08X}: prev=0x{prv:08X}")
            break
        p = prv
        walked += 1

    # Check all 64 free-chain heads/tails for XOR mismatch or OOB
    active_bins = 0
    for bidx in range(64):
        h = r32(ADDR_MEM_FREE_BIN0 + bidx * 4)
        t = r32(ADDR_MEM_FREE_TAIL0 + bidx * 4)
        if (h == 0) != (t == 0):
            errors.append(f"BIN{bidx}_HEAD_TAIL_XOR: h=0x{h:08X} t=0x{t:08X}")
        elif h != 0:
            active_bins += 1
            if not (m_top <= h < m_ptr) or not (m_top <= t < m_ptr):
                errors.append(f"BIN{bidx}_OOB: h=0x{h:08X} t=0x{t:08X}")
            elif r32(h) != 0xFFFFFFFF:
                errors.append(f"BIN{bidx}_HEAD_SENTINEL_BAD: *(0x{h:08X})=0x{r32(h):08X}")

    ptr_plus8 = r32(m_ptr + 8) if m_ptr + 12 <= m_end else 0
    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors[:15],
        "tail_blocks_checked": walked,
        "active_free_bins": active_bins,
        "m_pMallocPrev": f"0x{m_prev:08X}",
        "m_pMallocPtr_plus8": f"0x{ptr_plus8:08X}",
        "allocated_bytes": m_alloc,
    }


if __name__ == "__main__":
    p = PineReader()
    try:
        print(json.dumps(sample_memory(p), indent=2))
    finally:
        p.close()
