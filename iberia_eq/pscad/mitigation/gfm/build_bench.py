r"""Single-plant bench for gate A of P11 (GFM_DESIGN.md sec 4): one RES plant on a controllable grid source behind an impedance.

usage: python iberia_eq/pscad/mitigation/gfm/build_bench.py --src C:\PSCAD_work\claude-main\v68kg\v2.pscx --out C:\PSCAD_work\claude-main\gfm\<case>\gfmb.pscx
          [--plant RES_Plant|RES_GFM] [--set K=V ...] (plant parameters) [--scr 5] [--xr 10] [--test KIND,AMP,T1,DUR] [--load 0.8] [--dur 3]

Main is rebuilt from scratch; every definition of the source case is kept (RES_Plant with all patches, varrlc0, ...), so the plant is the
network's plant. The shared DC rail of the case (two DC sources, +-1 pu of 800 kV) is copied unchanged.
Circuit: gfmsig (test signals) -> source3 (external V, f, phase; Z1 from SCR at the plant rating) - GRIDB - breaker3 BRK - PCC - plant AC.
A constant-impedance local load sits at PCC (size --load x plant P; ~0 when off). No wire crosses another: all joins are labels on ports.
Test kinds (gfmsig, time in s): 0 steady; 1 voltage step AMP (fraction) at T1; 2 phase jump AMP deg; 3 frequency ramp AMP Hz/s, clipped
to [FLO, FHI]; 4 loss of grid (BRK opens at T1); 5 voltage dip to AMP pu for DUR; 6 voltage to AMP pu for DUR.
Recorded (besides the plant's own pgbs VD VQ ID IQ VA_PU IA_PU ...): EVS EFS EPS BRK PS QS.
"""
import argparse, copy, math, os, random, re, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--out", required=True); ap.add_argument("--plant", default="RES_Plant")
ap.add_argument("--set", action="append", default=[]); ap.add_argument("--scr", type=float, default=5.0); ap.add_argument("--xr", type=float, default=10.0)
ap.add_argument("--test", default="0,0,1.5,0"); ap.add_argument("--load", type=float, default=0.0); ap.add_argument("--dur", type=float, default=3.0)
ap.add_argument("--p", type=float, default=0.9); ap.add_argument("--vpcc", type=float, default=1.0); ap.add_argument("--flo", type=float, default=47.0); ap.add_argument("--fhi", type=float, default=52.0); ap.add_argument("--replay", default="")
a = ap.parse_args()
LIB = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot()
root = ET.parse(a.src).getroot(); defs = root.find("definitions"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
main = [d for d in defs if d.get("name") == "Main"][0]; sch = main.find("schematic")
old = [u for u in sch if u.tag in ("User", "Wire")]
xy = lambda u: (int(u.get("x")), int(u.get("y")))
rail = [u for u in old if u.get("x") and 1250 <= xy(u)[0] <= 1650 and 5950 <= xy(u)[1] <= 6350]
assert sum(u.get("defn") == "master:source1" for u in rail) == 1, "DC rail source not found"
pl0 = [u for u in old if u.get("defn") == "v2:RES_Plant" and pv(u)["Sbase"].get("value") == "394.44"][0]       # Granada-size plant (the event's first trip)
for u in old: sch.remove(u)
for u in rail: sch.append(u)
ids = set(); rid = lambda: next(i for i in iter(lambda: random.randint(10**8, 2 * 10**9), 0) if i not in ids and not ids.add(i))
def user(defn, x, y, prm=None, base=None):
    if base is not None: u = copy.deepcopy(base)
    else:
        u = ET.Element("User", classid="UserCmp", name=defn, defn=defn, w="40", h="40", z="-1", orient="0", link="-1", disable="false")
        ET.SubElement(u, "paramlist", name="", link="-1", crc="0")
    u.set("id", str(rid())); u.set("x", str(x)); u.set("y", str(y)); pl = u.find("paramlist"); q = pv(u)
    for k, v in (prm or {}).items(): (q[k].set("value", str(v)) if k in q else ET.SubElement(pl, "param", name=k, value=str(v)))
    sch.append(u); return u
def libdefaults(name): return {p.get("name"): (p.find("value").text or "") for p in [d for d in LIB.iter("Definition") if d.get("name") == name][0].iter("parameter") if p.find("value") is not None}
def lib(name, x, y, **prm): d = libdefaults(name); d.update({k: str(v) for k, v in prm.items()}); return user("master:" + name, x, y, d)
DL = dict(animate="0", display="0", datatype="2", index="1", Unit="", ivalue1="0", rvalue1="0", rvalue2="0", showani="0")
def dlab(x, y, n): return user("master:datalabel", x, y, dict(Name=n, **DL))
def nlab(x, y, n): return user("master:nodelabel", x, y, dict(Name=n, MeasV="0", PU="0", VName="VNode", VBase="1"))
def wire(x, y, dx, dy):
    w = ET.SubElement(sch, "Wire", classid="WireOrthogonal", id=str(rid()), name="", x=str(x), y=str(y), w=str(abs(dx) + 10), h=str(abs(dy) + 10), orient="0", disable="false")
    ET.SubElement(w, "vertex", x="0", y="0"); ET.SubElement(w, "vertex", x=str(dx), y=str(dy))
def rec(x, y, n): dlab(x, y, n); wire(x, y, 72, 0); lib("pgb", x + 72, y, Name=n, UseSignalName="0", Display="0", Max="2", Min="-2")
# ---- plant
S = float(pv(pl0)["Sbase"].get("value")); VLL = 400.0
P = user("v2:" + a.plant, 1800, 1800, base=pl0)
setp = dict(s.split("=", 1) for s in a.set); setp.setdefault("Tforce", "1000"); setp.setdefault("Vt1", "1.5")
for k, v in setp.items():
    q = pv(P); (q[k].set("value", v) if k in q else ET.SubElement(P.find("paramlist"), "param", name=k, value=v))
P.set("defn", "v2:" + a.plant); P.set("name", "v2:" + a.plant)
pdef = [d for d in defs if d.get("name") == a.plant][0]                       # parameters the copied instance lacks (e.g. RES_GFM's): definition default
for p in pdef.iter("parameter"):
    if p.get("name") not in pv(P) and p.find("value") is not None: ET.SubElement(P.find("paramlist"), "param", name=p.get("name"), value=p.find("value").text or "")
nlab(1854, 1764, "PCC"); nlab(1854, 1800, "RAILP"); nlab(1854, 1836, "RAILN"); dlab(1746, 1764, "PREF"); dlab(1746, 1800, "FRC"); dlab(1746, 1836, "TRIPX")
# ---- grid: source3 behind Z (SCR at the plant rating), breaker, local load
Zb = VLL**2 / S; Z = Zb / a.scr; phi = math.degrees(math.atan(a.xr))
kpf = float(pv(P)["Kpf"].get("value")) if "Kpf" in pv(P) else 0.0
Ip = complex(a.p, -kpf * a.p) / a.vpcc                                       # I* = (P - jQ)/V*, V real: I = (P - jQ)/V  with Q = Kpf P
Ig = Ip - complex(a.load * a.p, 0) / a.vpcc                                  # current into the grid source (load at constant Z, 1 pu)
E = a.vpcc - Ig * (Z / Zb) * complex(math.cos(math.radians(phi)), math.sin(math.radians(phi)))
VS = abs(E) * VLL; ph0 = math.degrees(math.atan2(E.imag, E.real))
lib("source3", 2600, 1800, Name="GRID", Type="4", Ctrl="2", Imp="1", Z1=f"{Z:.4f}", Phi1=f"{phi:.3f}", View="1", MVA=f"{S}", Vm=f"{VLL}", F="50.0", F0="50.0",
    Es=f"{VS:.4f}", Tc="0.0005", Exph="1", P="PS", Q="QS", ZSeq="0")
dlab(2564, 1764, "EVS"); dlab(2600, 1764, "EFS"); dlab(2636, 1764, "EPS"); nlab(2636, 1800, "GRIDB"); lib("ground", 2564, 1800)
lib("breaker3", 2300, 1800, View="1", NAME="BRK", ROFF="1.0e6", RON="0.005", PRER="0.5")
nlab(2336, 1800, "GRIDB"); nlab(2264, 1800, "PCC")
pld = max(a.load * a.p * S, 0.01) / 3.0
lib("fixed_load", 2000, 1950, PO=f"{pld:.4f}", QO="0.0", VBO=f"{VLL / math.sqrt(3):.4f}", NP="2", NQ="2", NPB="2", NQB="2", NPC="2", NQC="2", FR="50", KPF="0", KQF="0")
nlab(2000, 1932, "PCC"); lib("ground", 2000, 1950)
# ---- test signals: v2:gfmsig
kind, amp, t1, dur = (float(x) for x in a.test.split(","))
OUT = ["EV", "EF", "EP", "BRK", "PREF", "FRC"]; PRM = dict(VS=VS, PH0=ph0, KIND=kind, AMP=amp, T1=t1, DUR=dur, FLO=a.flo, FHI=a.fhi, PSET=a.p)
if not [d for d in defs if d.get("name") == "gfmsig"]:
    d = copy.deepcopy([x for x in LIB.iter("Definition") if x.get("name") == "mult"][0]); d.set("name", "gfmsig"); d.set("id", "1200000920"); d.set("crc", "0"); d.set("group", "")
    cat = d.find("form/category")
    for p in list(cat):
        if p.tag == "parameter": cat.remove(p)
    for n in PRM: cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{n}" content_type="Constant" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append" animate="false"><value>0</value><cond type="Enable">true</cond><help /></parameter>'))
    sc = d.find("script")
    for s in list(sc): sc.remove(s)
    code = ["#LOCAL REAL TT_", "      TT_ = TIME", "      $EV = $VS", "      $EF = 50.0", "      $EP = $PH0", "      $BRK = 0.0", "      $PREF = $PSET", "      $FRC = 0.0",
            "      IF (TT_ .GE. $T1) THEN",
            "        IF (NINT($KIND) .EQ. 1) $EV = $VS*(1.0+$AMP)",
            "        IF (NINT($KIND) .EQ. 2) $EP = $PH0 + $AMP",
            "        IF (NINT($KIND) .EQ. 3) $EF = MIN($FHI, MAX($FLO,",
            "     &      50.0 + $AMP*(TT_ - $T1)))",
            "        IF (NINT($KIND) .EQ. 4) $BRK = 1.0",
            "        IF (NINT($KIND) .EQ. 7) $EV = $VS*$RP(1)",
            "        IF (NINT($KIND) .EQ. 7) $EP = $PH0 + $RP(2)",
            "        IF (NINT($KIND) .GE. 5 .AND. TT_ .LT. $T1+$DUR)",
            "     &      $EV = $VS*$AMP",
            "      ENDIF"]
    ET.SubElement(sc, "segment", name="Fortran", id="920000001", classid="CoreSegment").text = "\n".join(code)
    g = d.find("graphics")
    for p in list(g.findall("Port")): g.remove(p)
    for i, n in enumerate(OUT):
        pt = ET.SubElement(g, "Port", id=str(920000100 + i), classid="Port", x="36", y=str(-90 + 36 * i)); pl = ET.SubElement(pt, "paramlist")
        for k, v in (("name", n), ("internal", "false"), ("cond", "true"), ("mode", "2"), ("datatype", "3"), ("electype", "0"), ("dim", "1")): ET.SubElement(pl, "param", name=k, value=v)
    pt = ET.SubElement(g, "Port", id="920000199", classid="Port", x="-36", y="0"); pl = ET.SubElement(pt, "paramlist")     # replay table input (kind 7)
    for k, v in (("name", "RP"), ("internal", "false"), ("cond", "true"), ("mode", "1"), ("datatype", "3"), ("electype", "0"), ("dim", "2")): ET.SubElement(pl, "param", name=k, value=v)
    defs.append(d)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); rf = a.replay or os.path.join(os.path.dirname(os.path.abspath(a.out)), "replay_const.txt")
