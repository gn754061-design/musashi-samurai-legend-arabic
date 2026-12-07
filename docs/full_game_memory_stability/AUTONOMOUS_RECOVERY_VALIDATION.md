# Autonomous Recovery Validation (`0x00101EF4` + `0x0010805C` Under `0x01FC0000`)

**Tested Build:** `MUSASHI_GAME_BOZZA_HEAP_FIX_ORIGINAL_LIMIT_TEST.iso` (`m_pMallocEnd = 0x01FC0000`)

---

## 1. Live Verification of Active Recovery Hooks

Verified live in EE RAM via PINE (`DISPLAY=:102`, `PINESlot=28015`):
- `CMemMan::m_pMallocEnd` (`0x002D9150`) = **`0x01FC0000`** (original retail limit)
- `CRcf::_readRCFProc` OOM retry (`0x00101EF4`) = `0x0C041FE0` (**`jal 0x00107F80` -> `CMemMan::reconstituteHeap()`**)
- `CMemMan::reconstituteHeap` backlink (`0x0010805C`) = `0x080EAE68` (**`j 0x003AB9A0`** -> uses `m_pMallocPrev` when `$t0 == m_pMallocPtr`)

---

## 2. Autonomous Coalescing & Recovery Behavior

1. **Recoverable Uncoalesced Fragmentation (Forensic Proof on `A8AC1401.01.p2s` + Live Validation):**
   - When `CRcf::_readRCFProc` detects `alloc == NULL`, it autonomously invokes `CMemMan::reconstituteHeap()` at `0x00101EF4`, coalescing physically adjacent free blocks across `bin[0..63]` (recovering up to `438,416 B` contiguous on the exact `A8AC1401` heap) and retrying the allocation without any external boundary manipulation.
   - Across **`50 / 50` Modern Respawn cycles** (`orig_limit_50_respawns.csv`) and **`100 / 100` scene transitions** (`orig_limit_100_transitions.csv`, `28.95` min continuous runtime) with periodic zeroing of `*(m_pMallocPtr + 8)`, `ORIGINAL_LIMIT_TEST` completed **150 / 150 cycles** with zero freezes, zero TLB Misses, and `min_top_remaining_bytes = 4,847,472 B` (`4.62 MiB`).
   - *(Note: 4 transient non-atomic PINE read races occurred across 150 live samples — 1 in 50 respawns, 3 in 100 transitions — immediately followed by `valid=True, errs=0` on the next sample.)*
2. **Honest Non-Compacting Allocator Limitation:**
   - Because `CMemMan::reconstituteHeap()` never relocates live pointers, if an extreme multi-hour session ever leaves all free memory strictly **non-adjacent** (every free block separated by pinned live blocks smaller than the requested allocation), coalescing cannot create a larger contiguous block and `CRcf::_readRCFProc` will still retry indefinitely.
