r"""Bench for the audit findings 3 and 5 (MODEL_AUDIT.md): three RES_Plant instances (3988.89, 646.67, 120 MVA), each on its own 400 kV source
behind 400^2 / (SCR x S) ohm, DC 800 kV. The plant definition is copied from a case (read only); extra output channels are added to the bench copy.

usage: python iberia_eq\pscad\bench_resplant.py <tag> [--filter rtc|var|varb] [--pref 0.9,0.9,0.9] [--trip 1e6] [--dur 3.0] [--scr 5]
  rtc = as built; var = patch_cftrip.py (var_impedance); varb = var_impedance whose CFX is Cf already in #BEGIN.
Writes C:\PSCAD_work\claude-main\resbench\<tag>\rb.pscx and its build folder; plot and EMTDC step 20 us."""
import argparse, copy, os, subprocess, sys, time
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("tag"); ap.add_argument("--filter", default="rtc", choices=("rtc", "var", "varb")); ap.add_argument("--pref", default="0.9,0.9,0.9")
ap.add_argument("--trip", type=float, default=1e6); ap.add_argument("--noblock", action="store_true", help="trip = Force only: current order to zero, gates keep switching"); ap.add_argument("--dur", type=float, default=3.0); ap.add_argument("--scr", type=float, default=5.0)
ap.add_argument("--base", default=r"C:\PSCAD_work\claude-main\v80\v2.pscx"); A = ap.parse_args()
WORK = rf"C:\PSCAD_work\claude-main\resbench\{A.tag}"; os.makedirs(WORK, exist_ok=True); PSCX = os.path.join(WORK, "rb.pscx")
log = open(os.path.join(WORK, "bench.log"), "w")
def L(*x): print(*x, flush=True); print(*x, file=log, flush=True)
SIZES = (3988.89, 646.67, 120.0); PREF = [float(v) for v in A.pref.split(",")]
CH = ("Pref", "IDREF", "IDREF_L", "IDF", "ID", "IQ", "UD", "UQ", "VD", "VDF", "PMEAS", "TRIP", "ILA", "ICA")

t = open(r"C:\PSCAD_work\lt6\lt6_template.pscx", encoding="utf-8").read().replace("lt6:", "rb:").replace('name="lt6"', 'name="rb"')
open(PSCX, "w", encoding="utf-8").write(t); root = ET.parse(PSCX).getroot(); defs = root.find("definitions")
src = ET.parse(A.base).getroot()
rp = copy.deepcopy([d for d in src.iter("Definition") if d.get("name") == "RES_Plant"][0]); defs.append(rp)
INST = {}
for u in src.iter("User"):
    if (u.get("defn") or "").endswith(":RES_Plant"):
        p = {q.get("name"): q.get("value") for q in u.iter("param")}
        INST.setdefault(round(float(p["Sbase"]), 2), p)
sch = rp.find("schematic"); els = [u for u in sch if u.get("x") is not None]
lab0 = [u for u in els if u.get("defn") == "master:datalabel"][0]; pgb0 = [u for u in els if u.get("defn") == "master:pgb"][0]
x0 = min(int(u.get("x")) for u in els) // 18 + 4; y0 = max(int(u.get("y")) for u in els) // 18 + 12; nid = 1_540_000_000
def put(tmpl, x, y, name):
    global nid; nid += 1; e = copy.deepcopy(tmpl); e.set("id", str(nid)); e.set("x", str(x * 18)); e.set("y", str(y * 18)); e.set("orient", "0")
    for q in e.iter("param"):
        if q.get("name") == "Name": q.set("value", name)
    sch.append(e); return e
for k, n in enumerate(CH):                                   # label at (x, y), pgb 4 grid units right, joined by a wire
    y = y0 + 4 * k; put(lab0, x0, y, n); g = put(pgb0, x0 + 4, y, "B_" + n)
    for q in g.iter("param"):
        if q.get("name") == "UseSignalName": q.set("value", "0")
    nid += 1; w = ET.SubElement(sch, "Wire", classid="WireOrthogonal", id=str(nid), x=str(x0 * 18), y=str(y * 18), name="", w="82", h="10", orient="0")
    ET.SubElement(w, "vertex", x="0", y="0"); ET.SubElement(w, "vertex", x="72", y="0")
