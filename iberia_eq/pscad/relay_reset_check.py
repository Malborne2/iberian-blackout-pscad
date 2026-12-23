r"""Restart-reset trap check for stage-C named relays (RUNLOG S36 sec 19; paper session: v58 M0/M2 4a tripped at r 76.42 only
because the r 76 restart reset a timer that had run since r 68).

A named relay whose stage-C setting (spec rvt / rtt) is reached on the B1 + B2 path before r 76, while the relay is parked in B2,
trips at r 76 + Tt1 because of the restart, not because of the voltage. Settings built from B2 on (as v68gw 4a) carry their timer
through the snapshot and pass.

usage: python iberia_eq\pscad\relay_reset_check.py <stage-C spec file> <spec name> <B1 rec:build> <B2 rec:build> [--b2-set Sbase,..]
  --b2-set: plants whose setting is already built in B2 (their timer passes the snapshot; reported, not failed)
Exit 1 if any relay parked in B2 has VMF above its stage-C Vt1 before r 76 (margin < 0).
"""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
N = {"646.67": "R2_Badajoz4a", "161.11": "R3_Badajoz4b", "131.11": "R4_Badajoz5b1", "120": "R7_BadajozTS3", "130": "R5_Segovia",
     "87.22": "R8_Caceres", "611.11": "R6_Sevilla", "588.89": "R11_Cuenca", "171.11": "R10_Malaga", "170": "R9_Cadiz"}
a = sys.argv[1:]; b2 = set()
if "--b2-set" in a: i = a.index("--b2-set"); b2 = set(a[i + 1].split(",")); del a[i:i + 2]
spec, name, rb1, rb2 = a
L = next(l for l in open(spec, encoding="utf-8") if l.split("|")[0].strip() == name)
rv = dict(x.split(":") for x in re.search(r"rvt=(\S+)", L).group(1).split(",")); rt = dict(x.split(":") for x in re.search(r"rtt=(\S+)", L).group(1).split(","))
bad = 0
for sb, nm in N.items():
    if sb not in rv: continue
    v, t = float(rv[sb]), float(rt.get(sb, "0.1"))
    out = subprocess.run([sys.executable, os.path.join(HERE, "relay_fit_delay.py"), nm, rb1, rb2], env=dict(os.environ, EVAL=f"{v}:{t}"), capture_output=True, text=True).stdout
    m = re.search(r"max before r 55 ([\d.-]+), r 55-76 ([\d.-]+)", out)
    if not m: print(f"{nm}: no VMF ({out[-200:]})"); bad += 1; continue
    mx = max(float(m.group(1)), float(m.group(2))); mg = v - mx
    tr = re.search(r"first trip r (\S+)", out); tr = tr.group(1) if tr else "?"
    flag = "ok" if mg > 0 else ("carried (built from B2)" if sb in b2 else "RESET TRAP"); bad += (mg <= 0 and sb not in b2)
    print(f"{nm:14s} Vt1 {v:.5f} Tt1 {t:5.2f} | VMF max r 0-76 {mx:.5f} | margin {mg:+.5f} pu | B1+B2 trip r {tr} | {flag}")
print("RESET CHECK PASS" if not bad else f"RESET CHECK FAIL: {bad} relay(s)"); sys.exit(1 if bad else 0)
