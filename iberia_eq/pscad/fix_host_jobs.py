"""Repair (S34 sec 128): set the CPU rate of every job object held open by a process (default: the running
affinity_guard.py) to --rate cores.

Why: each guard restart put the PSCAD hosts into a NEW capped job nested in the old one; a nested job's hard cap is a
fraction of its parent's, so 0.3 core x 0.3/24 starved the hosts (~0.004 core). The outer jobs have no handle left;
the inner ones are held by the running guard. This script lists that process's handles (NtQuerySystemInformation,
SystemExtendedHandleInformation), duplicates each, keeps those that answer a job query, and sets their hard cap.
With --rate 24 (100 % of the parent) the inner job adds no limit, so the outer 0.3-core cap governs.

usage: python iberia_eq\\pscad\\fix_host_jobs.py [--pid <guard pid>] [--rate 24]
"""
import argparse, ctypes, psutil
from ctypes import wintypes as W

ap = argparse.ArgumentParser(); ap.add_argument("--pid", type=int); ap.add_argument("--rate", type=float, default=24.0)
A = ap.parse_args()
if A.pid is None:
    A.pid = next(p.pid for p in psutil.process_iter(["name", "cmdline"])
                 if (p.info["name"] or "").lower().startswith("python") and any("affinity_guard.py" in c for c in (p.info["cmdline"] or [])))
nt = ctypes.WinDLL("ntdll"); k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.OpenProcess.restype = W.HANDLE; k32.GetCurrentProcess.restype = W.HANDLE
k32.DuplicateHandle.argtypes = [W.HANDLE, W.HANDLE, W.HANDLE, ctypes.POINTER(W.HANDLE), W.DWORD, W.BOOL, W.DWORD]
k32.QueryInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD)]
k32.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
k32.CloseHandle.argtypes = [W.HANDLE]


class ENTRY(ctypes.Structure):
    _fields_ = [("Object", ctypes.c_void_p), ("Pid", ctypes.c_size_t), ("Handle", ctypes.c_size_t), ("Access", W.ULONG),
                ("BT", W.USHORT), ("Type", W.USHORT), ("Attr", W.ULONG), ("Res", W.ULONG)]
class RATE(ctypes.Structure): _fields_ = [("ControlFlags", W.DWORD), ("CpuRate", W.DWORD)]


size = 1 << 22
while True:
    buf = ctypes.create_string_buffer(size); ret = W.ULONG(0)
    st = nt.NtQuerySystemInformation(0x40, buf, size, ctypes.byref(ret)) & 0xFFFFFFFF
    if st == 0xC0000004: size *= 2; continue                  # STATUS_INFO_LENGTH_MISMATCH
    if st: raise OSError(f"NtQuerySystemInformation 0x{st:X}")
    break
n = ctypes.c_size_t.from_buffer(buf).value; off = 2 * ctypes.sizeof(ctypes.c_size_t)
ents = (ENTRY * n).from_buffer(buf, off)
src = k32.OpenProcess(0x0040, False, A.pid)                    # PROCESS_DUP_HANDLE
me = k32.GetCurrentProcess(); fixed = 0
for e in ents:
    if e.Pid != A.pid: continue
    h = W.HANDLE()
    if not k32.DuplicateHandle(src, W.HANDLE(e.Handle), me, ctypes.byref(h), 0, False, 2): continue   # SAME_ACCESS
    r = RATE(); got = W.DWORD()
    if k32.QueryInformationJobObject(h, 15, ctypes.byref(r), ctypes.sizeof(r), ctypes.byref(got)):
        new = RATE(0x1 | 0x4, max(1, min(10000, int(round(A.rate / psutil.cpu_count() * 10000)))))
        ok = k32.SetInformationJobObject(h, 15, ctypes.byref(new), ctypes.sizeof(new))
        print(f"job handle 0x{e.Handle:X}: rate {r.CpuRate} -> {new.CpuRate} {'ok' if ok else 'FAILED %d' % ctypes.get_last_error()}")
        fixed += 1
    k32.CloseHandle(h)
print(f"{fixed} job objects updated in pid {A.pid}")
