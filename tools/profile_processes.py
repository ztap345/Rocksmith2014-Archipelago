"""Read-only Windows process sampling; frame times come from Afterburner/RTSS.

Captures Rocksmith and Python processes without attaching a debugger or injecting code.
Python PIDs are distinguished using the AP logs; sampler_pid identifies this tool itself.
"""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time


class ProcessEntry(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("usage", wintypes.DWORD), ("pid", wintypes.DWORD),
                ("heap", ctypes.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                ("parent", wintypes.DWORD), ("priority", wintypes.LONG), ("flags", wintypes.DWORD),
                ("name", wintypes.WCHAR * 260)]


class MemoryCounters(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in ("peak_working_set", "working_set", "peak_paged_pool",
        "paged_pool", "peak_nonpaged_pool", "nonpaged_pool", "pagefile", "peak_pagefile", "private")]


def filetime(value):
    return (value.dwHighDateTime << 32) | value.dwLowDateTime


def cpu_percent(previous, current, elapsed, processors):
    """One-core percentage and machine-normalized percentage; first/reused PIDs are unknown."""
    if (previous is None or previous["created"] != current["created"] or elapsed <= 0
            or current["cpu_s"] < previous["cpu_s"]):
        return None, None
    one_core = 100 * (current["cpu_s"] - previous["cpu_s"]) / elapsed
    return one_core, one_core / processors


class WindowsProcesses:
    def __init__(self):
        if os.name != "nt":
            raise OSError("This sampler requires Windows.")
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        signatures = {
            "CreateToolhelp32Snapshot": ([wintypes.DWORD, wintypes.DWORD], wintypes.HANDLE),
            "Process32FirstW": ([wintypes.HANDLE, ctypes.POINTER(ProcessEntry)], wintypes.BOOL),
            "Process32NextW": ([wintypes.HANDLE, ctypes.POINTER(ProcessEntry)], wintypes.BOOL),
            "OpenProcess": ([wintypes.DWORD, wintypes.BOOL, wintypes.DWORD], wintypes.HANDLE),
            "CloseHandle": ([wintypes.HANDLE], wintypes.BOOL),
            "GetProcessTimes": ([wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4, wintypes.BOOL),
        }
        for name, (arguments, result) in signatures.items():
            function = getattr(self.kernel, name)
            function.argtypes, function.restype = arguments, result
        self.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(MemoryCounters), wintypes.DWORD]
        self.psapi.GetProcessMemoryInfo.restype = wintypes.BOOL

    def read(self):
        snapshot = self.kernel.CreateToolhelp32Snapshot(2, 0)  # TH32CS_SNAPPROCESS
        if snapshot == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        entry = ProcessEntry()
        entry.size = ctypes.sizeof(entry)
        try:
            present = self.kernel.Process32FirstW(snapshot, ctypes.byref(entry))
            while present:
                if entry.name.lower() in {"rocksmith2014.exe", "python.exe", "pythonw.exe"}:
                    # Query + memory-read rights only; never suspend/write/inject.
                    handle = self.kernel.OpenProcess(0x1000 | 0x10, False, entry.pid)
                    if handle:
                        try:
                            created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
                            memory = MemoryCounters()
                            memory.size = ctypes.sizeof(memory)
                            if (self.kernel.GetProcessTimes(handle, ctypes.byref(created), ctypes.byref(exited),
                                                           ctypes.byref(kernel), ctypes.byref(user))
                                    and self.psapi.GetProcessMemoryInfo(handle, ctypes.byref(memory), memory.size)):
                                yield {"pid": entry.pid, "name": entry.name, "created": filetime(created),
                                       "cpu_s": (filetime(kernel) + filetime(user)) / 10_000_000,
                                       "working_set_bytes": memory.working_set, "private_bytes": memory.private,
                                       "threads": entry.threads}
                        finally:
                            self.kernel.CloseHandle(handle)
                    else:
                        yield {"pid": entry.pid, "name": entry.name, "error": ctypes.get_last_error()}
                present = self.kernel.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            self.kernel.CloseHandle(snapshot)


def capture(output, label, seconds, interval):
    processes = WindowsProcesses()
    output.parent.mkdir(parents=True, exist_ok=True)
    processors = os.cpu_count() or 1
    previous, previous_time = {}, None
    started = time.monotonic()
    with output.open("x", encoding="utf-8") as stream:
        def emit(data):
            stream.write(json.dumps(data, allow_nan=False) + "\n")
            stream.flush()
        emit({"type": "metadata", "label": label, "sampler_pid": os.getpid(),
              "logical_processors": processors, "interval_s": interval, "duration_s": seconds,
              "started_utc": datetime.now(timezone.utc).isoformat()})
        while True:
            now = time.monotonic()
            if now - started >= seconds:
                break
            current = list(processes.read())
            for row in current:
                if "error" not in row:
                    one, machine = cpu_percent(previous.get(row["pid"]), row,
                                               now - previous_time if previous_time is not None else 0, processors)
                    row.update(cpu_pct_one_core=one, cpu_pct_machine=machine)
                emit({"type": "sample", "elapsed_s": now - started,
                      "utc": datetime.now(timezone.utc).isoformat(), **row})
            previous = {row["pid"]: row for row in current if "error" not in row}
            previous_time = now
            time.sleep(min(interval, max(0, seconds - (time.monotonic() - started))))
    print(f"Saved {label}: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=150)
    parser.add_argument("--interval", type=float, default=1)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 3600 or not 0.5 <= args.interval <= 60:
        parser.error("Use 1–3600 seconds and a 0.5–60 second sampling interval.")
    try:
        capture(args.output, args.label, args.seconds, args.interval)
    except (OSError, KeyboardInterrupt) as error:
        raise SystemExit(f"Capture stopped: {error}") from None


if __name__ == "__main__":
    main()
