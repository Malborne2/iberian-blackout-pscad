"""Paper 2026-12-30 (second order): new geC values, cold chain v107 (load exponent 1.2 / 1.6 in the R areas), screening a-f. Run once."""
import json, os, re
Q = "C:/PSCAD_work/claude-main/repo/iberia_eq/pscad"
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
def line(f, name): return next(l for l in rd(f).split("\n") if l.startswith(name + " |"))
def edit(l, name, mw, un, shift=False):
    l = name + " |" + l.split("|", 1)[1]
    l, n = re.subn(r"--mw=\d+", f"--mw={mw}", l); assert n == 1
    l, n = re.subn(r"unlate=[\d.]+@80", f"unlate={un}@80", l); assert n == 1
    if shift: l = sub(l, "--r1=77.94,--r2=79.44", "--r1=78.24,--r2=79.74")
    return l
assert not re.search(r" (start) +CGE10", rd(Q + "/jobs_s36n22.log")), "a geC run has already started"
for f, name, mw in (("stagec_night_geC.txt", "v102geC", 3130), ("stagec_night_geC101.txt", "v101geC", 2930)): wr(f, edit(line(f, name), name, mw, "1.5") + "\n")
r = line("stagec_night_r29.txt", "v102r29"); k = line("stagec_night_v101kgC.txt", "v101kgC")
S = [("R31L", "r31L", edit(r, "v102r31L", 3130, "1.5"), "v102"), ("S33L", "s33L", edit(r, "v102s33L", 3330, "1.5", True), "v102"),
     ("R29L1", "101r29L", edit(k, "v101r29L", 2930, "1.5"), "v101"), ("R31X", "r31X", edit(r, "v102r31X", 3130, "2.0"), "v102"),
     ("S31X", "s31X", edit(r, "v102s31X", 3130, "2.0", True), "v102"), ("S31L1", "101s31L", edit(k, "v101s31L", 3130, "1.5", True), "v101")]
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"; J = []
for i, tag, l, v in S:
    wr(f"stagec_night_{tag}.txt", l + "\n")
    J.append(f"{i} | 1 | - | {W}make_stagec.py --base {v}kg --pre-from v49 --cpus {{cpu}} --spec iberia_eq/pscad/stagec_night_{tag}.txt --only {l.split()[0]} --dur-c 100")
wr("queue_jobs_s36n25.txt", "# paper 2026-12-30: screening a-f, in that order\n" + "\n".join(J) + "\n")
# v107 = v105 with the other load exponents (night_common.final)
p = rd("night_common.py"); p = sub(p, "105, 106}", "105, 106, 107}")
p = sub(p, "    if ver in (101, 102, 103):\n        if \"on 16 loads\" not in tool(\"patch_alpha76.py\", \"--pscx\", pscx, \"--alpha\", \"1.5\", \"--old\", \"0.8\", \"--zone\", ZONES,",
    "    al, zn = (\"1.2\", ZONES.replace(\":2.0\", \":1.6\")) if ver == 107 else (\"1.5\", ZONES)   # v107: paper 2026-12-30\n    if ver in (101, 102, 103, 107):\n        if \"on 16 loads\" not in tool(\"patch_alpha76.py\", \"--pscx\", pscx, \"--alpha\", al, \"--old\", \"0.8\", \"--zone\", zn,")
wr("night_common.py", p)
wr("v107_final.py", rd("v102_final.py").replace("n.final(102,", "n.final(107,")); assert "n.final(107," in rd("v107_final.py")
p = rd("night_c.py"); wr("night_c.py", sub(p, "106: 3730}", "106: 3730, 107: 3730}"))
s = rd("stagec_v80.txt").rstrip("\n"); wr("stagec_v80.txt", s + "\n" + sub(line("stagec_v80.txt", "v105k"), "v105k |", "v107k |") + "\n")
raw = open("best_chain.json", encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"
l5 = next(l for l in raw.split(nl) if l.lstrip().startswith('"v105": {'))
new = raw.replace(l5, sub(l5.rstrip(","), '"v105": {', '"v107": {') + "," + nl + l5); assert "v107" in json.loads(new)["chains"]
open("best_chain.json", "w", encoding="utf-8", newline="").write(new)
out = ["# paper 2026-12-30: v107 = v105 with load exponent 1.2 on all loads, 1.6 in the R areas, from r 0 (cold)"]
for l in rd("queue_jobs_s36n18.txt").split("\n"):
    if re.match(r"\w+105 \|", l):
        x = l.replace("105", "107").replace("v102_final.py", "v107_final.py"); out.append(x)
assert len(out) == 10 and "v107_final.py" in out[1]
wr("queue_jobs_s36n24.txt", "\n".join(out) + "\n")
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n23"):', '"jobs_s36n23", "jobs_s36n24", "jobs_s36n25"):'))
