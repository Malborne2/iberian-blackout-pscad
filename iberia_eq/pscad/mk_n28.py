"""Paper 2026-12-30: v102kgQ (G stage) and chain v108 = v105 with Kiq 0.005 on G6 (844.4 MVA, P0 320) and G7 (911.1 MVA, P0 330) from the start of K. Run once."""
import json, re
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
p = rd("night_g.py")
p = sub(p, 'name = f"v{ver}kg" + ("p" if kind == "gp" else "")\n', '''name = f"v{ver}kg" + ("p" if kind == "gp" else "")
if "q" in sys.argv[4:]:   # paper 2026-12-30: slower reactive control on G6 and G7 (screening)
    name += "Q"; sets += ["SyncUnit|P0=320.0|Kiq=0.005", "SyncUnit|P0=330.0|Kiq=0.005"]
''')
p = p if "107, 108}" in p else p; wr("night_g.py", p)
p = rd("night_common.py"); wr("night_common.py", sub(p, "106, 107}", "106, 107, 108}"))
p = rd("night_c.py"); wr("night_c.py", sub(p, "107: 3630}", "107: 3630, 108: 3430}"))
# v108k = v105k + the two Kiq values
L = rd("stagec_v80.txt").rstrip("\n"); l = next(x for x in L.split("\n") if x.startswith("v105k |")); l = sub(l, "v105k |", "v108k |")
add = "P0=320.0:Kiq=0.005;P0=330.0:Kiq=0.005"
l = re.sub(r" uset=(\S+)", lambda m: f" uset={m[1]};{add}", l) if " uset=" in l else l + " uset=" + add
wr("stagec_v80.txt", L + "\n" + l + "\n")
# chains: SyncUnit.Kiq allowed in v102 (v102kgQ) and v108
raw = open("best_chain.json", encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"; lines = raw.split(nl)
i = next(k for k, x in enumerate(lines) if x.lstrip().startswith('"v102": {')); lines[i] = sub(lines[i], '"allow": [', '"allow": ["SyncUnit.Kiq", ')
l5 = next(x for x in lines if x.lstrip().startswith('"v105": {'))
l8 = sub(sub(l5.rstrip(","), '"v105": {', '"v108": {'), '"allow": [', '"allow": ["SyncUnit.Kiq", ') + ","
lines.insert(lines.index(l5), l8); new = nl.join(lines); assert "v108" in json.loads(new)["chains"]
open("best_chain.json", "w", encoding="utf-8", newline="").write(new)
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
J = [f"GQ102 | 1 | - | {W}night_g.py 102 g {{cpu}} q"]
src = {l.split()[0]: l for l in rd("queue_jobs_s36n18.txt").split("\n") if " | " in l}
k = src["K105"].split("|", 3)[3].strip().replace("--base v105 ", "--base v105 ").replace("--only v105k", "--only v108k")
assert "--only v108k" in k and "--from b1" in k
J.append(f"K108 | 1 | - | {k}")
for key in ("CK", "BN", "G", "C"):
    i, sl, dep, cmd = (x.strip() for x in src[f"{key}105"].split("|", 3))
    cmd = cmd.replace("v105", "v108").replace("night_g.py 105", "night_g.py 108").replace("night_c.py 105", "night_c.py 108")
    assert "105" not in cmd.replace("v2_105", ""), cmd
    dep = {"CK": "ok:K108", "BN": "-", "G": "ok:CK108,ok:BN108", "C": "ok:G108"}[key]
    J.append(f"{key}108 | {sl} | {dep} | {cmd}")
wr("queue_jobs_s36n28.txt", "# paper 2026-12-30: v102kgQ, then chain v108 (K from v105b1.snp)\n" + "\n".join(J) + "\n")
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n27"):', '"jobs_s36n27", "jobs_s36n28"):'))
