#!/usr/bin/env python3
"""Windows Job Object lifecycle manager for guaranteed child process-tree termination."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import subprocess
import sys
from typing import Any

import psutil

if sys.platform == "win32":
    _k32 = ctypes.windll.kernel32
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x00002000
    JobObjectExtendedLimitInformation = 9

    class _IO_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("ReadOperationCount", ctypes.c_uint64),
            ("WriteOperationCount", ctypes.c_uint64),
            ("OtherOperationCount", ctypes.c_uint64),
            ("ReadTransferCount", ctypes.c_uint64),
            ("WriteTransferCount", ctypes.c_uint64),
            ("OtherTransferCount", ctypes.c_uint64),
        ]

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("BasicLimitInformation", _JOBOBJECT_BASIC_LIMIT_INFORMATION),
            ("IoInfo", _IO_COUNTERS),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]


class ProcessJob:
    """Manages a Windows Job Object handle across the full execution lifecycle."""

    def __init__(self) -> None:
        self._handle: int | None = None
        if sys.platform == "win32":
            h = _k32.CreateJobObjectW(None, None)
            if not h:
                raise ctypes.WinError()
            info = _JOBOBJECT_EXTENDED_LIMIT_INFORMATION()
            info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            ok = _k32.SetInformationJobObject(
                h,
                JobObjectExtendedLimitInformation,
                ctypes.byref(info),
                ctypes.sizeof(info),
            )
            if not ok:
                _k32.CloseHandle(h)
                raise ctypes.WinError()
            self._handle = h

    def assign(self, proc: subprocess.Popen[Any]) -> None:
        if sys.platform == "win32" and self._handle:
            # _handle inside Popen is a Win32 process handle on Windows
            proc_handle = int(proc._handle)  # type: ignore[attr-defined]
            if not _k32.AssignProcessToJobObject(self._handle, proc_handle):
                raise ctypes.WinError()

    def terminate(self, exit_code: int = 1) -> None:
        if sys.platform == "win32" and self._handle:
            _k32.TerminateJobObject(self._handle, exit_code)

    def close(self) -> None:
        if sys.platform == "win32" and self._handle:
            _k32.CloseHandle(self._handle)
            self._handle = None


def force_suspend_tree(pid: int) -> list[int]:
    """Emergency unsafe OS-level suspend of process + descendants."""
    affected: list[int] = []
    try:
        parent = psutil.Process(pid)
        procs = [parent, *parent.children(recursive=True)]
        for p in procs:
            try:
                p.suspend()
                affected.append(p.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except psutil.NoSuchProcess:
        pass
    return affected


def force_resume_tree(pid: int) -> list[int]:
    """Resume a previously force-suspended process tree."""
    affected: list[int] = []
    try:
        parent = psutil.Process(pid)
        procs = [*parent.children(recursive=True), parent]
        for p in procs:
            try:
                p.resume()
                affected.append(p.pid)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except psutil.NoSuchProcess:
        pass
    return affected
