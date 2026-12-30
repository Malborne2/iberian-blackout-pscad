"""Paper 2026-12-30 (third order): v102ge2 / v101ge2 (only Badajoz changed), their gated stage C, queue file n26. Run once."""
import re
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
p = rd("night_ge.py")
p = sub(p, "ver, cpu = sys.argv[1], sys.argv[2]\n", 'ge2 = "ge2" in sys.argv   # paper 2026-12-30: only Badajoz differs\nif ge2: sys.argv.remove("ge2")\nver, cpu = sys.argv[1], sys.argv[2]\n')
p = sub(p, '(0.50, 1.0866, 7.5)}[ver]\n', '(0.50, 1.0866, 7.5)}[ver]\nif ge2: bad, btt = {"101": 1.0748, "102": 1.0772}[ver], 11.0\n')
p = sub(p, 'name = f"v{ver}ge"\n', 'name = f"v{ver}ge" + ("2" if ge2 else "")\n'); wr("night_ge.py", p)
for f, ver, vt in (("stagec_night_geC.txt", "102", "1.07720"), ("stagec_night_geC101.txt", "101", "1.07480")):
    l = sub(rd(f), f"v{ver}geC |", f"v{ver}ge2C |")
    for key, val in (("rvt", vt), ("rtt", "11.0")):
        m = re.search(rf" {key}=(\S+)", l); d = dict(x.split(":") for x in m[1].split(",")); assert "646.67" in d; d["646.67"] = val
        l = l[:m.start(1)] + ",".join(f"{a}:{b}" for a, b in d.items()) + l[m.end(1):]
    wr(f.replace("geC", "ge2C"), l)
p = rd("night_cge.py")
p = sub(p, 'base = f"v{ver}ge"\n', 'base = f"v{ver}ge2"\n')
p = sub(p, '"stagec_night_geC.txt" if ver == "102" else "stagec_night_geC101.txt"', '"stagec_night_ge2C.txt" if ver == "102" else "stagec_night_ge2C101.txt"'); wr("night_cge.py", p)
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
wr("queue_jobs_s36n26.txt", "# paper 2026-12-30: v102ge2 / v101ge2 before all other waiting jobs, then their stage C behind the gate\n"
   f"GE102d | 1 | - | {W}night_ge.py 102 {{cpu}} ge2\nGE101d | 1 | - | {W}night_ge.py 101 {{cpu}} ge2\n"
   f"CGE102d | 1 | ok:GE102d | {W}night_cge.py {{cpu}} 102\nCGE101d | 1 | ok:GE101d | {W}night_cge.py {{cpu}} 101\n")
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n25"):', '"jobs_s36n25", "jobs_s36n26"):'))
