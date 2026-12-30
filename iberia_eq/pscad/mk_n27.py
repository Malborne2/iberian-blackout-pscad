"""Paper 2026-12-30 (fourth order): v101geC ramp 3,230; screening r32L / r33L / r34L instead of s31X / s31L; v105-v107 stage C ramp 3,130, unlate 1.5. Run once."""
import re
Q = "C:/PSCAD_work/claude-main/repo/iberia_eq/pscad"
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
assert not re.search(r" start +CGE101d\b", rd(Q + "/jobs_s36n26.log")), "one of them has started"
def edit(f, src, name, mw):
    l = next(l for l in rd(f).split("\n") if l.startswith(src + " |")); l = name + " |" + l.split("|", 1)[1]
    l, n = re.subn(r"--mw=\d+", f"--mw={mw}", l); assert n == 1
    l, n = re.subn(r"unlate=[\d.]+@80", "unlate=1.5@80", l); assert n == 1
    return l + "\n"
f = "stagec_night_ge2C101.txt"; wr(f, edit(f, "v101ge2C", "v101ge2C", 3230))
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"; J = []
for i, tag, name, src, mw, base in (("R32L1", "101r32L", "v101r32L", "v101kgC", 3230, "v101kg"), ("R33L", "r33L", "v102r33L", "v102r29", 3330, "v102kg"), ("R34L1", "101r34L", "v101r34L", "v101kgC", 3430, "v101kg")):
    sf = "stagec_night_r29.txt" if src == "v102r29" else "stagec_night_v101kgC.txt"
    wr(f"stagec_night_{tag}.txt", edit(sf, src, name, mw))
    J.append(f"{i} | 1 | - | {W}make_stagec.py --base {base} --pre-from v49 --cpus {{cpu}} --spec iberia_eq/pscad/stagec_night_{tag}.txt --only {name} --dur-c 100")
wr("queue_jobs_s36n27.txt", "# paper 2026-12-30: screening, in this order\n" + "\n".join(J) + "\n")
# s31X / s31L had started before the order arrived: left running
p = rd("night_c.py"); p = sub(p, "105: 3730, 106: 3730, 107: 3730}", "105: 3130, 106: 3130, 107: 3130}"); wr("night_c.py", sub(p, 'K["unlate"] = "1.0@80"', 'K["unlate"] = "1.5@80"'))
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n26"):', '"jobs_s36n26", "jobs_s36n27"):'))
