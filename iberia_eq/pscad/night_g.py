"""G stage of a cold chain (paper 2026-12-29). g: Granada by clock r 57.22, Badajoz 4a (646.67) parked, as G100. gp: Badajoz 4a on its
relay, Tt1 6.77 s, Vt1 1.07425 + the change of its voltage before the event against v97kb1 (mean r 52-55).
usage: python night_g.py <101..104> g|gp <cpu>"""
import os, re, sys
import numpy as np
import night_common as n
ver, kind, cpu = sys.argv[1:4]
line = next(l for f in sorted(os.listdir(n.HERE)) if re.match(r"queue_jobs_s36v100.*\.txt$", f) for l in open(f"{n.HERE}/{f}", encoding="utf-8") if l.startswith("G100 "))
sets = re.findall(r'--set "([^"]*)"', line)
if kind == "gp":
    def lev(run, build):
        r, v, _ = n.vdf(run, build); m = (r > 52) & (r < 54.9); return float(v[m].mean())
    vt = 1.07425 + lev(f"v{ver}kb1", f"v{ver}k") - lev("v97kb1", "v97k")
    sets = [f"RES_Plant|Sbase=646.67|Vt1={vt:.5f},Tt1=6.77" if s.startswith("RES_Plant|Sbase=646.67|") else s for s in sets]
    open(f"{n.HERE}/night_v{ver}_vt.txt", "w").write(f"{vt:.5f}\n"); print(f"Badajoz 4a relay Vt1 {vt:.5f}, Tt1 6.77")
if int(ver.rstrip("d")) in n.GRA_BLOCK:   # v112d = v112 on the v105 base
    assert sum(s.startswith("RES_Plant|Sbase=394.44|Vt1=1.1000,") for s in sets) == 1
    sets = [s.replace("Vt1=1.1000,", "Vt1=1.5000,") if s.startswith("RES_Plant|Sbase=394.44|") else s for s in sets]
name = f"v{ver}kg" + ("p" if kind == "gp" else "")
if "h" in sys.argv[4:]:   # paper 2026-12-30: every Kiq above 0 halved (screening)
    name += "H"; sets += ["SyncUnit|P0=660.0|Kiq=0.0019435", "SyncUnit|P0=1045.0|Kiq=0.0009725", "SyncUnit|P0=1692.0|Kiq=0.0009725", "SyncUnit|P0=570.0|Kiq=0.0009725", "SyncUnit|P0=290.0|Kiq=0.0009725", "SyncUnit|P0=320.0|Kiq=0.0073115", "SyncUnit|P0=330.0|Kiq=0.0073115", "SyncUnit|P0=600.0|Kiq=0.0025", "SyncUnit|P0=1520.0|Kiq=0.0025", "SyncUnit|P0=760.0|Kiq=0.0025", "SyncUnit|P0=1035.0|Kiq=0.0025", "SyncUnit|P0=621.0|Kiq=0.0025", "SyncUnit|P0=414.0|Kiq=0.0025", "SyncUnit|P0=535.0|Kiq=0.0025"]
if "f" in sys.argv[4:]:   # paper 2026-12-30: Kiq 0 on every SyncUnit (diagnostic; never a base for stage C)
    name += "F"; sets += [f"SyncUnit|P0={p}|Kiq=0.0" for p in ("660.0", "1045.0", "1692.0", "570.0", "290.0", "320.0", "330.0", "600.0", "1520.0", "760.0", "1035.0", "621.0", "414.0", "535.0")]
if "q" in sys.argv[4:]:   # paper 2026-12-30: slower reactive control on G6 and G7 (screening)
    name += "Q"; sets += ["SyncUnit|P0=320.0|Kiq=0.005", "SyncUnit|P0=330.0|Kiq=0.005"]
a = [sys.executable, n.HERE + "/stage_variant.py", "--base", f"v{ver}k", "--from", "b2", "--name", name, "--cpu", cpu]
for s in sets: a += ["--set", s]
sys.stdout.flush(); os.chdir(n.W + "/w36"); raise SystemExit(__import__("subprocess").run(a).returncode)
