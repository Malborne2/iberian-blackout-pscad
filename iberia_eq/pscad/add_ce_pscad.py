r"""Add the v5 CE equivalent to a built v2 case, replacing the France source (S31 sec 12; V5 design 3.4).

usage: python iberia_eq\pscad\add_ce_pscad.py --pscx C:\PSCAD_work\<case>\v2.pscx --work-src C:\PSCAD_work\v4b [--params v5]
The project must NOT be loaded in PSCAD (skill P12). Refuses to patch twice.
Topology (as iberia_eq/rms/ce_equiv.py):
  bus FR --BRKFR-- node FR_S --[pi X_IW]-- node CEW (SyncUnit CE-West) --[pi X_EW]-- node CEE (SyncUnit CE-East)
The source3 at FR_S is disabled (disable="true"), so BRKFR still measures the tie (PFR / QFR) and can still open it.
Parameters from iberia_eq/rms/v5_params.json ("ce" block plus unit_params for CE-West / CE-East); initial P0, Q0, V0,
Ph0 of the two machines from ce_equiv.add_ce on the same load-flow case, so the RMS twin and PSCAD start identically.
Geometry read from the case (S31 sec 12): SyncUnit terminal T at (x+3, y); pi_section N1 (x-1, y), N2 (x+1, y); all
connections by nodelabels placed on the ports (skill P2). Placed in an empty area found by scanning the Main canvas.
"""
import argparse, copy, json, math, os, re, sys
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "rms"))
G = 18; W50 = 2 * math.pi * 50


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--work-src", required=True)
    ap.add_argument("--params", default="v5"); a = ap.parse_args()
    from case_v2 import load_case
    from ce_equiv import add_ce
    P = json.load(open(os.path.join(HERE, "..", "rms", f"{a.params}_params.json"), encoding="utf-8"))
    ce = {k: v for k, v in P["ce"].items() if not k.startswith("_")}; up = P.get("unit_params", {})
    C = load_case(a.work_src); add_ce(C, **ce); U = {u["name"]: u for u in C["units"]}
    root = ET.parse(a.pscx).getroot(); main_ = [d for d in root.iter("Definition") if d.get("name") == "Main"][0]; sch = main_.find("schematic")
    users = sch.findall("User")
    if any((q.get("value") or "") == "CEW" for u in users for q in u.iter("param") if q.get("name") == "Name"):
        raise SystemExit("CE equivalent already present -- refusing to patch twice")
    src = [u for u in users if u.get("defn") == "master:source3"]
    if len(src) != 1: raise SystemExit(f"expected one source3, found {len(src)}")
    src[0].set("disable", "true")
    # templates
    pi_t = [u for u in users if u.get("defn") == "master:pi_section"][0]
    nl_t = [u for u in users if u.get("defn") == "master:nodelabel"][0]
    sus = [u for u in users if (u.get("defn") or "").endswith(":SyncUnit")]
    num = lambda s: float(re.match(r"\s*([-+0-9.eE]+)", s).group(1))
    mor = [u for u in sus if abs(num({q.get("name"): q.get("value") for q in u.iter("param")}["Sbase"]) - 5556.0) < 1][0]   # Morocco: xt 0
    # empty area: 40 x 10 grid units right of everything at the top
    occ = [(int(u.get("x")) // G, int(u.get("y")) // G) for u in users]
    x0 = max(x for x, y in occ) + 10; y0 = 10
    _id = [1_392_000_000]
    def nid(): _id[0] += 1; return str(_id[0])
    def put(t, at, **pv):
        el = copy.deepcopy(t); el.set("id", nid()); el.set("x", str(at[0] * G)); el.set("y", str(at[1] * G)); el.set("disable", "false")
        pl = el.find("paramlist"); have = {q.get("name"): q for q in pl.findall("param")}
        for k, v in pv.items():
            if k in have: have[k].set("value", str(v))
            else: ET.SubElement(pl, "param", {"name": k, "value": str(v)})
        sch.append(el); return el
    lab = lambda at, nm: put(nl_t, at, Name=nm)
    # lines
    for k, (n1, n2, X, nm) in enumerate((("FR_S", "CEW", ce["X_IW"], "L_CEW"), ("CEW", "CEE", ce["X_EW"], "L_CEE"))):
        at = (x0 + 4 + 10 * k, y0)
        put(pi_t, at, Name=nm, Rp1=f"{0.01 * X:.6g}", Lp1=f"{X / W50:.6g}", Cp1="1e-06", Rz1=f"{0.03 * X:.6g}", Lz1=f"{3 * X / W50:.6g}", Cz1="1e-06")
        lab((at[0] - 1, at[1]), n1); lab((at[0] + 1, at[1]), n2)
        print(f"  {nm}: {n1} - {n2}, X {X:g} ohm (L {X / W50:.5f} H, R 1 % of X)")
    # machines
    for k, (nm, node) in enumerate((("CE-West", "CEW"), ("CE-East", "CEE"))):
        u = U[nm]; kv = up.get(nm, {}); S = u["S"]
        prm = dict(Sbase=f"{S:.1f}", Vbase="400", VbaseLN="230.9401", Ibase=f"{S / (3 ** 0.5 * 400):.4f}", H=f"{u['H']:g}",
                   P0=f"{u['P0']:.1f}", Q0=f"{u['Q0']:.1f}", V0=f"{u['V0']:.5f}", Ph0=f"{u['Ph0']:.6f}",
                   Pmec="0.000000", Kgov=f"{kv.get('Kgov', u['Kgov']):g}", Tgov=f"{kv.get('Tgov', u['Tgov']):g}", GovLim=f"{u['GovLim']:g}",
                   KA="80", KF="0.03", TF="1.0", XCc="0.0", Kdrp="0.0", Kiq="0.0", PSSK="0", Ttrip="1e6", Ptrip="0.0",
                   XmD="1.79", XmD1="0.169", XmD2="0.135", XmQ="1.71", XmQ1=f"{kv.get('Xq1', 0.228):g}", XmQ2="0.2", XmP="0.130",
                   ExTA="0.02", MTq01=f"{kv.get('Tq01', 0.85):g}")
        at = (x0 + 4 + 10 * k, y0 + 8); put(mor, at, **prm); lab((at[0] + 3, at[1]), node)
        print(f"  {nm} at {node}: " + ", ".join(f"{k_}={v}" for k_, v in prm.items() if k_ in ("Sbase", "H", "P0", "Q0", "V0", "Ph0", "Kgov", "Tgov", "XmQ1", "MTq01")))
    Path(a.pscx).write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8"); print("written", a.pscx, "(source3 disabled)")


if __name__ == "__main__":
    main()
