# Musashi Memory Monitor — Developer User Guide

**Tool Path:** `C:\Users\reva4\Desktop\game\build\tools\musashi_memory_monitor.py` (Docker path: `/work/tools/musashi_memory_monitor.py`)
**Mode:** External, **strictly read-only** PINE IPC monitor (zero bytes written to ISO or EE RAM).

---

## 1. Purpose

`musashi_memory_monitor.py` attaches to a running PCSX2 instance over the PINE IPC socket and samples live *Musashi: Samurai Legend* (`SLUS-20983`) engine memory telemetry without modifying game execution or build artifacts.

---

## 2. Tracked Engine Metrics

| Category | EE Address / Symbol | Fields Reported |
|---|---|---|
| **Scene / State** | `CGame` (`0x0041C900`) | Current `area_id`, `scene_id`, respawn/transition flags |
| **Heap Bounds** | `CMemMan` (`0x0043B340`) | `m_pMallocTop`, `m_pMallocEnd`, `m_pMallocPtr`, `bump_free_bytes` (`End - Ptr`) |
| **Live Allocation** | `CMemMan::m_nAllocatedSize` | Total live allocated bytes, fragmented hole bytes (`(Ptr - Top) - Allocated`) |
| **Free-List Health** | `CMemMan::bin[0]` | Free block count, total `bin[0]` free bytes, **largest contiguous free block** |
| **Loader Status** | `CRcf` (`0x0043B100`) | Active loading state / stall detection |
| **Custom Feature State** | `g_sprint` / Respawn globals | Sprint active flag, respawn checkpoint state |

---

## 3. Usage Examples

### One-Shot Snapshot (Default PINE Slot `28011` or Isolated QA Slot `28015`)
```bash
python3 /work/tools/musashi_memory_monitor.py --slot 28015 --once
```

### Continuous CSV Logging (e.g., 1 Hz for 10 Minutes)
```bash
python3 /work/tools/musashi_memory_monitor.py --slot 28015 --interval 1.0 --duration 600 --csv /work/research/full_game_memory_stability/session_log.csv
```

### JSON Summary Export
```bash
python3 /work/tools/musashi_memory_monitor.py --slot 28015 --once --json /tmp/mem_snapshot.json
```

---

## 4. Warning Thresholds

| Condition | Threshold | Interpretation |
|---|---|---|
| **Bump Headroom Warning** | `bump_free_bytes < 512 KiB` | Heap approaching `m_pMallocEnd` (`0x01FF0000`) |
| **Bump Headroom Critical** | `bump_free_bytes < 256 KiB` | High risk of `.rel` or large `.VTM` allocation failure if `bin[0]` is fragmented |
| **Fragmentation Alert** | `largest_bin0_block < 128 KiB` while `bump_free_bytes < 256 KiB` | Direct precursor to `CRcf::_readRCFProc` OOM stall |
| **Leak Alert** | Monotonic upward drift of `m_nAllocatedSize` across identical scene/respawn cycles (`> +4 KiB/cycle`) | Indicates unreleased per-transition or per-respawn allocation |
