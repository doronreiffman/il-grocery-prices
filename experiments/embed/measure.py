"""Throwaway (docs/embedding-search.md, grade: throwaway). The model step's own measures, with the standard library only,
and section 5's rule for whether a model fits. Imported by model_step.py and run_windows.py; it needs no torch, so its
test runs in the project's .venv on the Mac.

Memory, on Windows: kernel32's K32GetProcessMemoryInfo for this process. PeakWorkingSetSize is the most of its memory
resident at once, mapped files included; PeakPagefileUsage, its peak private bytes, leaves mapped files out, as macOS's
peak memory footprint does. On the Mac nothing is read here: the step is measured from outside by /usr/bin/time -l.

The rule (section 5; its memory measure set by the coordinator on 2026-12-04, after the Mac's first step showed that a
footprint leaves out memory-mapped weights): a model fits when its first step ended without a stop, its full run
projected from the first step is at most 90 minutes, and its memory is at most 3,500 MB (10^6 bytes each). Its memory
is the peak private bytes plus the weights file, unless the weights went into private memory: private bytes grew by at
least half the weights file while the model loaded, so adding the file would count them twice.
"""
import ctypes
import sys

LIMIT_S = 90 * 60
LIMIT_BYTES = 3_500 * 10**6
MARGIN = 1.5                      # the full run's limit: its projection plus half


class MemoryCounters(ctypes.Structure):
    """PROCESS_MEMORY_COUNTERS: two DWORDs, then eight SIZE_Ts (72 bytes on 64-bit Windows)."""
    _fields_ = [("cb", ctypes.c_uint32), ("PageFaultCount", ctypes.c_uint32),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


def _windows_get(counters: MemoryCounters) -> int:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(MemoryCounters), ctypes.c_uint32]
    kernel32.K32GetProcessMemoryInfo.restype = ctypes.c_int
    return kernel32.K32GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb)


def memory(get=None) -> dict | None:
    """This process's memory, in bytes, on Windows (or through `get`, which fills the counters as Windows does and
    returns non-zero); None elsewhere."""
    if get is None:
        if sys.platform != "win32":
            return None
        get = _windows_get
    counters = MemoryCounters()
    counters.cb = ctypes.sizeof(counters)
    if not get(counters):
        raise OSError("K32GetProcessMemoryInfo failed")
    return {"peak_working_set": counters.PeakWorkingSetSize, "peak_private": counters.PeakPagefileUsage,
            "private": counters.PagefileUsage}


class MemoryStatus(ctypes.Structure):
    """MEMORYSTATUSEX: two DWORDs, then seven 64-bit counts (64 bytes)."""
    _fields_ = [("dwLength", ctypes.c_uint32), ("dwMemoryLoad", ctypes.c_uint32),
                ("ullTotalPhys", ctypes.c_uint64), ("ullAvailPhys", ctypes.c_uint64),
                ("ullTotalPageFile", ctypes.c_uint64), ("ullAvailPageFile", ctypes.c_uint64),
                ("ullTotalVirtual", ctypes.c_uint64), ("ullAvailVirtual", ctypes.c_uint64),
                ("ullAvailExtendedVirtual", ctypes.c_uint64)]


def _windows_status(status: MemoryStatus) -> int:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MemoryStatus)]
    kernel32.GlobalMemoryStatusEx.restype = ctypes.c_int
    return kernel32.GlobalMemoryStatusEx(ctypes.byref(status))


def system_memory(get=None) -> dict | None:
    """The machine's memory, in bytes, and the share in use, on Windows (or through `get`); None elsewhere."""
    if get is None:
        if sys.platform != "win32":
            return None
        get = _windows_status
    status = MemoryStatus()
    status.dwLength = ctypes.sizeof(status)
    if not get(status):
        raise OSError("GlobalMemoryStatusEx failed")
    return {"total": status.ullTotalPhys, "available": status.ullAvailPhys, "load_percent": status.dwMemoryLoad}


def projection(wall_s: float, encode_s: float, sample: int, full: int) -> float:
    """The full run's seconds: the first step's start-up once, its encoding scaled from `sample` texts to `full`."""
    return (wall_s - encode_s) + encode_s * full / sample


def fit(first: dict, weights_bytes: int, full: int) -> dict:
    """Section 5's rule on a first step's record (model_step.py's, from Windows): the projection, the full run's limit,
    the memory counted, and whether the model fits, with each reason it does not."""
    if first.get("memory") is None or first.get("private_before_load") is None:
        raise ValueError("the record has no memory reading: the rule reads Windows's (the Mac's is /usr/bin/time's)")
    projected = projection(first["wall_s"], first["encode_s"], first["count"], full)
    grew =first["private_after_load"] - first["private_before_load"]
    in_private = grew >= weights_bytes / 2
    counted = first["memory"]["peak_private"] + (0 if in_private else weights_bytes)
    why = []
    if projected > LIMIT_S:
        why.append(f"projected full run {projected / 60:.1f} min, over {LIMIT_S // 60} min")
    if counted > LIMIT_BYTES:
        why.append(f"memory {counted / 1e6:,.0f} MB, over {LIMIT_BYTES / 1e6:,.0f} MB")
    return {"projected_s": round(projected, 1), "limit_s": round(projected * MARGIN, 1), "weights_bytes": weights_bytes,
            "weights_in_private": in_private, "memory_counted": counted, "fits": not why, "why": why}
