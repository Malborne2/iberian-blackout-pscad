r"""Audit of built Part II cases from their .pscx (RUNLOG sec 254). usage: python part2_case_audit.py <base case> <case> [...]   env PSCAD_CASES
Per case: RES plants (relay fields equal to the base?), control of each plant, units that differ or are new, all other parameter changes by definition."""
import os, re, sys, collections
C = os.environ.get("PSCAD_CASES", "C:/PSCAD_work/claude-main")
def rd(d):
    x = open(f"{C}/{d}/v2.pscx", encoding="utf-8", errors="ignore").read(); o = collections.defaultdict(list)
    for u in re.finditer(r'<User [^>]*?defn="([^"]+)"[^>]*>.*?</User>', x, re.S): o[u[1]].append(dict(re.findall(r'<param name="([^"]*)" value="([^"]*)"', u[0])))
    return o
REL = re.compile(r"(Vt\d|Tt\d|Share\d|Nsub|Trel|Tforce|Kpf|Sbase|P0\w*|Pref\w*|Q0\w*)$")
A = rd(sys.argv[1])
for case in sys.argv[2:]:
    B = rd(case); print("=====", case); ra, rb = A["v2:RES_Plant"], B["v2:RES_Plant"]
    bad = [(i, k, p.get(k), q.get(k)) for i, (p, q) in enumerate(zip(ra, rb)) for k in set(p) | set(q) if REL.match(k) and p.get(k) != q.get(k)]
    print("plants", len(ra), len(rb), "| relay/size fields that differ:", bad[:12] or "none")
    new = sorted({k for p, q in zip(ra, rb) for k in q if k not in p})
    for k in new:
        v = collections.defaultdict(list); [v[q.get(k)].append(q.get("Sbase")) for q in rb]
        if len(v) > 1: print("  ", k, {a: (b if len(b) < 6 else f"{len(b)} plants") for a, b in v.items()})
    if new: print("   same in all plants:", {k: rb[0].get(k) for k in new if len({q.get(k) for q in rb}) == 1})
    ua, ub = A["v2:SyncUnit"], B["v2:SyncUnit"]; left = list(ub); miss = []
    for u in ua:
        m = next((w for w in left if w == u), None)
        if m is None: miss.append(u)
        else: left.remove(m)
    print("units", len(ua), len(ub), "| unchanged", len(ua) - len(miss), "| changed or new in the case:", len(left))
    if len(ub) > len(ua): [print("   new", {k: w.get(k) for k in ("P0", "Q0", "Sbase", "H", "Vt0", "Vref", "Kdrp", "Kiq", "Xd", "QMAX", "Uel", "Ttrip")}) for w in left]
    for d in sorted(set(A) | set(B)):
        if d in ("v2:RES_Plant", "v2:SyncUnit"): continue
        n = sum(1 for p, q in zip(A[d], B[d]) if p != q)
        if n or len(A[d]) != len(B[d]): print("  ", d, "count", len(A[d]), len(B[d]), "changed", n)
# clock-timed events: a Part II collapse stage (name ending in C) must have none (owner: no timed loss in Part II); exit 1 if one is on
import xml.etree.ElementTree as ET
fail = 0
for case in sys.argv[2:]:
    us = [d for d in ET.parse(f"{C}/{case}/v2.pscx").getroot().iter("Definition") if d.get("name") == "Main"][0].find("schematic").findall("User")
    pv = lambda u: {q.get("name"): q.get("value") for q in u.iter("param")}; at = lambda u: (int(u.get("x")) // 18, int(u.get("y")) // 18); lab = collections.defaultdict(list)
    for u in us:
        if u.get("defn") == "master:datalabel": lab[at(u)].append(pv(u)["Name"])
    un = [float(pv(u)["G"]) for u in us if u.get("defn") == "master:gain" and any(re.fullmatch(r"UN\d+", s) for s in lab.get((at(u)[0] - 2, at(u)[1]), []))]
    o = rd(case); trip = [u["P0"] for u in o["v2:SyncUnit"] if float(u.get("Ttrip") or 1e9) < 1e5]; hvb = any(p.get("X") == "95.960" for p in o["master:compare"])
    forced = [(p["Sbase"], p["Tforce"]) for p in o["v2:RES_Plant"] if float(p["Tforce"]) < 1e5]; kiq = [u["P0"] for u in o["v2:SyncUnit"] if u["P0"] in ("660.0", "1045.0", "1692.0", "570.0", "290.0", "320.0", "330.0") and float(u["Kiq"])]
    on = bool(any(un) or trip or hvb); stage_c = case.endswith("C")
    print(f"{case}: listed losses {-sum(un) * 12943:.0f} MW ({sum(1 for g in un if g)}), unit trips {trip or 'none'}, HVDC block {'ON' if hvb else 'off'}, forced plants {forced or 'none'}, slow reactive control active on {len(kiq)} of G1-G7" + (" -> FAIL" if stage_c and (on or kiq) else ""))
    fail |= stage_c and (on or bool(kiq))
sys.exit(1 if fail else 0)