if not a.replay: open(rf, "w").write("0.0 1.0 0.0\n1000.0 1.0 0.0\n")
lib("fileread", 1000, 1500, fname=os.path.abspath(rf), path="1", nch="2", tinfo="0", repeat="0", start="1", delay="0.0"); dlab(1072, 1500, "RPL"); dlab(1264, 1500, "RPL")
user("v2:gfmsig", 1300, 1500, {k: f"{v:.6g}" for k, v in PRM.items()})
for i, n in enumerate(["EVS", "EFS", "EPS", "BRK", "PREF", "FRC"]): dlab(1336, 1500 - 90 + 36 * i, n)
for i, n in enumerate(["EVS", "EFS", "EPS", "BRK", "PS", "QS"]): rec(900, 2300 + 72 * i, n)
# ---- run settings, project name
st = {p.get("name"): p for p in root[0].iter("param")}
for k, v in (("time_duration", f"{a.dur:g}"), ("time_step", "20"), ("sample_step", "100"), ("StartType", "0"), ("SnapType", "0"), ("PlotType", "1")): st[k].set("value", v)
s = ET.tostring(root, encoding="unicode").replace('defn="v2:', 'defn="gfmb:').replace('name="v2:', 'name="gfmb:')
s = re.sub(r'(<project[^>]*name=")v2(")', r"\1gfmb\2", s, count=1)
os.makedirs(os.path.dirname(a.out), exist_ok=True); open(a.out, "w", encoding="utf-8").write(s)
print(f"bench {a.out}: plant {a.plant} {S} MVA, SCR {a.scr} X/R {a.xr} (Z {Z:.1f} ohm), source {VS:.2f} kV at {ph0:.2f} deg, load {a.load} x P, test {a.test}, dur {a.dur}")
