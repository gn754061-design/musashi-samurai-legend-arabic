# `CMemMan` Complete Allocator Contract & Invariants Audit

**Target Binary:** `SLUS_209.83` (*Musashi: Samurai Legend*, NTSC-U, `SLUS-20983`)
**Source File (from `SNR1` symbols):** `C:\BF2\SYSTEM\MemMan.cpp`

---

## 1. Official `CMemMan` Global State (`SNR1` Symbol Map)

| Address | Official Symbol | Purpose / Invariant |
|---|---|---|
| `0x002D9140` | `CMemMan::m_nThreadID` | Owning thread ID |
| `0x002D9144` | `CMemMan::m_nAllocSema` | EE kernel semaphore protecting all heap mutations |
| `0x002D914C` | `CMemMan::m_pMallocTop` | Heap base (`0x006B3A40`), constant after `_initHeap` |
| `0x002D9150` | `CMemMan::m_pMallocEnd` | Heap ceiling (`0x01FC0000` retail -> `0x01FF0000` patched) |
| `0x002D9154` | `CMemMan::m_pMallocAnchor` | Cold-reset anchor pointer |
| `0x002D9158` | `CMemMan::m_pMallocPtr` | Current bump-allocation top (`m_pMallocTop <= m_pMallocPtr <= m_pMallocEnd`) |
| `0x002D915C` | `CMemMan::m_pMallocPrev` | Address of the **topmost physical block** immediately below `m_pMallocPtr` |
| `0x002D9160` | `CMemMan::m_pMallocAnchorPrev` | Anchor's previous block pointer |
| `0x002D9164` | `CMemMan::m_nAllocatedSize` | Running sum of `(size + 0x10)` for live allocated blocks (excluding `m_nReservedSize` initial overhead) |
| `0x002D9168` | `CMemMan::m_nReservedSize` | Initial reserved size (`0x70`) |
| `0x00501BA0` | `CMemMan::m_pFreeChainHead[64]` | Doubly-linked free-chain heads (`bin[0]` = blocks `>= 0x400`, `bin[1..63]` = `(size >> 4)`) |
| `0x00501CA0` | `CMemMan::m_pFreeChainTail[64]` | Doubly-linked free-chain tails |

---

## 2. 16-Byte Block Header Layout (`CMemMan::_MallocHeader`)

| Offset | Field | Allocated Block | Free Block (in `m_pFreeChainHead/Tail[bin]`) |
|---|---|---|---|
| `+0x00` | `free_prev` | `0x00000000` | Previous free block pointer in bin, or **`0xFFFFFFFF`** (legitimate native head sentinel!) |
| `+0x04` | `free_next` | `0x00000000` | Next free block pointer in bin, or `0x00000000` (tail) |
| `+0x08` | `phys_prev` | Previous physical block address (`0` at `m_pMallocTop`) | Previous physical block address (`0` at `m_pMallocTop`) |
| `+0x0C` | `size` | Payload size (16-byte aligned; next physical block = `addr + 0x10 + size`) | Payload size (16-byte aligned; next physical block = `addr + 0x10 + size`) |

---

## 3. Proof That `CMemMan` Has NO Sentinel at `m_pMallocPtr`

Disassembly of all bump-allocation and top-retraction paths proves:
1. **`CMemMan::_initHeap` (`0x00107038`):** Sets `m_pMallocPtr = m_pMallocTop`, `m_pMallocPrev = 0`. Writes **no** sentinel at `m_pMallocPtr`.
2. **`CMemMan::__alloc` (`0x001076D0..0x001076F0`):** Writes header of new block `$s1` (`8($s1) = m_pMallocPrev`, `0xc($s1) = size`, `sd $zero, 0($s1)`), advances `m_pMallocPtr = $s1 + 0x10 + size`, updates `m_pMallocPrev = $s1`. Writes **nothing** at the new `m_pMallocPtr`.
3. **`CMemMan::__allocAligned` (`0x00107D60..0x00107D7C`):** Identical — updates `m_pMallocPtr` and `m_pMallocPrev`, writes **nothing** at `m_pMallocPtr`.
4. **`CMemMan::release` (`0x00108290..0x00108370`):** Correctly checks `if ($s0 == m_pMallocPrev)` and walks backward via `8($a3)` starting from `m_pMallocPrev->prev`, retracting `m_pMallocPtr` and `m_pMallocPrev` cleanly.
5. **Empirical Save-State Proof:**
   - In `SLUS-20983 (A8AC1401).01.p2s` (fresh peak `m_pMallocPtr = 0x01FB6FF0`), `*(m_pMallocPtr + 8) == 0x00000000`.
   - In `SLUS-20983 (A8A2C8A1).01.p2s` (retracted `m_pMallocPtr = 0x01A3A530`), `*(m_pMallocPtr + 8) == 0x01A3A260` (stale leftover header from an earlier allocation, NOT a maintained sentinel).

---

## 4. Architectural Conclusion

Because `CMemMan` maintains `m_pMallocPrev` (`0x002D915C`) across **every** allocation, split, merge, and release — and never maintains a sentinel header at `m_pMallocPtr` — the **smallest, exact architectural fix** for the `0x0010805C` defect in `CMemMan::reconstituteHeap()` is reading `m_pMallocPrev` (`-0x6EA4($s2)`) when `$t0 == m_pMallocPtr` (`-0x6EA8($s2)`), rather than reading uninitialized memory at `*(m_pMallocPtr + 8)`.
