r"""Add a PSS1A to the SyncUnit definition of a built v2 case and set it per unit (S31 sec 3; V5 design 3.2).

usage: python iberia_eq\pscad\add_pss.py --pscx C:\PSCAD_work\<case>\v2.pscx --blog iberia_eq\pscad\build_v4b.out
           [--assign "Morocco=40,0.262,0.020" "G6 SW CCGT=20,0.391,0.020" ...]   (name=Kpss,T1,T2; T3 = T1, T4 = T2)
The project must NOT be loaded in PSCAD (skill P12). Refuses to patch twice.
Chain (same equations as rms_sim.py, iberia_eq/rms):
  u   = -(1 - w), from the governor junction (42,48) (S31 sec 14; Wspd gave a saturated start)   gain (68,70) G -1
  yw  = u - realpole(u, PSSTw)  (washout)            realpole (68,74), sumjct (78,70)  [realpole starts from its t=0
                                                     input, so yw = 0 at t = 0]
  y2  = leadlag(PSST1, PSST2) . leadlag(PSST3, PSST4) (68,80), (78,80)
  VSS = hardlimit(PSSK * y2, +-0.1)                  gain (68,86), hardlimit (78,86)
  DVR = DVRI + VSS                                   the Q-loop integrator output label (90,46) DVR -> DVRI; sumjct (92,52)
VREF = sandh + DVR (unchanged), so VSS enters VREF like the RMS model's vs. Before the 5 s release the rotor speed is
locked (u constant), so VSS = 0 then; the RMS adds vs only from 5 s: equivalent.
All connections by datalabels placed on the block ports (skill P2: a label on a port connects without a wire).
New published parameters: PSSK (default 0 = old behaviour), PSSTw 10, PSST1..PSST4 (0.391, 0.020, 0.391, 0.020).
--assign: per-instance values, instances found by the build log's unit line (S, P0, V0, Ph0 as case_v2.py).
"""
import argparse, copy, math, re
import xml.etree.ElementTree as ET
from pathlib import Path

G = 18
PARAMS = [("PSSK", "PSS gain Kpss (pu VREF per pu speed); 0 = no PSS", "0.0"), ("PSSTw", "PSS washout time constant (s)", "10.0"),
          ("PSST1", "PSS lead-lag 1 T1 (s)", "0.391"), ("PSST2", "PSS lead-lag 1 T2 (s)", "0.020"),
          ("PSST3", "PSS lead-lag 2 T1 (s)", "0.391"), ("PSST4", "PSS lead-lag 2 T2 (s)", "0.020")]
PARAM_XML = ('<parameter desc="{d}" name="{n}" group="" unit="" min="-1e+308" max="+1e+308" content_type="Constant" type="Real" '
             'helpmode="Append" intent="Input" dim="1" animate="false"><value>{v}</value><cond /><help /><vis /></parameter>')
LEADLAG_XML = ('<User classid="UserCmp" name="" defn="master:leadlag" id="0" x="0" y="0" w="80" h="61" z="-1" orient="0" link="-1" '
               'disable="false"><paramlist name="" link="-1" crc="0"><param name="Name" value="" /><param name="COM" value="Lead_Lag" />'
               '<param name="Reset" value="0" /><param name="Limit" value="0" /><param name="YO" value="0.0" /><param name="G" value="1.0" />'
               '<param name="T1" value="0.01" /><param name="T2" value="0.001" /><param name="Max" value="10.0" /><param name="Min" value="-10.0" />'
               '<param name="Dim" value="1" /></paramlist></User>')
_id = [1_391_000_000]


def nid():
    _id[0] += 1; return str(_id[0])


def place(tmpl, at, **pv):
    el = copy.deepcopy(tmpl); el.set("id", nid()); el.set("x", str(at[0] * G)); el.set("y", str(at[1] * G))
    for p in el.find("paramlist").findall("param"):
        if p.get("name") in pv: p.set("value", str(pv[p.get("name")]))
    return el


