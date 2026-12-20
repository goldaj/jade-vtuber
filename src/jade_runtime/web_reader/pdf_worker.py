"""Short-lived, bounded PDF decoder. Input PDF on stdin, text pages on stdout."""
import io
import json
import logging
import os
import sys


def _limit_memory():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        from subprocess import _winapi

        class Basic(ctypes.Structure):
            _fields_ = [
                ("process_time", ctypes.c_longlong), ("job_time", ctypes.c_longlong),
                ("flags", wintypes.DWORD), ("min_ws", ctypes.c_size_t),
                ("max_ws", ctypes.c_size_t), ("active", wintypes.DWORD),
                ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD),
                ("scheduling", wintypes.DWORD),
            ]

        class Limits(ctypes.Structure):
            _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6),
                        ("memory", ctypes.c_size_t), ("other", ctypes.c_size_t * 3)]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateJobObjectW.restype = wintypes.HANDLE
        kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int,
                                                    wintypes.LPVOID, wintypes.DWORD]
        kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        job = kernel.CreateJobObjectW(None, None)
        limits = Limits()
        limits.basic.flags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
        limits.memory = 384 * 1024**2
        if not (job and kernel.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
                and kernel.AssignProcessToJobObject(job, _winapi.GetCurrentProcess())):
            raise OSError("PDF worker cannot set its memory limit")
    elif sys.platform == "linux":
        import resource
        limit = 512 * 1024**2
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))


def read_pdf(data):
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(data), strict=False)
    if reader.is_encrypted and not reader.decrypt(""):
        return {"encrypted": True}
    pages = []
    remaining = 2_500_000
    for i, page in enumerate(reader.pages):
        if i >= 500 or remaining <= 0:
            break
        try:
            text = page.extract_text().strip()
        except Exception:
            text = ""
        pages.append(text[:remaining])
        remaining -= len(text)
    return {"pages": pages, "count": len(reader.pages), "limited": remaining < 0}


if __name__ == "__main__":
    logging.disable(logging.CRITICAL)
    _limit_memory()
    result = read_pdf(sys.stdin.buffer.read())
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8", "replace"))
