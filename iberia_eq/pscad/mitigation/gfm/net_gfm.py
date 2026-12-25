r"""Network cases for P11 (GFM_DESIGN.md sec 6.3): every RES plant grid forming, or every plant grid following with voltage control (P1 at the matched gain).
The two cases differ only in the control type. Used by build_rt.py --gfm / --p1 on a stage-A case (project not loaded).

usage: python iberia_eq/pscad/mitigation/gfm/net_gfm.py --pscx <case>\v2.pscx --mode gfm [--tgfm 12.5] [--igfm 1.1] [--set K=V ...]
       python iberia_eq/pscad/mitigation/gfm/net_gfm.py --pscx <case>\v2.pscx --mode p1 --kqv <pu/pu> --rec <run>[@t] [--itot 1.1]
gfm: make_resgfm.py builds RES_GFM (and gfmctl); its content then REPLACES the RES_Plant definition (name kept, so stage sets and tools apply); every plant keeps its own values, plus Tgfm (grid forming from that time, default 12.5 s = r 0.5: after the stage-B Kpf (set at r 0) has settled in the 50 ms start filters;
     latched from the plant's own state, so no jump) and Igfm. Other RES_GFM values: its design defaults unless --set.
kqv: only the Qmode-1 gain parameter Kqv (bench source case).
p1:  Qmode acts only from --tp1 (default 12.5 s; constant-PF path before, as the control chain; v77p stage A failed without it);
     patch_ilim.py --itot (total current limit, 1.1); the Qmode-1 gain block (IQREF = G (Vset - VDF), G = 2 built in) reads the new parameter Kqv;
     Qmode 1 on every plant with Vset = VDF0 + IQ0 / Kqv from the chain's own record at t (default 12.1 s, 0.2 s mean): IQREF at r 0 equals the recorded IQ (Kpf of stage B included).
"""
import argparse, copy, os, re, subprocess, sys
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); PS = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, PS)
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mode", required=True, choices=("gfm", "p1", "kqv", "both"))
ap.add_argument("--tgfm", type=float, default=12.5); ap.add_argument("--igfm", type=float, default=1.1); ap.add_argument("--set", action="append", default=[])
ap.add_argument("--kqv", type=float); ap.add_argument("--rec"); ap.add_argument("--itot", type=float, default=1.1); ap.add_argument("--tp1", type=float, default=12.5); a = ap.parse_args()
pv = lambda u: {q.get("name"): q for q in u.iter("param")}
def put(u, k, v): q = pv(u); (q[k].set("value", str(v)) if k in q else ET.SubElement(u.find("paramlist"), "param", name=k, value=str(v)))
if a.mode == "both":                                                          # S36 sec 41: v78, one definition with both switches, both off; cases set them at stage B
    for cmd in ([os.path.join(PS, "patch_ilim.py"), "--pscx", a.pscx, "--itot", "0"], [os.path.abspath(__file__), "--pscx", a.pscx, "--mode", "kqv"],
                [os.path.abspath(__file__), "--pscx", a.pscx, "--mode", "gfm", "--tgfm", "1e9", "--set", "GFon=0"]):
        r = subprocess.run([sys.executable] + cmd, capture_output=True, text=True); print(r.stdout.strip(), r.stderr.strip())
        if r.returncode: sys.exit(f"step failed: {cmd[0]}")
    root = ET.parse(a.pscx).getroot(); n = 0
    for u in root.iter("User"):
        if u.get("defn") == "v2:RES_Plant":
            for k, v in (("Qmode", "0"), ("Tp1", "1e9"), ("Itot", "0"), ("GFon", "0"), ("Tgfm", "1e9")): put(u, k, v)
            n += 1
    open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"{n} plants: one definition with both switches, both off"); sys.exit(0)