def wire(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    el = ET.Element("Wire", {"classid": "WireOrthogonal", "id": nid(), "name": "", "x": str(min(xs) * G), "y": str(min(ys) * G),
                             "w": str((max(xs) - min(xs)) * G + 10), "h": str((max(ys) - min(ys)) * G + 10), "orient": "0", "disable": "false"})
    for x, y in pts: ET.SubElement(el, "vertex", {"x": str((x - min(xs)) * G), "y": str((y - min(ys)) * G)})
    return el


def wire_pts(w):
    x0, y0 = int(w.get("x")), int(w.get("y")); return [((x0 + int(v.get("x"))) // G, (y0 + int(v.get("y"))) // G) for v in w.findall("vertex")]


def patch(defn, hardlimit_tmpl, kind="SyncUnit", mult_tmpl=None):
    d = copy.deepcopy(defn); cat = d.find("form").find("category")
    if any(p.get("name") == "PSSK" for p in cat.findall("parameter")): raise SystemExit(f"{kind} already has the PSS -- refusing to patch twice")
    if kind == "SyncUnit" and not any(p.get("name") == "Kiq" for p in cat.findall("parameter")): raise SystemExit("SyncUnit has no Q loop (add_qloop.py first)")
    sch = d.find("schematic"); T = {}
    for u in sch.findall("User"): T.setdefault(u.get("defn"), u)
    for need in ("master:gain", "master:realpole", "master:sumjct", "master:datalabel", "master:import"):
        if need not in T: raise SystemExit(f"template {need} missing")
    T["master:leadlag"] = ET.fromstring(LEADLAG_XML); T["master:hardlimit"] = hardlimit_tmpl
    lab = lambda at, nm: sch.append(place(T["master:datalabel"], at, Name=nm))
    if kind == "PumpUnit":             # no Q loop: VSS enters the sandh -> VREF wire through a new sumjct (layout of add_qloop.py)
        old = [w for w in sch.findall("Wire") if wire_pts(w) == [(22, 6), (23, 6), (23, 11)]]
        if len(old) != 1: raise SystemExit(f"PumpUnit: expected the sandh->VREF wire, found {len(old)}")
        sch.remove(old[0])
        sch.append(place(T["master:sumjct"], (26, 6), D="1", F="1", A="0", B="0", E="0", G="0"))
        sch.append(wire([(22, 6), (24, 6)])); sch.append(wire([(28, 6), (28, 10), (23, 10), (23, 11)])); lab((26, 8), "VSS")
    else:                              # SyncUnit: the Q-loop integrator output label DVR at (90,46) becomes DVRI
        hit = [u for u in sch.findall("User") if u.get("defn") == "master:datalabel" and int(u.get("x")) // G == 90 and int(u.get("y")) // G == 46]
        if len(hit) != 1: raise SystemExit(f"expected the DVR label at (90,46), found {len(hit)}")
        for p in hit[0].find("paramlist").findall("param"):
            if p.get("name") == "Name":
                if p.get("value") != "DVR": raise SystemExit(f"label at (90,46) is {p.get('value')}, expected DVR")
                p.set("value", "DVRI")
    add = sch.append
    # S31 sec 14: input = -(1 - w) from the governor junction (42,48), not Wspd: the realpole washout starts from 0
    add(place(T["master:gain"], (68, 70), G="-1")); lab((66, 70), "PSEG"); lab((70, 70), "PSU"); lab((42, 48), "PSE")
    # S31 sec 14: PSEG = PSE * L2N (washout starts from 0; PSS active after the 5 s release), mult at (56,96) as gate_pss.py
    add(place(mult_tmpl, (56, 96))); lab((54, 96), "PSE"); lab((56, 98), "L2N"); lab((58, 96), "PSEG")
    add(place(T["master:realpole"], (68, 74), G="1", T="PSSTw", Max="10", Min="-10")); lab((66, 74), "PSU"); lab((70, 74), "PSL")
    add(place(T["master:sumjct"], (78, 70), D="1", F="-1", A="0", B="0", E="0", G="0")); lab((76, 70), "PSU"); lab((78, 72), "PSL"); lab((80, 70), "PSY")
    add(place(T["master:leadlag"], (68, 80), T1="PSST1", T2="PSST2")); lab((66, 80), "PSY"); lab((70, 80), "PS1")
    add(place(T["master:leadlag"], (78, 80), T1="PSST3", T2="PSST4")); lab((76, 80), "PS1"); lab((80, 80), "PS2")
    add(place(T["master:gain"], (68, 86), G="PSSK")); lab((66, 86), "PS2"); lab((70, 86), "PS3")
    add(place(T["master:hardlimit"], (78, 86), UL="0.1", LL="-0.1")); lab((76, 86), "PS3"); lab((80, 86), "VSS")
    if kind == "SyncUnit":
        add(place(T["master:sumjct"], (92, 52), D="1", F="1", A="0", B="0", E="0", G="0")); lab((90, 52), "DVRI"); lab((92, 54), "VSS"); lab((94, 52), "DVR")
    for n, ds, v in PARAMS: cat.append(ET.fromstring(PARAM_XML.format(n=n, d=ds, v=v)))
    y0 = 63 if kind == "SyncUnit" else 43
    for k, (n, _, _) in enumerate(PARAMS): add(place(T["master:import"], (62, y0 + 2 * k), Name=n))
    return d


def publish(defn, kind):
    """S31 sec 12: publish the exciter TA_1 as ExTA and (SyncUnit) the machine Tqo_ as MTq01; defaults = the old literals."""
    cat = defn.find("form").find("category"); sch = defn.find("schematic")
    T = {u.get("defn"): u for u in sch.findall("User")}
    pubs = [("ExTA", "exciter TA_1 amplifier time constant (s)", "0.02", "master:excac_2016_2", "TA_1")]
    if kind == "SyncUnit": pubs.append(("MTq01", "machine q-axis transient open-circuit time constant Tqo_ (s)", "0.85", "master:sync_machine", "Tqo_"))
    ys = 75 if kind == "SyncUnit" else 55
    for k, (n, ds, v, bd, pn) in enumerate(pubs):
        cat.append(ET.fromstring(PARAM_XML.format(n=n, d=ds, v=v)))
        blk = [u for u in sch.findall("User") if u.get("defn") == bd]
        if len(blk) != 1: raise SystemExit(f"{kind}: {len(blk)} {bd}")
        for q in blk[0].find("paramlist").findall("param"):
            if q.get("name") == pn:
                if q.get("value").strip() != v: raise SystemExit(f"{kind} {bd} {pn} = {q.get('value')}, expected {v}")
                q.set("value", n)
        sch.append(place(T["master:import"], (62, ys + 2 * k), Name=n))
        print(f"  {kind}: {bd} {pn} published as {n} (default {v})")


def set_params(root, blog, items):
    """--set "<unit>:key=val,key=val": instance parameters; units by the build-log line, pumps M1-M7 by P0 = -MW."""
    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rms"))
    from case_v2 import _pumps
    units = {}
    for ln in open(blog, encoding="utf-8", errors="replace"):
        m = re.match(r"unit (.+?)\s+at (\S+(?: term)?)\s+P\s+(-?[\d.]+) Q\s+([-+\d.]+) S\s+([\d.]+) V ([\d.]+) ang\s+([-+\d.]+)", ln.strip())
        if m: units[m.group(1).strip()] = ("SyncUnit", float(m.group(5)), float(m.group(3)), float(m.group(6)), math.radians(float(m.group(7))))
    for mm, bus, mw in _pumps(): units[mm] = ("PumpUnit", None, -mw, None, None)
    main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]
    num = lambda s: float(re.match(r"\s*([-+0-9.eE]+)", s).group(1))
    for it in items:
        nm, kvs = it.split(":", 1); kind, S, P0, V0, A0 = units[nm]
        inst = [u for u in main.iter("User") if (u.get("defn") or "").endswith(":" + kind)]
        def ok(p):
            if kind == "PumpUnit": return abs(num(p["P0"]) - P0) < 0.5
            return abs(num(p["Sbase"]) - S) < 1 and abs(num(p["P0"]) - P0) < 1 and abs(num(p["V0"]) - V0) < 2e-4 and abs(num(p["Ph0"]) - A0) < 2e-4
        hit = [u for u in inst if ok({q.get("name"): q.get("value") for q in u.iter("param")})]
        if len(hit) != 1: raise SystemExit(f"{nm}: {len(hit)} instances")
        pl = hit[0].find("paramlist"); have = {q.get("name"): q for q in pl.findall("param")}
        for kv in kvs.split(","):
            k, v = kv.split("=")
            if k in have: have[k].set("value", v)
            else: ET.SubElement(pl, "param", {"name": k, "value": v})
        print(f"  {nm}: {kvs}")


def assign(root, blog, items):
    """Set PSSK / PSST1..4 on SyncUnit instances of Main, found by the build log's unit line (S, P0, V0, Ph0)."""
    units = {}
    for ln in open(blog, encoding="utf-8", errors="replace"):
        m = re.match(r"unit (.+?)\s+at (\S+(?: term)?)\s+P\s+(-?[\d.]+) Q\s+([-+\d.]+) S\s+([\d.]+) V ([\d.]+) ang\s+([-+\d.]+)", ln.strip())
        if m: units[m.group(1).strip()] = (float(m.group(5)), float(m.group(3)), float(m.group(6)), math.radians(float(m.group(7))))
    main = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]
    inst = [u for u in main.iter("User") if (u.get("defn") or "").endswith(":SyncUnit")]
    num = lambda s: float(re.match(r"\s*([-+0-9.eE]+)", s).group(1))
    for it in items:
        nm, vals = it.split("="); k, t1, t2 = [float(v) for v in vals.split(",")]
        S, P0, V0, A0 = units[nm]
        hit = [u for u in inst if (lambda p: abs(num(p["Sbase"]) - S) < 1 and abs(num(p["P0"]) - P0) < 1 and abs(num(p["V0"]) - V0) < 2e-4
                                   and abs(num(p["Ph0"]) - A0) < 2e-4)({q.get("name"): q.get("value") for q in u.iter("param")})]
        if len(hit) != 1: raise SystemExit(f"{nm}: {len(hit)} instances")
        new = {"PSSK": k, "PSST1": t1, "PSST2": t2, "PSST3": t1, "PSST4": t2}
        pl = hit[0].find("paramlist"); have = {q.get("name"): q for q in pl.findall("param")}
        for kk, vv in new.items():
            if kk in have: have[kk].set("value", f"{vv:g}")
            else: ET.SubElement(pl, "param", {"name": kk, "value": f"{vv:g}"})
        print(f"  {nm}: PSSK {k:g} T1/T2 {t1:g}/{t2:g}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--blog", required=True)
    ap.add_argument("--assign", nargs="*", default=[]); ap.add_argument("--defn", nargs="+", default=["SyncUnit"])
    ap.add_argument("--publish", action="store_true"); ap.add_argument("--set", nargs="*", default=[]); a = ap.parse_args()
    root = ET.parse(a.pscx).getroot(); holder = root.find("definitions")
    res = [d for d in holder if d.get("name") == "RES_Plant"][0]
    hl = [u for u in res.find("schematic").findall("User") if u.get("defn") == "master:hardlimit"][0]
    for kind in a.defn:
        old = [d for d in holder if d.get("name") == kind][0]
        mt = [u for u in res.find("schematic").findall("User") if u.get("defn") == "master:mult"][0]
        new = patch(old, copy.deepcopy(hl), kind, copy.deepcopy(mt)); new.set("id", old.get("id"))
        if a.publish: publish(new, kind)
        holder.remove(old); holder.append(new); print(f"{kind} with PSS (PSSK, PSSTw, PSST1..4) written")
    if a.assign: assign(root, a.blog, a.assign)
    if a.set: set_params(root, a.blog, a.set)
    Path(a.pscx).write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8"); print("written", a.pscx)


if __name__ == "__main__":
    main()
