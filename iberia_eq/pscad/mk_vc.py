"""Stage C specs V5c, V5c2, V4c (paper 2026-12-30): Y5 cascade, levels shifted to the b record of the XCc / H snapshot, published settings unchanged."""
import subprocess, sys, xml.etree.ElementTree as ET, night_common as n
line = lambda f, name: dict(x.split("=", 1) for x in next(l for l in open(f, encoding="utf-8") if l.split("|")[0].strip() == name).split("|", 1)[1].split())
pubv = lambda k: {x.split(":")[0]: float(x.split(":")[1]) for x in k["rvt"].split(",") if x.split(":")[0] in ("611.11", "87.22", "171.11")}
Y5 = line("stagec_night_fill.txt", "v97kgY5"); assert "--mw=4000," in Y5["pat"]
out = []
for name, base, mw, xcc, h in (("v97kgV5c", "v97kgV5", 4000, 0.10, 8), ("v97kgV5c2", "v97kgV5", 4200, 0.10, 8), ("v97kgV4c", "v97kgV4", 4200, 0.15, 16)):
    units = [p for u in ET.parse(f"{n.W}/{base}/v2.pscx").getroot().iter("User") if (u.get("defn") or "").endswith("SyncUnit") for p in [{q.get("name"): q.get("value") for q in u.iter("param")}] if float(p["Sbase"]) < 40000]
    X = {float(p["XCc"]) for p in units if float(p["Sbase"]) != 5556}; H = {float(p["H"]) for p in units if float(p["Sbase"]) == 5556}
    assert X == {xcc} and H == {float(h)}, (base, X, H)
    p = subprocess.run([sys.executable, "shift_levels.py", "stagec_night_fill.txt", "v97kgY5", "v97kgb", base + "b", name, "--zones"], capture_output=True, text=True); assert not p.returncode, p.stderr[-800:]
    o = p.stdout.splitlines(); K = dict(x.split("=", 1) for x in next(l for l in o if l.startswith(name + " |")).split("|", 1)[1].split())
    assert pubv(K) == pubv(Y5) and len(pubv(K)) == 3
    K["pat"] = K["pat"].replace("--mw=4000,", f"--mw={mw},")
    for k in ("snp", "rep", "casebase", "caseallow"): K.pop(k, None)   # Y5 keys: its patched snapshot T5 must not replace the own b snapshot
    K["screen"] = f"XCc-screen-{base[-2:]}"
    assert K["uset"].count("Sbase=5556:H=8.0") == 1; K["uset"] = K["uset"].replace("Sbase=5556:H=8.0", f"Sbase=5556:H={h:.1f}")   # H as in the b snapshot
    print(name, "XCc", xcc, "H", h, "ramp", mw, "published", pubv(K)); print(o[0][o[0].index("[kV]"):])
    out.append(name + " | " + " ".join(f"{a}={b}" for a, b in K.items()))
open("stagec_night_vc.txt", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
