"""Paper 2026-12-30: v101geC spec, v102r31 / v102r29L screening specs, queue files n22 (emergent C) and n23 (screening). Run once."""
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
def parse(l): return dict(x.split("=", 1) for x in l.split("|", 1)[1].split())
base = next(l for l in rd("stagec_night_v101kgC.txt").split("\n") if l.startswith("v101kgC |"))
K = parse(base)
rvt = dict(x.split(":") for x in K["rvt"].split(",")); rtt = dict(x.split(":") for x in K["rtt"].split(",")); tf = dict(x.split(":") for x in K["tforce"].split(",")); tr = dict(x.split(":") for x in K["trel"].split(","))
rvt.update({"394.44": "1.03480", "646.67": "1.08260"}); rtt.update({"394.44": "0.1", "646.67": "5.0"}); tf.update({"394.44": "1e9", "646.67": "1e9"}); tr.update({"394.44": "0.15", "646.67": "0.15"})
for k, d in (("rvt", rvt), ("rtt", rtt), ("tforce", tf), ("trel", tr)): K[k] = ",".join(f"{a}:{b}" for a, b in d.items())
assert K.pop("rforce") == "646.67:76.443"
K["unlate"] = "1.0@80"; K["pat"] = sub(K["pat"], "--mw=3730", "--mw=2730")
wr("stagec_night_geC101.txt", "v101geC | " + " ".join(f"{a}={b}" for a, b in K.items()) + "\n")
r29 = rd("stagec_night_r29.txt").strip()
wr("stagec_night_r31.txt", sub(sub(r29, "v102r29 |", "v102r31 |"), "--mw=2930", "--mw=3130") + "\n")
wr("stagec_night_r29L.txt", sub(sub(r29, "v102r29 |", "v102r29L |"), "unlate=1.0@80", "unlate=1.5@80") + "\n")
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
wr("queue_jobs_s36n22.txt", "# paper 2026-12-30: emergent stage C of v102ge and v101ge, gate on the G-stage trips\n"
   f"CGE102c | 1 | ok:jobs_s36n15:GE102b | {W}night_cge.py {{cpu}} 102\nCGE101 | 1 | ok:jobs_s36n15:GE101b | {W}night_cge.py {{cpu}} 101\n")
wr("queue_jobs_s36n23.txt", "# paper 2026-12-30: screening stage C from v102kgb, one change each against v102r29\n" + "".join(
   f"{i} | 1 | - | {W}make_stagec.py --base v102kg --pre-from v49 --cpus {{cpu}} --spec iberia_eq/pscad/stagec_night_{s}.txt --only v102{s} --dur-c 100\n" for i, s in (("R31", "r31"), ("R29L", "r29L"))))
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n21"):', '"jobs_s36n21", "jobs_s36n22", "jobs_s36n23"):'))
