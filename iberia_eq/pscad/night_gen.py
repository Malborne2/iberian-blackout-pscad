"""Writes the overnight queue files, specs and chain entries (run once)."""
import json, re
W = "C:/PSCAD_work/claude-main"; P = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
J = {}
for f in ("queue_jobs_s36v100.txt", "queue_jobs_s36v100b.txt", "queue_jobs_s36v100c.txt", "queue_jobs_s36v100d.txt"):
    for l in open(f, encoding="utf-8"):
        if l.startswith(("A100 ", "B100 ")): J[l.split()[0]] = l.rstrip("\n")
spec80 = next(l for l in open("stagec_v80.txt", encoding="utf-8") if l.startswith("v100k |")).rstrip("\n")
allowx = "SyncUnit.H,SyncUnit.XCc,SyncUnit.PSSK"
A = ["# paper 2026-12-29 overnight: cold chains v101-v104"]; kspec = []
prev = None
for v in (101, 102, 103, 104):
    n = str(v)
    a = J["A100"].split("|", 3)[3].strip().replace("--name v100 ", f"--name v{n} ").replace("v100_final.py", f"v{n}_final.py")
    b = J["B100"].split("|", 3)[3].strip().replace("--name v100 ", f"--name v{n} ").replace("--a-from v100 ", f"--a-from v{n} ")
    assert b.count("RES_Plant.Vt3\"") == 1; b = b.replace('RES_Plant.Vt3"', f'RES_Plant.Vt3,{allowx}"')
    allow = re.search(r'--verify-allow "([^"]*)"', b)[1]
    kspec.append(spec80.replace("v100k |", f"v{n}k |"))
    A += [f"A{n} | 1 | - | {a}",
          f"CA{n} | 0 | ok:A{n} | {P}night_check.py -- --run v{n}a --ref v97a --case v{n} --ref-case v97",
          f"B{n} | 1 | ok:CA{n} | {b}",
          f"S{n} | 0 | ok:B{n} | {P}night_check.py -- --run v{n}b1 --ref v97b1 --case v{n} --ref-case v97 --diff-ref v97 --allow \"{allow}\"",
          f"K{n} | 1 | ok:S{n} | {P}make_stagec.py --base v{n} --from b1 --pre-from v{n} --cpus {{cpu}} --spec iberia_eq/pscad/stagec_v80.txt --only v{n}k",
          f"CK{n} | 0 | ok:K{n} | {P}night_check.py --k v{n}kb1 -- --run v{n}kb1 --ref v97kb1 --case v{n}k --ref-case v97k --diff-ref v97k --allow \"{allow}\"",
          f"BN{n} | 0 | {'job:BN' + str(v - 1) if v > 101 else '-'} | cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/bench_twin.py v{n}",
          f"G{n} | 1 | ok:CK{n},ok:BN{n} | {P}night_g.py {n} g {{cpu}}",
          f"GP{n} | 1 | ok:CK{n},ok:BN{n} | {P}night_g.py {n} gp {{cpu}}",
          f"C{n} | 1 | ok:G{n},job:GP{n} | {P}night_c.py {n} 0 {{cpu}}",
          f"D{n} | 1 | ok:G{n},job:GP{n} | {P}night_c.py {n} 200 {{cpu}}"]
open("stagec_v80.txt", "a", encoding="utf-8", newline="\n").write("\n" + "\n".join(kspec) + "\n")
open("queue_jobs_s36n1.txt", "w", encoding="utf-8", newline="\n").write("\n".join(A) + "\n")

