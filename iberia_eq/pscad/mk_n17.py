"""Queue files n17 (v102r29), n18 (v105 / v106 cold chains), n19 (emergent stage C of v102ge), paper 2026-12-30. Run once."""
import json, re
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
# 1 v102r29: v102kgC with ramp 2,930 and unlate 1.0
base = next(l for l in rd("stagec_night_v102kgC.txt").split("\n") if l.startswith("v102kgC |"))
r29 = sub(sub(sub(base, "v102kgC |", "v102r29 |"), "--mw=3930", "--mw=2930"), "unlate=1.5@80", "unlate=1.0@80")
wr("stagec_night_r29.txt", r29 + "\n")
# 5 v102geC: the same, both named plants on their own relays with the G values (no clock, nothing changed at r 76)
K = dict(x.split("=", 1) for x in r29.split("|", 1)[1].split())
rvt = dict(x.split(":") for x in K["rvt"].split(",")); rtt = dict(x.split(":") for x in K["rtt"].split(",")); tf = dict(x.split(":") for x in K["tforce"].split(","))
rvt.update({"394.44": "1.03420", "646.67": "1.08660"}); rtt.update({"394.44": "0.5", "646.67": "7.5"}); tf.update({"394.44": "1e9", "646.67": "1e9"})
tr = dict(x.split(":") for x in K["trel"].split(",")); tr.update({"394.44": "0.15", "646.67": "0.15"})
for k, d in (("rvt", rvt), ("rtt", rtt), ("tforce", tf), ("trel", tr)): K[k] = ",".join(f"{a}:{b}" for a, b in d.items())
assert K.pop("rforce") == "646.67:76.443"
wr("stagec_night_geC.txt", "v102geC | " + " ".join(f"{a}={b}" for a, b in K.items()) + "\n")
# 3, 4 cold chains v105 (no rooftop PV driver) and v106 (also no net load increase)
s80 = rd("stagec_v80.txt"); k102 = next(l for l in s80.split("\n") if l.startswith("v102k |"))
k102 = re.sub(r" case(base|allow)=\S+", "", k102)
s80 = s80.rstrip("\n") + "\n" + "".join(sub(k102, "v102k |", f"v{v}k |") + "\n" for v in (105, 106)); wr("stagec_v80.txt", s80)
raw = open("best_chain.json", encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"
line = next(l for l in raw.split(nl) if l.lstrip().startswith('"v102": {'))
add = [sub(line.rstrip(","), '"v102": {', f'"v{v}": {{') + "," for v in (105, 106)]
new = raw.replace(line, nl.join(add) + nl + line); assert {"v105", "v106"} <= set(json.loads(new)["chains"])
open("best_chain.json", "w", encoding="utf-8", newline="").write(new)
L = {l.split()[0]: l for l in rd("queue_jobs_s36n1.txt").split("\n") if " | " in l}
out = ["# paper 2026-12-30: v105 = v102 without the 228 MW rooftop PV driver; v106 = v105 without the 317.3 MW net load increase. Cold (ramp blocks are frozen in snapshots)."]
for v in (105, 106):
    for k in ("A", "CA", "B", "S", "K", "CK", "BN", "G", "C"):
        i, sl, dep, cmd = (x.strip() for x in L[f"{k}102"].split("|", 3))
        cmd = cmd.replace("--name v102 ", f"--name v{v} ").replace("--a-from v102 ", f"--a-from v{v} ").replace("--run v102", f"--run v{v}").replace("--case v102", f"--case v{v}")
        cmd = cmd.replace("--k v102kb1", f"--k v{v}kb1").replace("--base v102 ", f"--base v{v} ").replace("--pre-from v102 ", f"--pre-from v{v} ").replace("--only v102k", f"--only v{v}k")
        cmd = cmd.replace("bench_twin.py v102", f"bench_twin.py v{v}").replace("night_g.py 102", f"night_g.py {v}").replace("night_c.py 102", f"night_c.py {v}")
        if k in ("A", "B"):
            cmd = sub(cmd, "--dg 228 ", "--dg 0 ")
            if v == 106: cmd = sub(cmd, "--drv-ramp 521.9 ", "--drv-ramp 204.6 ")
        if k in ("B", "S", "CK"): cmd = sub(cmd, "SyncUnit.PSSK\"", "SyncUnit.PSSK,upramp.Y2\"")
        assert "v102" not in cmd.replace("v102_final.py", ""), cmd
        dep = {"A": "-", "CA": f"ok:A{v}", "B": f"ok:CA{v}", "S": f"ok:B{v}", "K": f"ok:S{v}", "CK": f"ok:K{v}", "BN": "-", "G": f"ok:CK{v},ok:BN{v}", "C": f"ok:G{v}"}[k]
        out.append(f"{k}{v} | {sl} | {dep} | {cmd}")
wr("queue_jobs_s36n18.txt", "\n".join(out) + "\n")
p = rd("night_common.py"); wr("night_common.py", sub(p, "GRA_BLOCK = {101, 102, 103} ", "GRA_BLOCK = {101, 102, 103, 105, 106} "))
p = rd("night_c.py"); p = sub(p, "104: 3930}[ver] + extra", "104: 3930, 105: 3730, 106: 3730}[ver] + extra")
p = sub(p, "if ver in n.GRA_BLOCK", "if ver in n.GRA_BLOCK") if "if ver in n.GRA_BLOCK" in p else p
p = sub(p, 'open(f"stagec_night_{name}.txt"', 'if ver >= 105: K["unlate"] = "1.0@80"   # paper 2026-12-30\nopen(f"stagec_night_{name}.txt"'); wr("night_c.py", p)
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
wr("queue_jobs_s36n17.txt", "# paper 2026-12-30: v102r29 screening stage C (ramp 2,930, unlate 1.0, clocks)\n"
   f"R29 | 1 | - | {W}make_stagec.py --base v102kg --pre-from v49 --cpus {{cpu}} --spec iberia_eq/pscad/stagec_night_r29.txt --only v102r29 --dur-c 100\n")
wr("night_cge.py", '''"""Emergent stage C of v102ge (paper 2026-12-30): starts only while v102r29 has not yet shown its swing (r 81.7); else it holds for confirmation.
usage: python night_cge.py <cpu> [go]"""
import glob, os, subprocess, sys
import night_common as n
t = 0.0
for f in glob.glob(n.W + "/v102r29c/v2.gf81_x86/v2_01.out") + glob.glob(n.W + "/v102r29/v2.gf81_x86/v2_01.out"):
    last = open(f).read().split("\\n")[-3:]; t = max([t] + [float(x.split()[0]) for x in last if x.split()])
if t - 12 >= 81.7 and "go" not in sys.argv: sys.exit(f"HELD: v102r29 is at r {t - 12:.2f}; waiting for the paper session's confirmation")
print(f"v102r29 at r {t - 12:.2f}: start", flush=True); os.chdir(n.W + "/w36")
raise SystemExit(subprocess.run([sys.executable, n.HERE + "/make_stagec.py", "--base", "v102ge", "--pre-from", "v49", "--cpus", sys.argv[1], "--spec", n.HERE + "/stagec_night_geC.txt", "--only", "v102geC", "--dur-c", "100"]).returncode)
''')
wr("queue_jobs_s36n19.txt", f"# paper 2026-12-30: emergent stage C of v102ge\nCGE102 | 1 | ok:jobs_s36n16:GE102c | {W}night_cge.py {{cpu}}\n")
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n16"):', '"jobs_s36n16", "jobs_s36n17", "jobs_s36n18", "jobs_s36n19"):'))
s = open("run_dashboard.py", encoding="utf-8", newline="").read(); m = '    (r"v97kgY6"'; e = "\r\n" if "\r\n" in s else "\n"
rows = [("v102r29", "FR", "v102: ramp 2,930, clocks"), ("v102ge", "FR", "v102: emergent relays"), ("v101ge", "FR", "v101: emergent relays"), ("v105", "FR", "v105: no rooftop PV driver"), ("v106", "FR", "v106: no PV or load driver")]
s = sub(s, m, "".join(f'    (r"{a}", "{b}", "{c}"),{e}' for a, b, c in rows) + m); open("run_dashboard.py", "w", encoding="utf-8", newline="").write(s)
