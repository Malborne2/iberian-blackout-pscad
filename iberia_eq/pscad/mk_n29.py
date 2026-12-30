"""Paper 2026-12-30: v109 (= v106, G6 / G7 Kiq 0.005), v102kgH and v110 (= v105) with every Kiq above 0 halved. Run once."""
import json, re
def rd(f): return open(f, encoding="utf-8").read()
def wr(f, s): open(f, "w", encoding="utf-8", newline="\n").write(s)
def sub(s, o, n, c=1): assert s.count(o) == c, (o, s.count(o)); return s.replace(o, n)
KIQ = {660: .003887, 1045: .001945, 1692: .001945, 570: .001945, 290: .001945, 320: .014623, 330: .014623, 600: .005, 1520: .005, 760: .005, 1035: .005, 621: .005, 414: .005, 535: .005}
HALF = [(p, f"{v / 2:.7g}") for p, v in KIQ.items()]
p = rd("night_g.py"); wr("night_g.py", sub(p, 'if "q" in sys.argv[4:]:', 'if "h" in sys.argv[4:]:   # paper 2026-12-30: every Kiq above 0 halved (screening)\n    name += "H"; sets += [' +
    ", ".join(f'"SyncUnit|P0={a}.0|Kiq={v}"' for a, v in HALF) + ']\nif "q" in sys.argv[4:]:'))
p = rd("night_common.py"); wr("night_common.py", sub(p, "107, 108}", "107, 108, 109, 110}"))
p = rd("night_c.py"); wr("night_c.py", sub(p, "108: 3430}", "108: 3430, 109: 3730, 110: 3430}"))
L = rd("stagec_v80.txt").rstrip("\n")
def k(src, new, add):
    l = sub(next(x for x in L.split("\n") if x.startswith(src + " |")), src + " |", new + " |")
    return re.sub(r" uset=(\S+)", lambda m: f" uset={m[1]};{add}", l) if " uset=" in l else l + " uset=" + add
new = [k("v106k", "v109k", "P0=320.0:Kiq=0.005;P0=330.0:Kiq=0.005"), k("v105k", "v110k", ";".join(f"P0={a}.0:Kiq={v}" for a, v in HALF))]
wr("stagec_v80.txt", L + "\n" + "\n".join(new) + "\n")
raw = open("best_chain.json", encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in raw else "\n"; lines = raw.split(nl)
for src, v in (("v106", "v109"), ("v105", "v110")):
    l = next(x for x in lines if x.lstrip().startswith(f'"{src}": {{'))
    n = sub(l.rstrip(","), f'"{src}": {{', f'"{v}": {{')
    if '"SyncUnit.Kiq"' not in n: n = sub(n, '"allow": [', '"allow": ["SyncUnit.Kiq", ')
    lines.insert(lines.index(l), n + ",")
x = nl.join(lines); assert {"v109", "v110"} <= set(json.loads(x)["chains"]); open("best_chain.json", "w", encoding="utf-8", newline="").write(x)
J = {l.split()[0]: l for l in rd("queue_jobs_s36n18.txt").split("\n") if " | " in l}
W = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
def chain(v, src):
    out = []
    for key in ("BN", "K", "CK", "G", "C"):
        i, sl, dep, cmd = (x.strip() for x in J[f"{key}{src}"].split("|", 3))
        cmd = cmd.replace(f"v{src}", f"v{v}").replace(f"night_g.py {src}", f"night_g.py {v}").replace(f"night_c.py {src}", f"night_c.py {v}")
        if key == "K": cmd = sub(cmd, f"--base v{v} ", f"--base v{src} "); cmd = sub(cmd, f"--pre-from v{v} ", f"--pre-from v{src} ")
        if key == "CK": cmd = sub(cmd, '--allow "', '--allow "SyncUnit.Kiq,')
        dep = {"BN": "-", "K": f"ok:BN{v}", "CK": f"ok:K{v}", "G": f"ok:CK{v}", "C": f"ok:G{v}"}[key]
        out.append(f"{key}{v} | {sl} | {dep} | {cmd}")
    return out
jobs = chain(109, 106) + [f"GH102 | 1 | - | {W}night_g.py 102 g {{cpu}} h"] + chain(110, 105)
wr("queue_jobs_s36n29.txt", "# paper 2026-12-30: v109, v102kgH, v110 (behind K / G / C of v105-v108: not in PRIORITY.lst)\n" + "\n".join(jobs) + "\n")
p = rd("night_table.py"); wr("night_table.py", sub(p, '"jobs_s36n28"):', '"jobs_s36n28", "jobs_s36n29"):'))
