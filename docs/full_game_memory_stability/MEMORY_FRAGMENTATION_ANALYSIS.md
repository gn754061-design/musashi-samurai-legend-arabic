# Memory Fragmentation Analysis — *Musashi: Samurai Legend* (`CMemMan`)

---

## 1. How `CMemMan` Allocates & Fragments

*Musashi: Samurai Legend* manages its `~25 MiB` EE dynamic heap (`0x006B3A40–0x01FF0000`) with a **two-tier bump + binned free-list allocator**:
1. Small/medium freed blocks are placed into size-classed free bins (`bin[0..N]`).
2. When no bin satisfies a request, `CMemMan::alloc` advances the bump pointer `m_pMallocPtr` upward toward `m_pMallocEnd`.
3. When `m_pMallocPtr + size > m_pMallocEnd`, `CMemMan::alloc` invokes `CMemMan::reconstituteHeap()` (`0x00107F80`), which coalesces physically adjacent free chunks into `bin[0]` and retracts `m_pMallocPtr` **only** if the highest-address block(s) adjacent to `m_pMallocPtr` are free.
4. **Fundamental Engine Limitation:** Because `CMemMan` is non-compacting (it never relocates live pointers), any single long-lived small allocation pinned near the top of the heap prevents `m_pMallocPtr` from retracting past it.

---

## 2. Clean-Boot vs Multi-Hour Fragmentation Evidence

| State | `heap_ptr` | `allocated_bytes` | Fragmented Gap (`(Ptr - Top) - Alloc`) | Largest `bin[0]` Free Block | Contiguous Bump Remaining |
|---|---|---|---|---|---|
| **Clean Boot `Area 1/11` (`UI_FIX_V2`)** | `0x0156DBF0` | `15,256,528 B` (`14.55 MiB`) | `185,824 B` (`181.5 KiB`) | `0 B` | `11,019,280 B` (`10.51 MiB`) |
| **Clean Boot `Area 3/7` (`UI_FIX_V2`)** | `0x019A08B0` | `19,733,952 B` (`18.82 MiB`) | `183,680 B` (`179.4 KiB`) | `0 B` | `6,616,912 B` (`6.31 MiB`) |
| **Peak `Area 4/6` (`10.62 MiB` scene)** | `0x01D90630` | `23,224,544 B` (`22.15 MiB`) | `742,080 B` (`724.7 KiB`) | — | `2,488,784 B` (`2.37 MiB`) |
| **User's Multi-Hour Save State (`Area 3/7`, Pre-Patch `0x01FC0000`)** | **`0x01FB6FF0`** | `~17.6 MiB` | **`~8.6 MiB` (severe fragmentation)** | **`67,056 B` (`65.5 KiB`)** | **`36,880 B` (FAILED `Area3DLL.rel` `117,536 B`)** |
| **Same State Under `UI_FIX_V2` (`0x01FF0000`)** | `0x01FB6FF0` | `~17.6 MiB` | `~8.6 MiB` | `67,056 B` | **`233,488 B` (FITS `Area3DLL.rel` + `115.9 KiB` spare)** |

---

## 3. Key Takeaways

1. **Fragmentation Is Cumulative Over Multi-Hour Play:** On clean boot, `Area 3 Scene 7` has `6.31 MiB` of bump headroom and only `~180 KiB` of fragmentation gap. After hours of continuous play across Hub/Arena/Areas 1–3, pinned blocks pushed `m_pMallocPtr` to `0x01FB6FF0` (`~8.6 MiB` of scattered holes).
2. **Patch Mitigation:** Raising `m_pMallocEnd` to `0x01FF0000` (`+192 KiB`) plus `reconstituteHeap()` at `0x00101EF4` directly resolves the `Area3DLL.rel` (`117,536 B`) failure and provides `12.7×` the localization RAM delta (`+15.1 KiB`).
3. **Practical Player Mitigation for Extreme Multi-Hour Play:** Saving at a save point and soft-resetting/reloading resets `CMemMan` cleanly to `~180 KiB` fragmentation (a standard characteristic of non-compacting PS2 allocators).
