r"""Gate for the snapshot tool test runs (paper RUNLOG 58): every component difference between the snapshot's build (v76kg) and
the run's base build (v79hkg; v79hkgD adds the stage C changes of v79hkgDc) goes through snap_gate.
usage: python snpT_gate.py <run name> <snapshot>      (exit 1 if anything is refused)"""
import re, sys, snap_gate
W = r"C:\PSCAD_work\claude-main"
def comps(c):
    t = open(rf"{W}\{c}\v2.pscx", encoding="utf-8").read()
    return [(m.group(1), dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', m.group(2)))) for m in re.finditer(r'<User [^>]*defn="([^"]+)"[^>]*>(.*?)</User>', t, flags=re.S)]
a, b = comps("v76kg"), comps("v79hkg"); assert [d for d, _ in a] == [d for d, _ in b], "component lists differ"
sets = []
for (d, x), (_, y) in zip(a, b):
    diff = {k: y[k] for k in y if snap_gate.num(x.get(k, "")) != snap_gate.num(y[k])}
    if diff:
        key = ",".join(f"{k}={x[k]}" for k in ("P0", "Pmec", "Name") if k in x) or "all=all"
        sets.append(f"{d.removeprefix('v2:')}|{key}|" + ",".join(f"{k}={v}" for k, v in diff.items()))
print(f"{len(sets)} components differ, keys: {sorted({(s.split('|')[0], kv.split('=')[0]) for s in sets for kv in s.split('|')[2].split(',')})}")
bad = snap_gate.declared(snap_gate.check(rf"{W}\v76kg\v2.gf81_x86", sets, rf"{W}\v76kg\v2.pscx"), sys.argv[1], sys.argv[2]) if sys.argv[1] != "none" else \
      snap_gate.check(rf"{W}\v76kg\v2.gf81_x86", sets, rf"{W}\v76kg\v2.pscx")
print(f"{len(bad)} refused" + "".join("\n  " + x for x in bad)); sys.exit(1 if bad else 0)