if a.mode == "gfm":
    r = subprocess.run([sys.executable, os.path.join(HERE, "make_resgfm.py"), "--pscx", a.pscx], capture_output=True, text=True); print(r.stdout.strip(), r.stderr.strip())
    if r.returncode: sys.exit("make_resgfm failed")
    root = ET.parse(a.pscx).getroot(); defs = root.find("definitions"); gd = [d for d in defs if d.get("name") == "RES_GFM"][0]; rp = [d for d in defs if d.get("name") == "RES_Plant"][0]
    # the network keeps the NAME RES_Plant: every stage-B/C set ("RES_Plant|Sbase=..."), channel name (RES_Plant(i):...) and check tool applies unchanged; only its content is the grid-forming one
    for ch in list(rp): rp.remove(ch)
    for ch in list(gd): rp.append(ch)
    defs.remove(gd)
    dflt = {p.get("name"): (p.find("value").text or "") for p in rp.iter("parameter") if p.find("value") is not None}
    extra = dict(Tgfm=f"{a.tgfm:g}", Igfm=f"{a.igfm:g}"); extra.update(dict(s.split("=", 1) for s in a.set)); n = 0
    for u in root.iter("User"):
        if u.get("defn") == "v2:RES_Plant":
            have = pv(u)
            for k, v in dflt.items():
                if k not in have: put(u, k, v)
            for k, v in extra.items(): put(u, k, v)
            n += 1
    open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"RES_Plant content replaced by RES_GFM; {n} plants grid forming from t = {a.tgfm:g} s, Igfm {a.igfm:g}; written {a.pscx}")