# ---- fillers
t = open("stagec_w.txt", encoding="utf-8").read(); g = {x.split("|")[0].strip(): dict(k.split("=", 1) for k in x.split("|", 1)[1].split()) for x in t.split("\n") if "|" in x and not x.startswith("#")}
def spec(name, src="v97kgY1", mw=None, alpha=None, run=None, unlate=None, unscale=None, relay=False, casebase=None, allow=r"^master:(gain|compare|const|x_power_y)\s"):
    K = dict(g[src]); K.pop("casebase", None); K.pop("caseallow", None); pat = K["pat"].split(";")
    if mw: pat = [re.sub(r"--mw=\d+", f"--mw={mw}", x) for x in pat]
    if alpha: pat = [x.replace("--alpha=1.5,", f"--alpha={alpha},") for x in pat]
    if run: pat = [re.sub(r"--run=.*$", f"--run={W}/v2_runs/{run}", x) for x in pat]
    if unscale is not None: pat = [re.sub(r"--uscale,[\d.]+", f"--uscale,{unscale}", x) for x in pat]
    K["pat"] = ";".join(pat)
    if unlate: K["unlate"] = unlate
    if relay:
        K["tforce"] = ",".join(x for x in K["tforce"].split(",") if not x.startswith("646.67:")); K.pop("rforce"); K["drop"] = ",".join(filter(None, [K.get("drop"), "rforce"]))
        K["rvt"] = ",".join("646.67:1.07425" if x.startswith("646.67:") else x for x in K["rvt"].split(","))
    K["screen"] = f"filler-{name[5:]}"
    if casebase: K["casebase"] = casebase; K["caseallow"] = allow
    return name + " | " + " ".join(f"{a}={b}" for a, b in K.items())
S = [spec("v97kgE1c", run="v97kgE1bb", relay=True),
     spec("v97kgV1rc", run="v97kgV1rb", mw=3930), spec("v97kgV2rc", run="v97kgV2rb", mw=3930),
     spec("v97kgY3", mw=3830, unlate="1.25@80", casebase="v97kgY1"), spec("v97kgY5", src="v97kgY2", mw=4000, casebase="v97kgY1"),
     spec("v97kgY4", mw=3680, alpha="1.7", casebase="v97kgY1"), spec("v97kgY0", unlate="0@76", unscale="0.0", casebase="v97kgY1")]
open("stagec_night_fill.txt", "w", encoding="utf-8", newline="\n").write("\n".join(S) + "\n")
def lines(f): return {l.split()[0]: l.rstrip("\n").split("|", 3)[3].strip() for l in open(f, encoding="utf-8") if re.match(r"\w+ \|", l)}
e1b = lines("queue_jobs_s36v100c.txt") if False else None
g97 = next(l for f in __import__("glob").glob("queue_jobs_*.txt") for l in open(f, encoding="utf-8") if l.startswith("G97 ")).split("|", 3)[3].strip()
assert g97.count('--set "RES_Plant|Sbase=646.67|Vt1=1.2000"') == 1
e1b = g97.replace('--set "RES_Plant|Sbase=646.67|Vt1=1.2000"', '--set "RES_Plant|Sbase=646.67|Vt1=1.07425,Tt1=6.77"').replace("--name v97kg ", "--name v97kgE1b ")
v1 = lines("queue_jobs_s36tq.txt")["V1r"]
mk = lambda name, only, extra="": f"{P}make_stagec.py --base {only} --pre-from v49 --cpus {{cpu}} --spec iberia_eq/pscad/stagec_night_fill.txt --only {name} --dur-c 100{extra}"
B = ["# paper 2026-12-29 overnight: filler screening runs",
     f"BNE | 0 | - | cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/bench_twin.py v97kgE1b",
     f"E1b | 1 | ok:BNE | {e1b}", f"E1c | 1 | ok:E1b | {mk('v97kgE1c', 'v97kgE1b')}",
     f"V1rc | 1 | ok:jobs_s36tq:V1r | {mk('v97kgV1rc', 'v97kgV1r')}", f"V2rc | 1 | ok:jobs_s36tq:V2r | {mk('v97kgV2rc', 'v97kgV2r')}"]
