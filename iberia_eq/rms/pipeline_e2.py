r"""Twin pipeline after the driver-shape refit (S31 sec 87), unattended, on the compact cores 8-15.

usage: python iberia_eq\rms\pipeline_e2.py      (background; log sweep/pipeline_e2.log)
1 wait for lsq_e2b (Fig 3-5 driver shape) to finish; read its final levers;
2 full twin run e2b_full (final pre-76 levers + c7 cascade block), score and Carmona benchmark printed;
3 PSCAD v17: when its stage A is done, if any final lever differs > 1 % from v17's launch values, v17's own B1 is stopped
  (its build_rt process by PID, its solver by executable path) and v17e (B1 -> B2 -> C from v17a.snp, twin_to_bvariant.py)
  takes its place on core 0; a drift watcher (event_watch.py --drift, twin e2b_full) runs on the B1 stage;
4 CMA c9: cascade block 76-80.2 on the e2b prefix (13 workers, --krt, SCORE_WT 3 / KEY 0.5 / RMAX 80.2, from c7_g21_03);
5 clean-up: npz of e2b steps and c9 candidates other than the finals / best are deleted (RUNLOG sec 85 practice).
"""
import ast, os, re, subprocess, sys, time
import psutil
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, "..", "pscad"); LOG = os.path.join(H, "sweep", "pipeline_e2.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
psutil.Process().cpu_affinity(list(range(8, 16)))               # children inherit the compact cores
PY = sys.executable
# 1
while True:
    t = open(os.path.join(H, "sweep", "lsq_e2b.log"), encoding="utf-8").read()
    m = re.search(r"done: (\{.*\})", t)
    if m: break
    time.sleep(30)
F = {k: float(v) for k, v in ast.literal_eval(re.sub(r"np\.float64\(([^)]*)\)", r"\1", m.group(1))).items()}
log(f"e2b final: {F}")
# 2
AGG = "20.00:0.1192:3.757 28.00:0.2500:1.292 54.82:0.6308:0.359"
CAS = "--nuc-uf 47.5:0.2:G2=47.914,G1=46.457,G3=46.457 --kiq-rt-ramp 3.31 --kiq-rt 132 --oos-delay 0.00"
EX = "--dg 456 --pv-dv 9 21 --drv-shape fig3-5"
env = dict(os.environ, DES="v6j_x16", GRA=f"{F['GRA']:.3f}", G1=f"{F['G1']:.6f}", G6B=f"{F['G6B']:.6f}", KQ2=f"{F['KQ2']:.6f}",
           USET2=f"G6_SW_CCGT=Kdrp={F['KD6']:.3f}+G1_Almaraz_II=Kdrp={F['KD1']:.3f}", SCORE_WT="3", SCORE_KEY="0.5", SCORE_RMAX="80.2")
subprocess.run(["sh", "em3.sh", "e2b_full", AGG, f"{CAS} {EX}"], cwd=H, env=env, capture_output=True)
s = subprocess.run([PY, "score_all.py", "c7_g21_03", "e2b_full"], cwd=H, env=env, capture_output=True, text=True).stdout
v = subprocess.run([PY, "volt_match.py", "c7_g21_03", "e2b_full"], cwd=H, env=env, capture_output=True, text=True).stdout
log("e2b_full:\n" + s + v)
# 3
LAUNCH = {"G1": 0.003883, "G6B": 0.020288, "KQ2": 0.010048, "KD6": 1.268942, "GRA": 12.92168, "KD1": 0.05}
diff = max(abs(F[k] - LAUNCH[k]) / abs(LAUNCH[k]) for k in LAUNCH)
bl = os.path.join(P, "build_v17.log")
while "launched v17b1" not in open(bl, encoding="utf-8", errors="replace").read(): time.sleep(30)
if diff > 0.01:
    for p in psutil.process_iter(["name", "cmdline", "exe"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
            if (p.info["name"] or "").lower() == "python.exe" and "build_rt.py" in cl and "--name v17" in cl: p.kill(); log(f"stopped v17 build_rt {p.pid}")
        except Exception: pass
    time.sleep(5)
    for p in psutil.process_iter(["exe"]):
        try:
            if (p.info["exe"] or "").lower() == r"c:\pscad_work\v17\v2.gf81_x86\v2.exe": p.kill(); log(f"stopped v17 solver {p.pid}")
        except Exception: pass
    time.sleep(60)
    o = subprocess.run([PY, "twin_to_bvariant.py", "--base", "v17", "--name", "v17e", "--cpu", "0", "--g1", f"{F['G1']:.6f}", "--g6b", f"{F['G6B']:.6f}",
                        "--kq2", f"{F['KQ2']:.6f}", "--kd6", f"{F['KD6']:.3f}", "--kd1", f"{F['KD1']:.3f}", "--gra", f"{F['GRA']:.3f}"], cwd=P, capture_output=True, text=True).stdout
    log(f"v17 B1 replaced (max lever change {diff:.1%}):\n{o}"); tag, work = "v17eb1", r"C:\PSCAD_work\v17e"
    while not os.path.exists(os.path.join(P, "build_v17e.log")) or "launched v17eb1" not in open(os.path.join(P, "build_v17e.log"), encoding="utf-8", errors="replace").read(): time.sleep(20)
else:
    log(f"v17 kept (max lever change {diff:.1%})"); tag, work = "v17b1", r"C:\PSCAD_work\v17"
subprocess.Popen([PY, "event_watch.py", "--work", work, "--tag", tag, "--twin", "e2b_full", "--kill", "--drift", "--vtol", "3", "--ttol", "0.75", "--dt", "300"],
                 cwd=P, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); log(f"drift watcher on {tag}")
# 4
x0 = "20.00,0.1192,3.757,28.00,0.2500,1.292,54.82,0.359,47.914,46.457,3.31,0.0,4.883"
be = f"GRA={F['GRA']:.3f} DES=v6j_x16 G1={F['G1']:.6f} G6B={F['G6B']:.6f} KQ2={F['KQ2']:.6f} USET2=G6_SW_CCGT=Kdrp={F['KD6']:.3f}+G1_Almaraz_II=Kdrp={F['KD1']:.3f}"
subprocess.run([PY, "cma_cascade.py", "--name", "c9", "--workers", "13", "--gens", "20", "--sigma", "0.2", "--krt", "--base-env", be, "--extra", EX, "--x0", x0],
               cwd=H, env=env, stdout=open(os.path.join(H, "sweep", "cma_c9.stdout"), "w"), stderr=subprocess.STDOUT)
t = open(os.path.join(H, "sweep", "cma_c9.log"), encoding="utf-8").read(); d = re.search(r"done: best ([0-9.]+) (c9_g\d+_\d+)", t)
best = d.group(2) if d else None; log(f"c9 done: {d.group(0) if d else 'no result'}")
if best:
    s = subprocess.run([PY, "score_all.py", "c7_g21_03", "e2b_full", best], cwd=H, env=env, capture_output=True, text=True).stdout
    v = subprocess.run([PY, "volt_match.py", "e2b_full", best], cwd=H, env=env, capture_output=True, text=True).stdout
    log(s + v)
# 5
import glob
keep = {"e2b_full", best}; n = 0
for f in glob.glob(os.path.join(H, "sweep", "cal_c9_g*.npz")) + glob.glob(os.path.join(H, "sweep", "cal_e2[ab]_i*.npz")):
    if os.path.basename(f)[4:-4] not in keep: os.remove(f); n += 1
log(f"clean-up: {n} npz deleted; pipeline done")