else:
    if a.mode == "p1" and (a.kqv is None or not a.rec): sys.exit("--mode p1 needs --kqv and --rec")
    if a.mode == "p1":
        r = subprocess.run([sys.executable, os.path.join(PS, "patch_ilim.py"), "--pscx", a.pscx, "--itot", f"{a.itot:g}"], capture_output=True, text=True); print(r.stdout.strip(), r.stderr.strip())
        if r.returncode: sys.exit("patch_ilim failed")
    root = ET.parse(a.pscx).getroot(); rp = [d for d in root.find("definitions") if d.get("name") == "RES_Plant"][0]; sch = rp.find("schematic")
    g = [u for u in sch.findall("User") if u.get("defn") == "master:gain" and (u.get("x"), u.get("y")) == ("432", "4536")]
    if len(g) != 1 or pv(g[0])["G"].get("value") not in ("2.0", "Kqv"): sys.exit("Qmode-1 gain block (432, 4536, G 2.0) not found: RES_Plant changed")
    pv(g[0])["G"].set("value", "Kqv")
    if not [p for p in rp.iter("parameter") if p.get("name") == "Kqv"]:
        rp.find("form/category").append(ET.fromstring('<parameter type="Real" name="Kqv" desc="Qmode 1 voltage gain [pu Q / pu V] (net_gfm p1)" content_type="Constant" min="0" max="100" unit="" group="" '
                                                       'helpmode="Append" animate="false"><value>2.0</value><cond type="Enable">true</cond><help /></parameter>'))
    if not [u for u in sch.findall("User") if u.get("defn") == "master:import" and pv(u)["Name"].get("value") == "Kqv"]:
        if [u for u in sch.findall("User") if abs(int(u.get("x")) - 1800) < 80 and abs(int(u.get("y")) - 144) < 40]: sys.exit("place for the Kqv import not free")
        v = copy.deepcopy([u for u in sch.findall("User") if u.get("defn") == "master:import"][0]); v.set("id", "1200000912"); v.set("x", "1800"); v.set("y", "144"); pv(v)["Name"].set("value", "Kqv"); sch.append(v)
    # time gate of the Qmode selection (v77p stage A failed 12:55: Qmode 1 from t 0 while the network voltage builds up): the two selector hardlimits
    # (input const 1 / 2, UL = Qmode) become v2:hlimqt with UL = MERGE(Qmode, 0, TIME >= Tp1): constant-PF path before Tp1, Qmode path after; Tp1 0 = unchanged
    defs_ = root.find("definitions")
    if not [d for d in defs_ if d.get("name") == "hlimqt"]:
        L_ = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); d_ = copy.deepcopy([x for x in L_.iter("Definition") if x.get("name") == "hardlimit"][0])
        d_.set("name", "hlimqt"); d_.set("id", "1200000913"); d_.set("crc", "0"); d_.set("group", "")
        d_.find("form/category").append(ET.fromstring('<parameter type="Real" name="TP" desc="Upper limit acts from this time [s] (0 before)" content_type="Constant" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append" animate="false"><value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
        sg = [x for x in d_.iter("segment") if x.get("name") == "Fortran"][0]; old_ = "        $O = LIMIT($LL, $UL, $I)\n"
        if sg.text.count(old_) != 1: sys.exit("master:hardlimit script not as expected")
        sg.text = sg.text.replace(old_, "        $O = LIMIT($LL, MERGE($UL, 0.0, TIME .GE. $TP), $I)\n"); defs_.append(d_)
    hq = [u for u in sch.findall("User") if u.get("defn") in ("master:hardlimit", "v2:hlimqt") and pv(u).get("UL") is not None and pv(u)["UL"].get("value") == "Qmode"]
    if len(hq) != 2: sys.exit(f"{len(hq)} Qmode selector hardlimits found (expected 2)")
    for u in hq: u.set("defn", "v2:hlimqt"); u.set("name", "v2:hlimqt"); put(u, "TP", "Tp1")
    for u in [w for w in sch.findall("User") if w.get("defn") == "v2:sumilim"]: put(u, "TP", "Tp1")   # total current limit also from Tp1 (start-up currents reach ~5 pu; RES_GFM limits only after release)
    if not [p_ for p_ in rp.iter("parameter") if p_.get("name") == "Tp1"]:
        rp.find("form/category").append(ET.fromstring('<parameter type="Real" name="Tp1" desc="Qmode acts from this time [s]; before: constant power factor (net_gfm)" content_type="Constant" min="0" max="1E+12" unit="" group="" helpmode="Append" animate="false"><value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
    if not [u for u in sch.findall("User") if u.get("defn") == "master:import" and pv(u)["Name"].get("value") == "Tp1"]:
        if [u for u in sch.findall("User") if abs(int(u.get("x")) - 1800) < 80 and abs(int(u.get("y")) - 216) < 40]: sys.exit("place for the Tp1 import not free")
        v = copy.deepcopy([u for u in sch.findall("User") if u.get("defn") == "master:import"][0]); v.set("id", "1200000914"); v.set("x", "1800"); v.set("y", "216"); pv(v)["Name"].set("value", "Tp1"); sch.append(v)
    if a.mode == "kqv":                                                      # bench source case: only the gain parameter (default 2.0 = unchanged behaviour)
        open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"Qmode-1 gain reads Kqv (default 2.0); written {a.pscx}"); sys.exit(0)
    # operating point of each plant at r 0 from the chain's own record (plants by Sbase; channel order from the build's map and Main.f, as shift_levels.py)
    from legacy_out import load
    import numpy as np
    run, t0 = (a.rec.split("@") + ["12.1"])[:2]; t0 = float(t0); W = os.environ.get("PSCAD_WORK", r"C:\PSCAD_work\claude-main"); R = os.environ.get("PSCAD_RUNS", os.path.join(W, "v2_runs"))
    bf = os.path.join(W, re.sub(r"(a|b1|b2|b|c)$", "", run), "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); tt, c = load(os.path.join(R, run), "v2"); m = (tt > t0 - 0.1) & (tt < t0 + 0.1)
    op = {}
    for i, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)):
        sb = f"{float([q.strip() for q in v.split(',')][3]):g}"; op[sb] = (float(c[i + ":VDF"][m].mean()), float(c[i + ":IQ"][m].mean()))
    n = 0
    for u in root.iter("User"):
        if u.get("defn") == "v2:RES_Plant":
            q = pv(u); sb = f"{float(q['Sbase'].get('value')):g}"; kpf = float(q["Kpf"].get("value"))
            if sb not in op: sys.exit(f"plant Sbase {sb} not in record {run}")
            vdf, iq0 = op[sb]; vs = vdf + iq0 / a.kqv; put(u, "Qmode", "1"); put(u, "Kqv", f"{a.kqv:g}"); put(u, "Vset", f"{vs:.5f}"); put(u, "Itot", f"{a.itot:g}"); put(u, "Tp1", f"{a.tp1:g}"); n += 1
            print(f"  Sbase {sb}: VDF0 {vdf:.4f} IQ0 {iq0:+.4f} -> Vset {vs:.5f}")
    open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"{n} plants Qmode 1, Kqv {a.kqv:g}, Itot {a.itot:g}; written {a.pscx}")