B += [f"{x} | 1 | - | {mk('v97kg' + x, 'v97kg')}" for x in ("Y3", "Y5", "Y4")]
prev = None
for v in (3, 4, 5):
    j = v1.replace("snap_t/V1r/V1r.", f"snap_t/V{v}/V{v}.").replace("XCc-screen-V1r", f"XCc-screen-V{v}").replace("--name v97kgV1r ", f"--name v97kgV{v} ")
    assert f"V{v}/V{v}.snp" in j and f"v97kgV{v} " in j
    B += [f"DC{v} | 0 | - | {P}night_patch.py donor {v}",
          f"DT{v}a | 1 | ok:DC{v} | {P}run_v2.py don_v{v}t1 --work {W}/don_v{v} --dur 0.002 --snap 0.001 --no-health --screening donor-snapshot",
          f"DT{v}b | 1 | ok:DT{v}a | {P}run_v2.py don_v{v}t2 --work {W}/don_v{v} --dur 0.003 --snap 0.002 --no-health --screening donor-snapshot",
          f"SN{v} | 0 | ok:DT{v}b | {P}night_patch.py snap {v}",
          f"BV{v} | 0 | {'job:BV' + str(v - 1) if v > 3 else 'job:BNE'} | cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/bench_twin.py v97kgV{v}",
          f"V{v} | 1 | ok:SN{v},ok:BV{v} | {j}"]
B += [f"Y0 | 1 | job:V5 | {mk('v97kgY0', 'v97kg')}"]
open("queue_jobs_s36n2.txt", "w", encoding="utf-8", newline="\n").write("\n".join(B) + "\n")

# ---- chain entries
j = open("best_chain.json", encoding="utf-8", newline="").read(); C = json.loads(j)["chains"]; i = j.index("{", j.index('"chains"')) + 1
def entry(base, extra=()):
    e = json.loads(json.dumps(C[base])); e["allow"] = sorted(set(e["allow"]) | set(extra)); return e
new = {}
for v in (101, 102, 103, 104):
    x = allowx.split(",") + ["x_power_y.y", "gain.G"]
    new[f"v{v}"] = entry("v100", x)
    for s in ("kgC", "kgC2", "kgpC", "kgpC2"): new[f"v{v}{s}"] = entry("v97kgY1", x)
for s in ("E1b",): new["v97kg" + s] = entry("v97kgE1" if "v97kgE1" in C else "v97")
for s in ("E1c", "V1rc", "V2rc", "Y0", "Y3", "Y4", "Y5"): new["v97kg" + s] = entry("v97kgY1", ["SyncUnit.XCc"])
for s in (3, 4, 5): new[f"v97kgV{s}"] = entry("v97kgV1")
for k, e in new.items():
    if k not in C: j = j[:i] + f'\n    "{k}": {json.dumps(e)},' + j[i:]
json.loads(j); open("best_chain.json", "w", encoding="utf-8", newline="").write(j)

d = open("run_dashboard.py", encoding="utf-8", newline="").read(); k = d.index('    (r"v80kgW5"')
T = [(r"v101kg", "FR", "v101: exponent 1.5/2.0 from r 0"), (r"v102kg", "FR", "v102: v101 + H 16, XCc 0.10"), (r"v103kg", "FR", "v103: v102 + PSS"), (r"v104kg", "FR", "v104: v97 + H 16, XCc 0.10"),
     (r"v10[1-4]", "TOOL", "Cold chain, settle stages"), (r"don_v[345]", "TOOL", "Donor snapshot"), (r"v97kgE1[bc]", "FR", "v97: Badajoz 4a on its relay"),
     (r"v97kgV[12]rc", "FR", "v97: dip change + France swing"), (r"v97kgY3", "FR", "v97: Y1, early losses x1.25"), (r"v97kgY4", "FR", "v97: Y1, exponent 1.7"), (r"v97kgY5", "FR", "v97: Y2, ramp 4,000"), (r"v97kgY0", "TOOL", "v97: Y1 without forced losses"),
     (r"v97kgV3", "DIP", "v97: V1r with XCc 0.06"), (r"v97kgV4", "DIP", "v97: V1r with XCc 0.15"), (r"v97kgV5", "DIP", "v97: V1r with H 8 s")]
d = d[:k] + "".join(f'    (r"{a}", "{b}", "{c}"),\n' for a, b, c in T) + d[k:]; open("run_dashboard.py", "w", encoding="utf-8", newline="").write(d)
print(len(A) - 1, "chain jobs,", len(B) - 1, "filler jobs,", len(new), "chain entries")
