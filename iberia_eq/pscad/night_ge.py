"""G stage with both named relays emergent, no reserve clock (paper 2026-12-30), from the K snapshot. All else as v<ver>kg.
usage: python night_ge.py <101|102> <cpu> [Granada Vt1]"""
import os, re, subprocess, sys
import night_common as n
ge2 = "ge2" in sys.argv   # paper 2026-12-30: only Badajoz differs
if ge2: sys.argv.remove("ge2")
ver, cpu = sys.argv[1], sys.argv[2]
gra = float(sys.argv[3]) if len(sys.argv) > 3 else {"101": 1.0348, "102": 1.0342, "105": 1.0254}[ver]
tt, bad, btt = {"101": (0.10, 1.0826, 5.0), "102": (0.50, 1.0866, 7.5), "105": (0.50, 1.0680, 11.0)}[ver]
if ge2: bad, btt = {"101": 1.0748, "102": 1.0772, "105": 1.0660}[ver], 11.0
line = next(l for f in sorted(os.listdir(n.HERE)) if re.match(r"queue_jobs_s36v100.*\.txt$", f) for l in open(f"{n.HERE}/{f}", encoding="utf-8") if l.startswith("G100 "))
sets = re.findall(r'--set "([^"]*)"', line)
new = {"394.44": f"Vt1={gra:.4f},Tt1={tt},Trel=0.15,Tforce=1e9", "646.67": f"Vt1={bad},Tt1={btt},Trel=0.15,Tforce=1e9"}
for sb, v in new.items():
    assert sum(s.startswith(f"RES_Plant|Sbase={sb}|") for s in sets) == 1
    sets = [f"RES_Plant|Sbase={sb}|{v}" if s.startswith(f"RES_Plant|Sbase={sb}|") else s for s in sets]
assert not any("P0=1045|" in x and "Wuf" in x for x in sets)
sets.append("SyncUnit|P0=1045|Wuf=299.080")   # paper 2026-12-30: as in stage C, from the start of G (nothing changes at r 76)
name = f"v{ver}ge" + ("2" if ge2 else "")
a = [sys.executable, n.HERE + "/stage_variant.py", "--base", f"v{ver}k", "--from", "b2", "--name", name, "--cpu", cpu]
for s in sets: a += ["--set", s]
print(name, new, flush=True); os.chdir(n.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