if A.trip < 1e5 and not A.noblock:                                             # a relay trip blocks the gates (EN = ONE - TRIP1); Force does not: feed EN from TRIP in the bench copy
    at = {(int(u.get("x")), int(u.get("y"))): u for u in sch.findall("User") if u.get("defn") == "master:datalabel"}
    nm = lambda p: [q for q in at[p].iter("param") if q.get("name") == "Name"][0] if p in at else None
    hit = []
    for u in sch.findall("User"):
        if u.get("defn") != "master:sumjct": continue
        x, y = int(u.get("x")), int(u.get("y")); out = nm((x + 36, y))
        if out is not None and out.get("value") == "EN":
            hit += [q for q in (nm((x - 36, y)), nm((x, y + 36)), nm((x, y - 36))) if q is not None and q.get("value") == "TRIP1"]
    assert len(hit) == 1, hit; hit[0].set("value", "Force"); L("bench copy: EN = ONE - Force (gates block on the bench trip; TRIP would latch itself through TRIP0 = ONE - EN)")
open(PSCX, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
if A.filter != "rtc":
    r = subprocess.run([sys.executable, os.path.join(HERE, "patch_cftrip.py"), "--pscx", PSCX], capture_output=True, text=True); L(r.stdout.strip(), r.stderr.strip()[-600:]); assert r.returncode == 0
if A.filter == "varb":                                       # CFX = Cf already in #BEGIN, before var_impedance reads it
    lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); tr = ET.parse(PSCX); root = tr.getroot(); defs = root.find("definitions")
    d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "gain"][0]); d.set("name", "cfxgain"); d.set("id", "1200000904"); d.set("crc", "0"); d.set("group", "")
    seg = [s for s in d.iter("segment") if s.get("name") == "Fortran"][0]; assert seg.text.count("      $OUT = $G * $IN\n") == 1
    seg.text = "#BEGIN\n      $OUT = $G\n#ENDBEGIN\n" + seg.text
    defs.append(d); s2 = [x for x in root.iter("Definition") if x.get("name") == "RES_Plant"][0].find("schematic")
    g = [u for u in s2.findall("User") if u.get("defn") == "master:gain" and [q.get("value") for q in u.iter("param") if q.get("name") == "G"] == ["Cf"]]
    assert len(g) == 1; g[0].set("defn", "rb:cfxgain"); g[0].set("name", "rb:cfxgain")
    open(PSCX, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); L("CFX initialised to Cf in #BEGIN")
txt = open(PSCX, encoding="utf-8").read().replace("v2:", "rb:"); open(PSCX, "w", encoding="utf-8").write(txt)

