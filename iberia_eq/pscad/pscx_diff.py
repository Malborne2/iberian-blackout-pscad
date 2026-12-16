r"""Element-level difference of two PSCAD .pscx cases (S34c sec 101: checks of build_rt --generate-only options).

usage: python iberia_eq\pscad\pscx_diff.py <a.pscx> <b.pscx> [--max 40]
For every definition (Main and the modules): schematic elements added / removed / changed, matched by element id
(defn, grid position, parameters that differ); definition form parameters added; instance parameters that differ.
Wires are compared as a multiset of (x, y, vertices). Electrical-element changes are flagged ('ELEC') so the node cost of a
patch can be read off: a new electrical node needs a new electrical element or a new node-label name on Main.
"""
import argparse, collections
import xml.etree.ElementTree as ET
ELEC = ("rtcbranch", "var_impedance", "varrlc", "pi_section", "breaker", "breaker3", "resistor", "capacitor", "inductor",
        "nodelabel", "xnode", "ground", "source", "src_ccin", "fixed_load", "tline", "xfmr", "sync_machine", "peswitch", "multimeter")
ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--max", type=int, default=40); A = ap.parse_args()
def defs(p): return {d.get("name"): d for d in ET.parse(p).getroot().iter("Definition")}
def pv(u): return {q.get("name"): q.get("value") for q in u.iter("param")}
def els(d):
    s = d.find("schematic")
    if s is None: return {}, collections.Counter()
    us = {u.get("id"): u for u in s if u.tag != "Wire" and u.get("x") is not None}
    ws = collections.Counter((w.get("x"), w.get("y"), tuple((v.get("x"), v.get("y")) for v in w.iter("vertex"))) for w in s if w.tag == "Wire")
    return us, ws
def tag(u):
    dn = u.get("defn") or ""; e = " ELEC" if any(k in dn for k in ELEC) else ""
    return f"{dn} @({int(u.get('x')) // 18},{int(u.get('y')) // 18}){e}"
DA, DB = defs(A.a), defs(A.b); total = 0
for n in sorted(set(DA) | set(DB)):
    if n not in DA or n not in DB: print(f"[{n}] definition {'added' if n in DB else 'removed'}"); total += 1; continue
    ua, wa = els(DA[n]); ub, wb = els(DB[n]); out = []
    for i in sorted(set(ub) - set(ua)): out.append(f"  + {tag(ub[i])} {({k: v for k, v in pv(ub[i]).items() if k in ('Name', 'G', 'X', 'T', 'C', 'R', 'VName', 'MeasV')})}")
    for i in sorted(set(ua) - set(ub)): out.append(f"  - {tag(ua[i])} {({k: v for k, v in pv(ua[i]).items() if k in ('Name', 'G', 'X', 'T', 'C', 'R')})}")
    for i in sorted(set(ua) & set(ub)):
        x, y = ua[i], ub[i]; pa, pb = pv(x), pv(y)
        dp = {k: (pa.get(k), pb.get(k)) for k in set(pa) | set(pb) if pa.get(k) != pb.get(k)}
        if x.get("defn") != y.get("defn") or (x.get("x"), x.get("y")) != (y.get("x"), y.get("y")) or dp:
            hd = f"{x.get('defn')} -> {y.get('defn')}" if x.get("defn") != y.get("defn") else ""
            out.append(f"  ~ {tag(y)} {hd} {dp if len(dp) <= 12 else f'{len(dp)} params'}")
    if wa != wb: out.append(f"  wires: -{sum((wa - wb).values())} +{sum((wb - wa).values())}")
    fa = {p.get("name") for p in DA[n].iter("parameter")}; fb = {p.get("name") for p in DB[n].iter("parameter")}
    if fa != fb: out.append(f"  form parameters: +{sorted(fb - fa)} -{sorted(fa - fb)}")
    if out:
        total += len(out); print(f"[{n}] {len(out)} difference(s)")
        print("\n".join(out[:A.max]) + (f"\n  ... {len(out) - A.max} more" if len(out) > A.max else ""))
print(f"{total} difference line(s)")
