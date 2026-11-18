"""Measurement side of the V13/V14 benchmark: run one scenario in fresh processes, alone or as simultaneous copies.

Each timed run is `run_scenario` of run.py (the real runner's loop), called once with all benchmarked algorithms, so
the candidate sets are built once per event and shared, like in a real run. Every process first does a short throw-away
warm-up run (imports, caches), then waits at a barrier so that all copies start the timed part together. Peak memory is
the process' peak working set (Windows: GetProcessMemoryInfo; Unix: getrusage), not the Python heap.
The caller must set OMP/OPENBLAS/MKL_NUM_THREADS=1 before numpy loads (D38); child processes inherit it.
"""
from __future__ import annotations

import ctypes
import multiprocessing as mp
import os
import platform
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any

from ..core.utils import load_config
from .run import run_scenario

_BARRIER = None  # set in each worker by _init_worker; None = no waiting (single process)


def peak_rss_mib() -> float | None:
    """Peak working set of this process in MiB (None if the platform gives no value)."""
    if sys.platform == "win32":
        class Counters(ctypes.Structure):
            """PROCESS_MEMORY_COUNTERS of the Windows API (sizes in bytes)."""
            _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        kernel32.K32GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
        c = Counters()
        c.cb = ctypes.sizeof(c)
        if not kernel32.K32GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
            return None
        return c.PeakWorkingSetSize / 2 ** 20
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # KiB on Linux, bytes on macOS
        return peak / 2 ** 20 if sys.platform == "darwin" else peak / 1024
    except (ImportError, OSError):
        return None


def machine_info() -> dict[str, Any]:
    """Facts about the machine for the report (None where the system gives no value)."""
    info: dict[str, Any] = {"Hệ điều hành": platform.platform(), "Python": sys.version.split()[0],
                            "CPU": platform.processor() or None, "Lõi logic": os.cpu_count(), "Lõi vật lý": None,
                            "RAM tổng (GiB)": None}
    try:
        if sys.platform == "win32":
            out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                  "Get-CimInstance Win32_Processor | ForEach-Object { $_.Name + '|' + $_.NumberOfCores }"],
                                 capture_output=True, text=True, timeout=60, check=False).stdout.strip().splitlines()
            parts = [line.split("|") for line in out if "|" in line]
            if parts:
                info["CPU"] = parts[0][0].strip()
                info["Lõi vật lý"] = sum(int(p[1]) for p in parts)

            class MemStatus(ctypes.Structure):
                """MEMORYSTATUSEX of the Windows API (sizes in bytes)."""
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MemStatus()
            m.dwLength = ctypes.sizeof(m)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                info["RAM tổng (GiB)"] = round(m.ullTotalPhys / 2 ** 30, 1)
        else:
            info["RAM tổng (GiB)"] = round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2 ** 30, 1)
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
        pass
    return info


def _init_worker(barrier) -> None:
    """Pool initializer: keep the shared barrier in this worker process."""
    global _BARRIER
    _BARRIER = barrier


def worker_task(spec: dict[str, Any]) -> dict[str, Any]:
    """Warm up, wait for the other copies, then time one `run_scenario` call; runs inside a worker process.

    `spec`: dataset, instance, severity, seed, algorithms, time_limit (None = configs/experiments.yaml), warmup
    ({dataset, instance, time_limit} or None), barrier_timeout, copy. Returns the rows, the wall time of the timed
    call and this process' peak working set.
    """
    cfg, ev_cfg = load_config("configs/experiments.yaml"), load_config("configs/events.yaml")
    cfg["algorithms"] = list(spec["algorithms"])
    if spec.get("time_limit") is not None:
        cfg["time_limit"] = spec["time_limit"]
    wu = spec.get("warmup")
    if wu:
        run_scenario(wu["dataset"], wu["instance"], spec["severity"], spec["seed"],
                     {**cfg, "time_limit": wu["time_limit"]}, ev_cfg, {}, {})
    if _BARRIER is not None:
        _BARRIER.wait(spec["barrier_timeout"])
    t0 = time.perf_counter()
    rows = run_scenario(spec["dataset"], spec["instance"], spec["severity"], spec["seed"], cfg, ev_cfg, {}, {})
    wall = time.perf_counter() - t0
    return {"copy": spec["copy"], "instance": spec["instance"], "rows": rows, "wall": wall,
            "peak_rss_mib": peak_rss_mib()}


def run_copies(spec: dict[str, Any], n: int) -> list[dict[str, Any]]:
    """Run `n` fresh processes of `spec` at the same time (n = 1: the single "alone" run); one result per copy."""
    ctx = mp.get_context("spawn")
    barrier = ctx.Barrier(n)
    with ProcessPoolExecutor(max_workers=n, mp_context=ctx, initializer=_init_worker, initargs=(barrier,)) as ex:
        futures = [ex.submit(worker_task, {**spec, "copy": i + 1}) for i in range(n)]
        return [f.result() for f in futures]


def run_ram_probes(spec: dict[str, Any], algorithms: list[str]) -> list[dict[str, Any]]:
    """Peak working set per algorithm: one fresh process each (no warm-up, no barrier), run at the same time.

    RAM does not depend on how many probes run together, so they are not timed against each other.
    """
    ctx = mp.get_context("spawn")
    out = []
    with ProcessPoolExecutor(max_workers=len(algorithms), mp_context=ctx, max_tasks_per_child=1) as ex:
        futures = {a: ex.submit(worker_task, {**spec, "algorithms": [a], "warmup": None, "copy": 1})
                   for a in algorithms}
        for algo, fut in futures.items():
            res = fut.result()
            out.append({"algorithm": algo, "instance": spec["instance"], "n_flows": res["rows"][0]["n_flows"],
                        "peak_rss_mib": res["peak_rss_mib"], "wall": res["wall"]})
    return out
