r"""Part II on base v105ge2, stage C from the v105ge2b snapshot at r 76 (paper 2026-12-30): p2_spec.py on the best run's own stage C line
(no ramp, no timed loss, Kiq 0 from r 76) plus one measure.  usage: python v105_run.py <REF|P6a|P6b|P5c|C1|C2> <cpu> [--dry]"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "mitigation", "part2v2"))
import night_common as n
import p2_spec
BASE, SRC = "v105ge2", os.path.join(HERE, "stagec_night_v105ge2C.txt")
code, cpu = sys.argv[1], sys.argv[2]; name = "v105p2" + code
K = dict(x.split("=", 1) for x in next(l for l in open(SRC, encoding="utf-8") if "|" in l and not l.startswith("#")).split("|", 1)[1].split())
ramp0 = ";".join(p2_spec.re.sub(r"--mw=\d+", "--mw=0", x) for x in K["pat"].split(";") if not x.startswith("patch_unscale.py"))
pat = {"P6a": "patch_hvdc_q.py:--mvar=1200,--pre=v105ge2b", "P6b": "patch_hvdc_p.py:--mw=1000", "C1": "patch_no_shed.py:--on=1", "C2": "patch_perfect_shed.py:--on=1"}
extra = {} if code == "REF" else dict(tmin="5") if code == "P5c" else dict(pat=ramp0 + ";" + pat[code])
spec = p2_spec.build(BASE, SRC, name, extra)
a = [sys.executable, os.path.join(HERE, "make_stagec.py"), "--base", BASE, "--pre-from", "v49", "--cpus", cpu, "--spec", spec, "--only", name, "--dur-c", "112" if code == "REF" else "142"]
print(name, "from", BASE, spec, flush=True)
if "--dry" in sys.argv: a.append("--dry")
os.environ["PSCAD_COLLAPSE_STOP"] = "1"               # stop 5 s after the collapse
os.chdir(n.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
