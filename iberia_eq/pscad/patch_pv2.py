r"""Second rooftop-PV band on the 13 Spanish load buses (v112; paper RUNLOG sec 196): small PV trips on the model's own voltage.

usage: python iberia_eq/pscad/patch_pv2.py --pscx <case>\v2.pscx [--mw 0] [--v0 500 | --v0 ARA:431.2,BAD:..] [--width 6] [--dry]
v0 is per bus (a single number sets all 13), v1 = v0 + --width kV.
Law per bus: m = lowest of VF_<bus>(t, t-0.25, t-0.5, t-0.75, t-1.0 s) (the voltage held for 1 s, sampled at 0.25 s steps);
target = clip((m - v0) / (v1 - v0), 0, 1); share s = latched target (integral of the positive part of target - s, T 0.05 s), active after PVEN.
Lost power = --mw x s x (bus load / Spanish load), added to the present band: PVF = ONE_ + PV2m + PVm (the PVF junction input ONE_
becomes ONP_<bus> = ONE_ + PV2m). --mw 0 gives gain 0: PVF is unchanged. Controls only: no electrical node. New storage, so a chain
from r 0 is needed. On a case that already has the band, only --mw / --v0 / --v1 are set (values only, live after a restore).
Channels: PV2s_<bus> (share tripped)."""
import argparse, copy
import xml.etree.ElementTree as ET
G = 18
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mw", type=float, default=0.0)
ap.add_argument("--v0", default="500"); ap.add_argument("--width", type=float, default=6.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); sch = [d for d in root.iter("Definition") if d.get("name") == "Main"][0].find("schematic")
us = [u for u in sch.findall("User") if u.get("x") is not None]; pv = lambda u: {q.get("name"): q for q in u.iter("param")}
val = lambda u, k: pv(u)[k].get("value")
at = lambda u: (int(u.get("x")) // G, int(u.get("y")) // G)
LAB = {}
for u in us:
    if u.get("defn") == "master:datalabel": LAB.setdefault(at(u), []).append(u)
names = {val(u, "Name") for v in LAB.values() for u in v}
near = lambda x, y: [u for u in LAB.get((x, y), [])]
# Spanish load total: the present band's PVm gain is its MW / load total, the same on every bus
pvm = [u for u in us if u.get("defn") == "master:gain" and any(val(l, "Name").startswith("PVm_") for l in near(at(u)[0] + 2, at(u)[1]))]
assert len(pvm) == 13 and len({val(u, "G") for u in pvm}) == 1, ("PVm gains", len(pvm))
PVL = 200.0 / 0.00939374                                   # MW, patch_pvfig480 (band 200 MW)
gain = a.mw / PVL; A = 400.0 / a.width                    # per bus: target = A x m - O_bus, O_bus = v0 / width
sj = {}                                                    # PVF junction of each bus: D input label
for u in us:
    if u.get("defn") != "master:sumjct": continue
    x, y = at(u); out = [val(l, "Name") for l in near(x + 2, y)]
    if out and out[0].startswith("PVF_"): sj[out[0][4:]] = near(x - 2, y)
assert len(sj) == 13 and all(len(v) == 1 for v in sj.values()), ("PVF junctions", {k: len(v) for k, v in sj.items()})
BUS = sorted(sj)
if ":" in a.v0:
    V0 = {k: float(v) for k, v in (x.split(":") for x in a.v0.split(","))}; assert sorted(V0) == BUS, ("--v0 needs exactly these buses", BUS)
else: V0 = {b: float(a.v0) for b in BUS}
VAL = dict({"PV2K": gain, "PV2A": A}, **{f"PV2O_{b}": V0[b] / a.width for b in BUS})
if any(val(u, "Name") == "PV2K" for u in us if u.get("defn") == "master:const"):     # the band is there: values only
    done = [val(u, "Name") for u in us if u.get("defn") == "master:const" and val(u, "Name") in VAL]; assert sorted(done) == sorted(VAL), ("consts", done)
    for u in us:
        if u.get("defn") == "master:const" and val(u, "Name") in VAL: pv(u)["Value"].set("value", f"{VAL[val(u, 'Name')]:.8g}")
    print(f"values set: {a.mw:g} MW, width {a.width:g} kV, v0 " + " ".join(f"{b}:{V0[b]:g}" for b in BUS))
else:
    miss = [b for b in BUS if f"VF_{b}" not in names]; assert not miss and "PVEN" in names and "ONE_" in names, ("labels", miss)
    T = lambda df: [u for u in us if u.get("defn") == df][0]
    lT, cT, mT, iT, hT, pT = (T("master:" + d) for d in ("datalabel", "const", "mult", "integral", "hardlimit", "pgb"))
    sT = [u for u in us if u.get("defn") == "master:sumjct" and val(u, "D") == "1" and val(u, "F") == "1"][0]
    nid = [1_820_000_000]
    def put(tmpl, x, y, **kv):
        e = copy.deepcopy(tmpl); nid[0] += 1; e.set("id", str(nid[0])); e.set("x", str(x * G)); e.set("y", str(y * G)); q = pv(e)
        for k, v_ in kv.items(): q[k].set("value", str(v_))
        sch.append(e); return e
    def new(defn, x, y, **kv):                             # a component type the case does not hold yet
        nid[0] += 1
        e = ET.SubElement(sch, "User", dict(classid="UserCmp", id=str(nid[0]), name=f"master:{defn}", x=str(x * G), y=str(y * G), w="80", h="80", z="-1", orient="0",
                                           defn=f"master:{defn}", link="-1", disable="false"))
        pl = ET.SubElement(e, "paramlist", dict(name="", link="-1", crc="0"))
        for k, v_ in kv.items(): ET.SubElement(pl, "param", dict(name=k, value=str(v_)))
    occ = {at(u) for u in us}
    W, H = 120, 10 * len(BUS) + 6
    free = lambda x0, y0: not any(x0 - 2 <= x <= x0 + W and y0 - 2 <= y <= y0 + H for x, y in occ)
    spot = next(((x, y) for y in range(10, 900, 10) for x in range(10, 700, 10) if free(x, y)), None)
    assert spot, "no free area"
    x0, y0 = spot
    for k, (nm, v_) in enumerate(VAL.items()):
        put(cT, x0 + 7 * k, y0, Name=nm, Value=f"{v_:.8g}"); put(lT, x0 + 7 * k + 2, y0, Name=nm)
    def lab(x, y, nm): put(lT, x, y, Name=nm)
    for r, b in enumerate(BUS):
        y = y0 + 7 + 10 * r; x = x0 + 2
        prev = f"VF_{b}"
        for k in range(1, 5):                              # four 0.25 s delays in a row
            c = x + 8 * (k - 1); lab(c - 2, y, prev); new("tdelay", c, y, Name="", T="0.25", N="25", Intp="0", Init="0", X0="0.0", COM="Delay", Dim="1")
            prev = f"PV2D{k}_{b}"; lab(c + 2, y, prev)
        c = x + 34                                          # lowest of the five
        new("maxmin", c, y, Name="", DPath="1", Type="0", A="0", B="1", C="1", D="1", E="1", F="1", G="0")
        lab(c - 2, y, f"VF_{b}"); lab(c, y - 2, f"PV2D1_{b}"); lab(c - 2, y - 2, f"PV2D2_{b}"); lab(c - 2, y + 2, f"PV2D3_{b}"); lab(c, y + 2, f"PV2D4_{b}"); lab(c + 2, y, f"PV2n_{b}")
        def mul(c, a_, b_, out, yy=y):
            lab(c - 2, yy, a_); put(mT, c, yy); lab(c, yy + 2, b_); lab(c + 2, yy, out)
        def add(c, d_, f_, out, sign="1", yy=y):
            lab(c - 2, yy, d_); put(sT, c, yy, F=sign); lab(c, yy + 2, f_); lab(c + 2, yy, out)
        mul(x + 40, f"PV2n_{b}", "PV2A", f"PV2a_{b}")
        add(x + 46, f"PV2a_{b}", f"PV2O_{b}", f"PV2b_{b}", "-1")
        lab(x + 50, y, f"PV2b_{b}"); put(hT, x + 52, y, UL="1.0", LL="0.0"); lab(x + 54, y, f"PV2t_{b}")
        add(x + 58, f"PV2t_{b}", f"PV2s_{b}", f"PV2e_{b}", "-1")
        lab(x + 62, y, f"PV2e_{b}"); put(hT, x + 64, y, UL="1.0", LL="0.0"); lab(x + 66, y, f"PV2p_{b}")
        y2 = y + 5
        mul(x + 2, f"PV2p_{b}", "PVEN", f"PV2g_{b}", y2)
        lab(x + 6, y2, f"PV2g_{b}"); put(iT, x + 8, y2, T="0.05", YHi="1.0", YLo="0.0", Yo="0.0", Reset="0"); lab(x + 10, y2, f"PV2s_{b}")
        mul(x + 16, f"PV2s_{b}", "PV2K", f"PV2m_{b}", y2)
        add(x + 24, "ONE_", f"PV2m_{b}", f"ONP_{b}", "1", y2)
        lab(x + 30, y2, f"PV2s_{b}"); put(pT, x + 30, y2, Name=f"PV2s_{b}", Max="1.0", Min="0.0")
        pv(sj[b][0])["Name"].set("value", f"ONP_{b}")       # the PVF junction now reads ONE_ + PV2m
    print(f"second PV band on {len(BUS)} buses at grid ({x0}, {y0}): {a.mw:g} MW, width {a.width:g} kV, v0 " + " ".join(f"{b}:{V0[b]:g}" for b in BUS))
if a.dry: raise SystemExit(0)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