import mhi.pscad
os.environ['PATH'] = os.path.join(WORK, 'rb.gf81_x86') + os.pathsep + os.environ.get('PATH', '')     # as bench_avr.py (RUNLOG S30)
pscad = mhi.pscad.launch(minimize=False, splash=False, timeout=60)
try:
    if not pscad.licensed():
        c = pscad.get_available_certificates(); c = next(iter(c.values())) if isinstance(c, dict) else c[0]; pscad.get_certificate(c)
    pscad.load(PSCX); prj = pscad.project("rb"); cv = prj.canvas("Main")
    def lab(x, y, n, d="datalabel"): e = cv.add_component("master", d, x, y, 0); e.parameters(Name=n); return e
    def comp(defn, x, y, lib="master", **pv):
        e = cv.add_component(lib, defn, x, y, 0)
        if pv: e.parameters(**pv)
        return e
    def first(e): return list(e.ports().values())[0]
    dc = comp("source1", 10, 10, ACDC="1", Esd="800 [kV]"); pe = sorted(dc.ports().values(), key=lambda v: v.x); lab(pe[0].x, pe[0].y, "RAILP", "nodelabel"); lab(pe[-1].x, pe[-1].y, "RAILN", "nodelabel")
    L("dc ports", {k: (v.x, v.y) for k, v in dc.ports().items()})
    ts = comp("time-sig", 30, 10); q = first(ts); lab(q.x, q.y, "TT")
    fr = comp("compare", 40, 10, X=f"{A.trip:g}", OL="0.0", OH="1.0"); P = fr.ports(); ki = [k for k in P if k in ("I", "IN")][0]; ko = [k for k in P if k in ("O", "OUT")][0]
    lab(P[ki].x, P[ki].y, "TT"); lab(P[ko].x, P[ko].y, "FRC")
    for k, S in enumerate(SIZES):
        y = 30 + 30 * k; par = dict(INST[round(S, 2)])
        par.update(Lf=f"{76.394 / S:.6g}", Cf=f"{0.001167 * S:.6g}", Ki=f"{489.9 / S:.6g}", Vt1="1.5", Vt2="1.5", Vt3="1.5", Nsub="1", Share1="1.0", Share2="0.0", Share3="0.0", Tforce="1e6", MeasSide="0"); par.pop("Name", None)
        up = comp("upramp", 10, y + 10, X1="0.3", X2="1.5", Y2=f"{PREF[k]:.6f}"); P = up.ports()
        po = max(P.values(), key=lambda v: v.x); pi_ = min(P.values(), key=lambda v: v.x); lab(pi_.x, pi_.y, "TT"); lab(po.x, po.y, f"PR{k + 1}")
        sr = comp("source3", 10, y); z = 400.0 ** 2 / (A.scr * S)
        sr.parameters(Type="4", Imp="IMPEDANCE", Z1=f"{z:.4f} [ohm]", Phi1="85.0 [deg]", Vm="400.0 [kV]", Es="400.0 [kV]", Ph="0.0 [deg]", F="50.0 [Hz]", F0="50.0 [Hz]")
        SP = sr.ports(); n3 = SP["N3"]; gnd = comp("ground", SP["N"].x, SP["N"].y + 2); cv.create_wire((SP["N"].x, SP["N"].y), (first(gnd).x, first(gnd).y))
        mm = comp("multimeter", 20, y); mm.parameters(MeasPh="0", RMS="1", Vrms=f"VB{k + 1}", MeasP="1", P=f"PM{k + 1}", MeasQ="1", Q=f"QM{k + 1}", S="1.0", BaseV="400")
        MP = mm.ports(); cv.create_wire((n3.x, n3.y), (MP["A"].x, MP["A"].y))
        pl = cv.add_component("rb", "RES_Plant", 40, y, 0); PP = pl.ports(); pl.parameters(**{n: v for n, v in par.items() if n in pl.parameters()})
        if k == 0: L("plant ports", {n: (v.x, v.y) for n, v in PP.items()}, "source", {n: (v.x, v.y) for n, v in SP.items()})
        cv.create_wire((MP["B"].x, MP["B"].y), (MP["B"].x, y - 6), (PP["AC"].x + 3, y - 6), (PP["AC"].x + 3, PP["AC"].y), (PP["AC"].x, PP["AC"].y))   # around the control ports
        lab(PP["DCP"].x, PP["DCP"].y, "RAILP", "nodelabel"); lab(PP["DCN"].x, PP["DCN"].y, "RAILN", "nodelabel")
        lab(PP["Pref"].x, PP["Pref"].y, f"PR{k + 1}"); lab(PP["Force"].x, PP["Force"].y, "FRC")
        for i, n in enumerate((f"PM{k + 1}", f"QM{k + 1}", f"VB{k + 1}")):
            x, yy = 70 + 12 * i, y; lab(x, yy, n); g = comp("pgb", x + 6, yy, Name=n); cv.create_wire((x, yy), (first(g).x, first(g).y))
        L(f"plant {k + 1}: S {S} source {z:.2f} ohm Pref {PREF[k]}")
    prj.parameters(time_duration=f"{A.dur:g}", time_step="20", sample_step="20", PlotType="1", StartType="0")
    prj.save(); prj.build()
    msgs = [(str(getattr(m, "status", "")), str(getattr(m, "text", m))) for m in prj.messages()]
    errs = [m for m in msgs if m[0].lower() == "error"]
    for m in errs: L("MSG", m)
    if errs: raise SystemExit(1)
    OUT = os.path.join(WORK, "rb.gf81_x86"); t0 = time.time(); prj.run()
    while True:
        time.sleep(5)
        outs = [os.path.join(OUT, f) for f in os.listdir(OUT) if f.endswith(".out")] if os.path.isdir(OUT) else []
        if outs and all(os.path.getmtime(f) > t0 for f in outs) and not pscad.is_busy():
            try:
                if float(open(sorted(outs)[0]).read().split("\n")[-2].split()[0]) >= A.dur - 0.01: break
            except Exception: pass
        if time.time() - t0 > 900: L("TIMEOUT", (prj.output() or "")[-2000:]); raise SystemExit(2)
    L("run done", round(time.time() - t0), "s")
finally:
    pscad.quit()
