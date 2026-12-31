"""Stage G (r 55-76) from v112kb1 with the v112ge2Cw settings in from r 55, hysteresis on the single plants except Badajoz 4a,
gate-on, and three 4a relay settings (paper 2026-12-31, "Badajoz 4a relay test"). The set list is the G list of v112_run.py g ref2
with the values of the built v112ge2Cw case (build_v112ge2Cw.log) on top. usage: python g4a_run.py <a|b|c> <cpu> [--dry]"""
import ast, os, re, subprocess, sys
import v112_run as v
AL = dict(a=(1.0703, 11.0), b=(1.0746, 9.90), c=(1.0661, 12.40))       # b, c: search_4a.py
k, cpu = sys.argv[1], sys.argv[2]; name = f"v112rG4a_{k}"
log = open(os.path.join(v.HERE, "build_v112ge2Cw.log"), encoding="utf-8", errors="replace").read()
C = ast.literal_eval(re.search(r"sets: (\[.*\])", log).group(1))
merged, pats = {}, []
for s in v.g_sets("ref2") + C:
    d, sel, kv = s.split("|", 2)
    if d == "PATCH":
        if s not in pats: pats.append(s)
        continue
    merged.setdefault((d, sel), {}).update(x.split("=", 1) for x in kv.split(","))
vt, tt = AL[k]
merged[("RES_Plant", "Sbase=646.67")].update(Vt1=f"{vt:.4f}", Tt1=f"{tt:g}")
hyst = [p for p in pats if "patch_hyst.py" in p]; assert len(hyst) == 1
plain = re.search(r"--plain (\S+)", hyst[0]).group(1)
pats[pats.index(hyst[0])] = hyst[0].replace("--plain " + plain, "--plain " + plain + ",646.67")
sets = [f"{d}|{sel}|" + ",".join(f"{a}={b}" for a, b in m.items()) for (d, sel), m in merged.items()] + pats
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", "v112k", "--from", "b2", "--name", name, "--cpu", cpu]
for s in sets: a += ["--set", s]
print(name, "4a", vt, tt, len(sets), "sets")
if "--dry" in sys.argv:
    print("\n".join(s for s in sets if "646.67" in s or "394.44" in s or s.startswith("PATCH"))); sys.exit()
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
