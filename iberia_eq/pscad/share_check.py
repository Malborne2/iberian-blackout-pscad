r"""Part II fine tuning group A (S36 sec 81; paper plan docs/PART2_FINE_TUNING.md): check a partial-share GFM / P1 case before stage B2.
Exactly the listed plants (by Sbase) carry the switch (GFon 1 for gfm, Qmode 1 for p1); every RES_Plant parameter of every other plant, and every
parameter of the listed plants outside the switch keys, equals the reference case (the control v76k). Exit 1 on any difference.
usage: python iberia_eq\pscad\share_check.py --pscx <case>\v2.pscx --ref C:\PSCAD_work\claude-main\v76k\v2.pscx --ref2 C:\PSCAD_work\claude-main\v78\v2.pscx --type gfm|p1 --sbase 3988.89,1536.67
"""
import argparse, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--ref", required=True); ap.add_argument("--type", choices=("gfm", "p1"), required=True)
ap.add_argument("--sbase", required=True); ap.add_argument("--ref2", default="", help="defaults for parameters the reference lacks (the v78 base case: same model, new GFM / P1 parameters, switches off)"); a = ap.parse_args()
KEYS = {"gfm": ("GFon", "Tgfm", "TV"), "p1": ("Qmode", "Kqv", "Itot", "Tp1", "Vset")}[a.type]; SW = KEYS[0]
want = {f"{float(x):g}" for x in a.sbase.split(",")}
def plants(f):
    out = {}
    for u in ET.parse(f).getroot().iter("User"):
        if u.get("defn", "").endswith(":RES_Plant"):
            p = {q.get("name"): q.get("value") for q in u.iter("param")}; out[f"{float(p['Sbase']):g}"] = p
    return out
C, R = plants(a.pscx), plants(a.ref); bad = 0
if a.ref2:
    for sb, d in plants(a.ref2).items():
        for k, v in d.items(): R.setdefault(sb, {}).setdefault(k, v)
if set(C) != set(R): print(f"plant sets differ: {sorted(set(C) ^ set(R))}"); bad += 1
if not want <= set(C): print(f"listed plants missing: {sorted(want - set(C))}"); bad += 1
for sb in sorted(set(C) & set(R), key=float):
    c, r = C[sb], R[sb]; on = sb in want
    sw = c.get(SW, "0")
    if (abs(float(sw) - 1) < 1e-9) != on: print(f"Sbase {sb}: {SW} {sw}, expected {'1' if on else 'off'}"); bad += 1
    for k in sorted(set(c) | set(r)):
        if on and k in KEYS: continue
        if c.get(k) != r.get(k): print(f"Sbase {sb}: {k} {r.get(k)} (ref) -> {c.get(k)}"); bad += 1
print(f"share_check {a.type}: {len(want)} plants switched ({', '.join(sorted(want, key=float))}), {len(C)} plants, {bad} differences: " + ("PASS" if not bad else "FAIL"))
sys.exit(1 if bad else 0)
