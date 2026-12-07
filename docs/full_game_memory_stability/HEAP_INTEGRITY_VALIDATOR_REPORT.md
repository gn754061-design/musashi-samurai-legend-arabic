# `CMemMan` Read-Only Heap Integrity Validator Report

**Tool Path:** `C:\Users\reva4\Desktop\game\build\tools\musashi_memory_monitor.py`
**Functions Added:**
- `validate_heap_bytes(ee: bytes)` — Full offline 32 MiB EE RAM validator checking every physical block (`56,000+` blocks), every backlink, `m_pMallocPrev` continuity, `m_nAllocatedSize` accounting, and all `64` doubly-linked free chains (`m_pFreeChainHead/Tail[0..63]`).
- `validate_heap_integrity_live(pine)` — Fast read-only live PINE validator checking heap bounds, `m_pMallocPrev + 0x10 + size == m_pMallocPtr`, top `128` physical backlinks, all `64` free-chain head/tail invariants, and native `0xFFFFFFFF` head sentinels.

---

## 1. Native Allocator Structures Recognized (Zero False Positives)

- **`0xFFFFFFFF` Head-Prev Sentinel:** Recognized as the legitimate native head sentinel of every non-empty `m_pFreeChainHead[0..63]` list.
- **No Sentinel at `m_pMallocPtr`:** `m_pMallocPtr + 8` is reported purely as diagnostic telemetry (`m_pMallocPtr_plus8`) and is NOT falsely flagged as corruption when zero.
- **`m_nReservedSize` (`0x70` + initial anchor header = `224 B`):** Accounts for the fixed boot-time offset between `m_nAllocatedSize` and walked physical allocated bytes.

---

## 2. Offline Save-State Validation Results

| Save State | Physical Blocks | Free Blocks | Free Chains Valid | `m_pMallocPtr_plus8` | Result |
|---|---|---|---|---|---|
| `SLUS-20983 (A8A2C8A1).01.p2s` (Area 3 Scene 3, `UI_FIX_V2`) | `56,164` | `2,620` | **`64 / 64` (`100%`)** | `0x01A3A260` (retracted stale header) | **ALL 56,164 physical blocks & 64 free chains PASS** (`224 B` reserved offset) |
| `SLUS-20983 (A8AC1401).01.p2s` (Mid-load frozen Area 3 Scene 7) | `37,454` walked | `168` | Mid-stream snapshot | **`0x00000000` (fresh zero peak!)** | Empirically proves `*(m_pMallocPtr + 8) == 0` at fresh peak |

---

## 3. Live PCSX2 Validation Results (`HEAP_FIX` ISO)

- **4-Build Comparison (`four_build_heap_integrity.csv`):**
  - `HEAP_FIX`: **`4 / 4`** stops (`Area 3/3`, `Area 3/7`, `Area 3/8`, `Area 4/1`) returned `valid=True, errs=0`.
  - Confirmed live that `ptr+8 == 0x00000000` occurs naturally on fresh scene peaks (`Area 3/7`, `Area 4/1`) across `UI_FIX_V1`, `UI_FIX_V2`, and `HEAP_FIX`.
- **Zero-Sentinel Edge Test:** `valid=True, errs=0`.
- **50 Consecutive Multi-Scene Cycles (`heap_fix_50_cycles_integrity.csv`):** **`50 / 50` (`100%`)** returned `valid=True, errs=0` (`0` total invariant errors across all 50 cycles, even while zeroing `*(m_pMallocPtr + 8)` every 5 cycles!).
- **Arena Check (`Area 7/1`):** `valid=True, errs=0`.
