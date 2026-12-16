"""Test (S34 sec 125): does a built v2.exe run when hooked to an IDLE PSCAD window (owner's run_v2_sa.ps1 idea), and does
that save host CPU or run faster than a normal PSCAD-driven run?

1. launches its own PSCAD (mhi.pscad.launch, licence check as run_v2.py), loopback address;
2. lists the ports that PSCAD listens on (30000-39999 = candidate solver/licence ports);
3. for each candidate: writes a config with -host/-port (from v2_sa.config), starts the solver of the built test case
   (default <root>\\strm_sa, 0.5 s tst_logic), pinned to --cpu; a solver with no CPU after --probe s is killed (refused);
4. on the first port that computes: samples host and solver CPU until the solver ends (or --timeout), then compares its
   .out files with the reference run (C:\\PSCAD_work\\v2_runs\\strm_off: normal run, host 1.70 cores, 796 s/s);
5. closes its PSCAD and kills its solver.
usage: python iberia_eq\\pscad\\idle_host_probe.py [--case C:\\PSCAD_work\\claude-main\\strm_sa] [--cpu 12] [--timeout 900]
Output: iberia_eq/pscad/logs_s34/idle_host_probe.txt
"""
import argparse, glob, os, subprocess, sys, time
import numpy as np, psutil
import mhi.pscad

ap = argparse.ArgumentParser(); ap.add_argument("--case", default=r"C:\PSCAD_work\claude-main\strm_sa")
ap.add_argument("--ref", default=r"C:\PSCAD_work\v2_runs\strm_off"); ap.add_argument("--cpu", type=int, default=12)
ap.add_argument("--probe", type=float, default=30); ap.add_argument("--timeout", type=float, default=900); A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, "logs_s34", "idle_host_probe.txt"); LOG = []
def L(*x):
    s = " ".join(str(v) for v in x); print(s, flush=True); LOG.append(s)
    os.makedirs(os.path.dirname(OUT), exist_ok=True); open(OUT, "w").write("\n".join(LOG) + "\n")

B = os.path.join(A.case, "v2.gf81_x86"); EXE = os.path.join(B, "v2.exe")
for f in glob.glob(os.path.join(B, "v2_*.out")): os.remove(f)
os.environ["PATH"] = r"C:\Program Files\GFortran\8.1\x86\bin" + os.pathsep + os.environ.get("PATH", "")
before = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "pscad.exe"}
pscad = mhi.pscad.launch(minimize=False, splash=False, timeout=60)
from pscad_licence import ensure_licence
if not ensure_licence(pscad, L): L("no licence"); sys.exit(7)
if pscad.settings().get("ip_address") != "127.0.0.1": pscad.settings(ip_address="127.0.0.1")
host = next((p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "pscad.exe" and p.pid not in before), None)
if host is None: L("own PSCAD not found"); sys.exit(2)
try: host.cpu_affinity(list(range(8, 24)))
except psutil.Error: pass
time.sleep(10)
ports = sorted({c.laddr.port for c in host.net_connections(kind="tcp") if c.status == psutil.CONN_LISTEN})
L(f"own PSCAD pid {host.pid}; listening ports {ports}")
h0 = sum(host.cpu_times()[:2]); time.sleep(10); L(f"idle host CPU {(sum(host.cpu_times()[:2]) - h0) / 10:.2f} cores")
base = [l for l in open(os.path.join(B, "v2_sa.config")) if not l.startswith(("-host", "-port"))]
res = None
for port in [p for p in ports if 30000 <= p < 40000]:
    cfg = os.path.join(B, "_idle.config"); lines = []
    for l in base:
        lines.append(l)
        if l.startswith("-id"): lines += ['-host "127.0.0.1"\n', f'-port "{port}"\n']
    open(cfg, "w").write("".join(lines))
    so = open(os.path.join(B, f"idle_{port}_stdout.txt"), "w")
    pr = subprocess.Popen([EXE, "-v5", "-config", "_idle.config"], cwd=B, stdout=so, stderr=subprocess.STDOUT)
    sp = psutil.Process(pr.pid)
    try: sp.cpu_affinity([A.cpu])
    except psutil.Error: pass
    t0 = time.time(); time.sleep(A.probe)
    cpu = sum(sp.cpu_times()[:2]) if pr.poll() is None else 0.0
    if pr.poll() is not None or cpu < 1.0:
        L(f"port {port}: refused/idle (exit {pr.poll()}, solver CPU {cpu:.1f} s in {A.probe:.0f} s)")
        if pr.poll() is None: pr.kill()
        continue
    L(f"port {port}: solver computing ({cpu:.1f} s CPU in {A.probe:.0f} s); measuring to the end")
    hs, ss, ts = sum(host.cpu_times()[:2]), cpu, time.time()
    while pr.poll() is None and time.time() - t0 < A.timeout:
        time.sleep(2)
        try: he, se = sum(host.cpu_times()[:2]), sum(sp.cpu_times()[:2])
        except psutil.Error: break
    w = time.time() - ts
    if pr.poll() is None: pr.kill(); L("timeout: solver killed")
    res = (port, w, (he - hs) / w, (se - ss) / w, time.time() - t0); break
if res:
    port, w, hc, sc, tot = res
    L(f"hooked run: exit {pr.returncode}; wall {tot:.0f} s total; host {hc:.2f} cores; solver {sc:.2f} cores")
    a, b = sorted(glob.glob(os.path.join(B, "v2_*.out"))), sorted(glob.glob(os.path.join(A.ref, "v2_*.out")))
    d, rows = 0.0, None
    for x, y in zip(a, b):
        try:
            X, Y = np.loadtxt(x), np.loadtxt(y); n = min(len(X), len(Y)); rows = (len(X), len(Y)); d = max(d, float(np.abs(X[:n] - Y[:n]).max()))
        except Exception as e: L(f"  {os.path.basename(x)}: {e}")
    if a: L(f"  last t {np.loadtxt(a[0])[-1, 0]:.3f} s -> {tot / max(np.loadtxt(a[0])[-1, 0], 1e-9):.0f} s wall per simulated s (incl. start)")
    L(f".out files {len(a)} vs reference {len(b)}; rows {rows}; max |diff| {d:.3g}")
else:
    L("no port of the idle PSCAD drove the solver")
try: pscad.quit()
except Exception: pass
time.sleep(5)
if host.is_running(): host.kill()
