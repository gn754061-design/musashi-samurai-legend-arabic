# Allocation Failure Recovery Audit (`0x00101EF4` -> `CMemMan::reconstituteHeap`)

**Patched Site:** `0x00101EF4` in `CRcf::_readRCFProc` (`jal 0x00107F80`)
**Target Routine:** `0x00107F80` (`CMemMan::reconstituteHeap()`)

---

## 1. Static Thread-Safety & Calling-Convention Verification

- **Native Callers in `ORIG_EN`:** 6 native call sites, **including `0x001025C4` (`CRcf::_parseRCF_EntryFile+0x15C`, the exact same `CRcf` loading thread as `0x00101EF4`)**, plus `CMemMan::alloc` (`0x001074B4`) and `CMemMan::allocAligned` (`0x00107B2C`).
- **Synchronization:** Acquires `WaitSema(m_nAllocSema)` / releases `SignalSema(m_nAllocSema)`.
- **Pointer Safety:** Takes 0 args, preserves `$s0–$s3, $ra`, coalesces adjacent free blocks into `bin[0]`, retracts `m_pMallocPtr` when top blocks are free, and **never relocates live pointers**.

---

## 2. Phase 2 Live Runtime Verification (Isolated PCSX2 PINE Diagnostic)

Tested on unmodified `UI_FIX_V2.iso` using development-only PINE RAM probing (`run_phase2_part1_compare_oom_ui.py`, `DISPLAY=:102`, `PINESlot=28015`):

| Step | Action | Observed Live Engine State | Verification Result |
|---|---|---|---|
| **Pre-Probe** | Normal `UI_FIX_V2` state | `heap_end = 0x01FF0000`, `heap_ptr = 0x01496680`, `stk = 9,036 B` | Baseline |
| **Probe B1 (Genuine OOM)** | Temporarily constrained `m_pMallocEnd = 0x014A6680` (`+64 KiB` above `heap_ptr`), triggered full scene reload, observed 6.0 s | `stalled = True` (zero crash, zero exception); **`m_pMallocPtr` retracted from `0x01496680` down to `0x01193140` (`-3.16 MiB` reclaimed!)**, `bin0_blocks = 2`, `bin0_max = 1,280 B`, `stk = 9,036 B` | **CONFIRMED:** `reconstituteHeap()` runs cleanly, reclaims/coalesces free blocks, and genuine unrecoverable OOM loops safely without crashing |
| **Probe B2 (Mid-Stall Recovery)** | Restored `m_pMallocEnd = 0x01FF0000` while `CRcf::_readRCFProc` was actively retrying | `CRcf::_readRCFProc` **immediately resumed allocation** (`ptr` grew `0x01193140 -> 0x01496970`, `alloc = 13,650,608 B`), completed scene loading, and returned to full 60 FPS gameplay (`screenshots/phase2_oom_recovered_area3_s7.png`) | **PASS:** Retry loop + `0x00101EF4` recovery resumes loading cleanly with zero corruption |

---

## 3. Honest Limitations

- **Genuine Unrecoverable Exhaustion:** If a scene genuinely requires more contiguous RAM than exists below `0x01FF0000` even after coalescing, `CRcf::_readRCFProc` will still wait indefinitely in its native retry loop (the retail engine has no OOM error dialog).
- **No Speculative Omission:** Unsafe resource skipping or further heap expansion past `0x01FF0000` is intentionally **not** applied.
