# `CMemMan::reconstituteHeap()` NULL-Dereference Crash — Root Cause Analysis

**Incident Evidence:** `C:\Users\reva4\Documents\PCSX2\logs\emulog.txt` (`12/6/2026 7:28:47 PM`)
**Crash Signature:**
```text
[16294.5156] TLB Miss, pc=0x108060 addr=0xc [load]
[16294.5156] TLB Miss, pc=0x108060 addr=0x0 [load]
[16294.5156] TLB Miss, pc=0x1080b8 addr=0x4 [load]
[16294.5156] TLB Miss, pc=0x1080b8 addr=0x4 [store]
[16294.5156] TLB Miss, pc=0x1080d0 addr=0x8 [load]
```

---

## 1. Exact Retail-Engine Bug in `CMemMan::reconstituteHeap()` (`0x00107F80`)

In the unmodified retail `SLUS_209.83`:
1. The forward scan (`0x00108000..0x00108024`) sums consecutive free blocks starting at `$s0`, advancing `$t0` forward until either a live block is hit or **`$t0 == m_pMallocPtr`** (`0x00108010: sltu $v0, $t0, $a1; beqz $v0, 0x10802c`).
2. `0x00108034` copies `$s1 = $t0` (which `0x001080E4: beq $s1, m_pMallocPtr, 0x107fc8` explicitly expects can equal `m_pMallocPtr`!).
3. **The Bug (`0x0010805C`):** To begin unlinking the merged free blocks from `m_pFreeChainHead/Tail[0..63]` in reverse order, the retail code executes:
   ```mips
   0x0010805C: lw   $t0, 8($t0)   ; BUG when $t0 == m_pMallocPtr!
   ```
   Because `CMemMan` has **no sentinel header at `m_pMallocPtr`** (proven in `ALLOCATOR_INVARIANTS_AUDIT.md`), `*(m_pMallocPtr + 8)` is **`0x00000000`** whenever `m_pMallocPtr` is at a fresh zero-filled high-water mark (such as `0x01FCxxxx` in the expanded heap, or any fresh high-water mark in retail).
4. With `$t0 = 0x00000000`, the loop at `0x00108060..0x001080D8` dereferences `0x0C`, `0x00`, `0x04` (load & store), and `0x08` in an infinite `TLB Miss` loop (matching every single PC and address in `emulog.txt`!).

---

## 2. Contributing Factors (Honest Attribution)

- **Root Defect:** **Pre-existing retail-engine defect** in `CMemMan::reconstituteHeap()` (`0x0010805C`).
- **Why Our `UI_FIX_V2` Build Exposed It After Area 3 Scene 7:**
  1. Expanding `m_pMallocEnd` into the previously untouched zero-filled region `0x01FC0000..0x01FF0000` guaranteed that `*(m_pMallocPtr + 8) == 0x00000000` when `m_pMallocPtr` first entered that region.
  2. Calling `reconstituteHeap()` more frequently (plus rescuing the villager in the bubble, freeing objects near the top of the heap) triggered coalescing right up to `m_pMallocPtr` while `*(m_pMallocPtr + 8)` was still zero.
- **MTVU Note:** `emulog.txt` line 169 logged `MTVU speedhack is enabled, saved states may not be stable`, but the crash at `0x00108060` is **100% deterministic from the `0x0010805C` NULL dereference** — NOT an MTVU emulator bug.

---

## 3. Audit of the 48-Byte Fix (`apply_reconstitute_heap_null_fix.py`)

- **Hook (`0x0010805C`):** `j 0x003AB9A0` (delay slot `0x00108060: addiu $a1, $a1, 0x10` unchanged; cave returns to `0x00108064`, so `addiu` runs once on entry and once per loop iteration).
- **Cave (`0x003AB9A0..0x003AB9CF`, 48 bytes in `.sndata`):**
  - Loads `$v0 = m_pMallocPtr` (`-0x6EA8($s2)`).
  - If `$t0 == m_pMallocPtr`, loads `$t0 = m_pMallocPrev` (`-0x6EA4($s2)`) — the exact last physical block immediately below `m_pMallocPtr`.
  - Otherwise loads `$t0 = 8($t0)` (original behavior).
  - Defensive `beqz $t0, 0x003AB9C8 -> j 0x001080DC` ensures `m_nAllocSema` is always released via `0x001081A0` and prevents any NULL-deref crash (never triggered on any valid heap because `m_pMallocPrev != NULL` whenever `$s0 < m_pMallocPtr`).
- **Invariant Preservation:** Every free block in `[$s0 .. m_pMallocPtr)` is completely unlinked from its bin before `0x00107FC8` retracts `m_pMallocPtr = $s0` and sets `m_pMallocPrev = $s0->prev`. Zero lost blocks, zero duplicate bin entries, zero register clobber (`$v0` is overwritten at `0x00108070`).
