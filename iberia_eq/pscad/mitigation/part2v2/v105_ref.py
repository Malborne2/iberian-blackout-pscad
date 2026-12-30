r"""v105p2REF: the Part II reference on base v105 (stage C from the v105geb snapshot at r 76), paper 2026-12-30.
C line = the chain's v<ver>kgC line (night_c.py, dry) with the emergent-relay settings of its G stage (night_ge.py), then p2_spec.py
(no ramp, no timed loss, Kiq 0 on G1-G7).  usage: python mitigation/part2v2/v105_ref.py <cpu> [--dry]   |   --test (same edit on v102)"""
import os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, H); import p2_spec
W = os.environ.get("PSCAD_RUNROOT", "C:/PSCAD_work/claude-main")
EMG = {105: ("1.06800", "11.0", "1.02540", "0.5"), 102: ("1.07720", "11.0", "1.03420", "0.5")}    # night_ge.py: 4a Vt1, Tt1, Granada Vt1, Tt1
def rd(f): l = next(l for l in open(f, encoding="utf-8") if "|" in l and not l.startswith("#")); return dict(x.split("=", 1) for x in l.split("|", 1)[1].split())
def emergent(kv, ver):
    bv, bt, gv, gt = EMG[ver]; kv = dict(kv); kv.pop("rforce", None)
    for key, new in (("tforce", {"394.44": "1e9"}), ("rtt", {"646.67": bt, "394.44": gt}), ("rvt", {"646.67": bv, "394.44": gv}), ("trel", {"394.44": "0.15", "646.67": "0.15"})):
        d = dict(x.split(":", 1) for x in kv.get(key, "").split(",") if x); d.update(new); kv[key] = ",".join(f"{a}:{b}" for a, b in d.items())
    return kv
if "--test" in sys.argv:
    a, b = emergent(rd(os.path.join(T, "stagec_night_v102kgC.txt")), 102), rd(os.path.join(T, "stagec_night_ge2C.txt"))
    norm = lambda k, v: sorted(v.split(";" if k == "pat" else ","))
    print("keys differing from stagec_night_ge2C (ramp MW is removed later):", [k for k in set(a) | set(b) if norm(k, a.get(k, "")) != norm(k, b.get(k, ""))]); sys.exit()
cpu = sys.argv[1]; need = [f"{W}/v105ge/v105geb.snp", f"{W}/v2_runs/v105kgb/v2.infx"]
miss = [p for p in need if not os.path.exists(p)]
if miss: sys.exit(f"missing: {miss}")
os.chdir(T)
if subprocess.run([sys.executable, "night_c.py", "105", "0", cpu, "dry"], capture_output=True, text=True).stdout.find("published settings unchanged") < 0: sys.exit("night_c.py 105 dry failed")
ge = os.path.join(T, "stagec_night_v105geC.txt"); kv = emergent(rd(os.path.join(T, "stagec_night_v105kgC.txt")), 105)
open(ge, "w", encoding="utf-8", newline="\n").write("v105geC | " + " ".join(f"{a}={b}" for a, b in kv.items()) + "\n")
spec = p2_spec.build("v105ge", ge, "v105p2REF", {}); print(spec, flush=True)
os.chdir(W + "/w36")
raise SystemExit(subprocess.run([sys.executable, os.path.join(T, "make_stagec.py"), "--base", "v105ge", "--pre-from", "v49", "--cpus", cpu, "--spec", spec, "--only", "v105p2REF", "--dur-c", "112"] + (["--dry"] if "--dry" in sys.argv else [])).returncode)
