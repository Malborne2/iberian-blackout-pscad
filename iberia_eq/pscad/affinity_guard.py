"""Keep every PSCAD solver (v2.exe) on its own core.

Each queue runner hands out CPUs from its own list, so solvers from parallel queues can all land on cpu 0
(seen 2026-12-16: six solvers pinned to logical CPU 0, each at ~1/6 speed). This guard checks every --every s and
moves any solver whose CPU is shared (or whose mask spans several CPUs) to a free CPU, taking free CPUs in --order
(one logical CPU per physical core, fast cores first). Log: iberia_eq/pscad/logs_s34/affinity_guard.log.

usage: python iberia_eq\\pscad\\affinity_guard.py [--every 30] [--order 0,2,4,6,8,10,12,14,16,18,20,22] [--once]
"""
import argparse, json, os, subprocess, time

ap = argparse.ArgumentParser(); ap.add_argument("--every", type=float, default=30)
ap.add_argument("--order", default="0,2,4,6,8,10,12,14,16,18,20,22"); ap.add_argument("--once", action="store_true")
A = ap.parse_args(); ORDER = [int(c) for c in A.order.split(",")]
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs_s34", "affinity_guard.log")
PS = ("Get-Process v2 -ErrorAction SilentlyContinue | ForEach-Object { [pscustomobject]@{id=$_.Id;"
      "aff=[int64]$_.ProcessorAffinity;t=$_.StartTime.Ticks} } | ConvertTo-Json -Compress")


def log(s):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + s + "\n")


def procs():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", PS], capture_output=True, text=True).stdout.strip()
    if not out: return []
    d = json.loads(out); return d if isinstance(d, list) else [d]


def pin(pid, cpu):
    subprocess.run(["powershell", "-NoProfile", "-Command",
                    f"(Get-Process -Id {pid}).ProcessorAffinity=[IntPtr]{1 << cpu}"], capture_output=True)


def step():
    P = sorted(procs(), key=lambda p: p["t"])          # oldest keeps its CPU
    used, moves = set(), []
    for p in P:
        a = p["aff"]; single = a and not (a & (a - 1))
        c = a.bit_length() - 1 if single else None
        if single and c not in used: used.add(c)
        else: moves.append(p)
    for p in moves:
        c = next((c for c in ORDER if c not in used), None)
        if c is None: log(f"no free cpu for {p['id']}"); continue
        pin(p["id"], c); used.add(c); log(f"pid {p['id']} mask 0x{p['aff']:X} -> cpu {c}")


while True:
    step()
    if A.once: break
    time.sleep(A.every)
