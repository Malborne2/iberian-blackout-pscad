r"""Add the definition RES_GFM (grid-forming plant, P11, GFM_DESIGN.md sec 3) to a .pscx that holds RES_Plant.

usage: python iberia_eq/pscad/mitigation/gfm/make_resgfm.py --pscx <case>\v2.pscx      (project not loaded; RES_Plant is not changed)

RES_GFM = RES_Plant copied (switching bridge, filter, inner current loop, relays, gate blocking, ramp limit, ideal DC side kept) with:
  - the PLL angle renamed THPLL; the angle THETA used by every dq transform and the modulation now comes from v2:gfmctl;
  - the old current references renamed IDREF_O / IQREF_O; IDREF / IQREF (inputs of the inner loop) now come from v2:gfmctl.
gfmctl (Fortran, 10 states; V filtered by TV before the admittance: raw dq voltage carries +-0.15 pu switching ripple, bench a1_gfm). Phasors in the plant frame, x = d - j q (checked: Q = vd iq - vq id, absorbing < 0, bench a1_gfl0):
  before Tgfm (or GFon = 0): grid following as RES_Plant (THETA = THPLL, references = old ones); E = V + Zv I is tracked;
  at Tgfm: angle frozen at THPLL, E0 = |E|, its direction kept, Q0 = Q; no jump (i_unlimited = i_ref at release);
  then  Iu = (E - V)/(Rv + jXv),  E = (E0 + NQ (Q0 - Qf)) at the kept direction, Qf = LPF(Q, TQ);
        Pu = Re(V conj Iu)  (virtual power), P* = Pav min(1, |V|/0.9);
        dw = LPF(MP (P* - Pu), TW);  d theta/dt = w0 (1 + dw + cn + cp);
        cn in [-FCAP, 0]: integral of -KIC (Pu - Pav) while Pu > Pav or cn < 0, plus -KPC max(0, Pu - Pav)   (no storage: P <= Pav)
        cp in [0, FCAP]:  integral of -KIC Pu while Pu < 0 or cp > 0, plus KPC max(0, -Pu)                   (lower cap: P >= 0)
        Iref = Iu min(1, Igfm/|Iu|)   (whole vector, no priority);
  while TRIP > 0.5 every state is held.
"""
import argparse, copy, sys
import xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); defs = root.find("definitions"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
PRM = [("GFon", 1.0, "1 = grid forming after Tgfm, 0 = grid following"), ("Tgfm", 1.0, "Release time of grid forming [s]"), ("MP", 0.02, "Frequency droop [pu f / pu P]"),
       ("TW", 0.1, "Frequency filter [s]"), ("NQ", 0.05, "Voltage droop [pu V / pu Q]"), ("TQ", 0.05, "Q filter [s]"), ("Rv", 0.06, "Virtual resistance [pu]"),
       ("Xv", 0.30, "Virtual reactance [pu]"), ("Igfm", 1.1, "Total current limit [pu]"), ("KIC", 0.2, "Power cap integral gain [pu f / pu P / s]"),
       ("KPC", 0.01, "Power cap proportional gain"), ("FCAP", 0.12, "Power cap frequency range [pu] (6 Hz)"), ("TV", 0.002, "Voltage filter of the virtual admittance [s]")]
SIG = [("VD", "VD"), ("VQ", "VQ"), ("IDF", "IDF"), ("IQF", "IQF"), ("THP", "THETA"), ("IDR", "IDREF"), ("IQR", "IQREF"), ("PAV", "Pref"), ("TRP", "TRIP")]   # S36 sec 41: reads the ORIGINAL signals
OUT = [("THO", "GFTH"), ("IDO", "GFID"), ("IQO", "GFIQ"), ("GFO", "GF_DF"), ("GPO", "GF_PU"), ("GEO", "GF_E"), ("GKO", "GF_K"), ("RLO", "GFREL")]
CODE = r"""#STORAGE REAL:10
#LOCAL REAL DL_,DW_,QF_,CN_,CP_,E0_,PH_,Q0_,VRF_,VIF_
#LOCAL REAL VR_,VI_,IR_,II_,ER_,EI_,EM_,ZZ_,UR_,UI_,AM_,KK_
#LOCAL REAL PU_,QM_,PS_,XX_,VM_
      DL_ = STORF(NSTORF)
      DW_ = STORF(NSTORF+1)
      QF_ = STORF(NSTORF+2)
      CN_ = STORF(NSTORF+3)
      CP_ = STORF(NSTORF+4)
      E0_ = STORF(NSTORF+5)
      PH_ = STORF(NSTORF+6)
      Q0_ = STORF(NSTORF+7)
      VRF_ = STORF(NSTORF+8)
      VIF_ = STORF(NSTORF+9)
      VRF_ = VRF_ + DELT/$TV*($VD - VRF_)
      VIF_ = VIF_ + DELT/$TV*(-$VQ - VIF_)
      VR_ = VRF_
      VI_ = VIF_
      QM_ = VR_*$IQF + VI_*$IDF
      VM_ = SQRT(VR_*VR_ + VI_*VI_)
      IF ($GFon .LT. 0.5 .OR. TIME .LT. $Tgfm) THEN
        $THO = $THP
        $IDO = $IDR
        $IQO = $IQR
        $GFO = 0.0
        $RLO = 0.0
        $GPO = VR_*$IDR - VI_*$IQR
        $GKO = 1.0
        IR_ = $IDR
        II_ = -$IQR
        ER_ = VR_ + $Rv*IR_ - $Xv*II_
        EI_ = VI_ + $Rv*II_ + $Xv*IR_
        E0_ = E0_ + DELT/$TQ*(SQRT(ER_*ER_ + EI_*EI_) - E0_)
        PH_ = PH_ + DELT/$TQ*(ATAN2(EI_, ER_) - PH_)
        $GEO = E0_
        QF_ = QF_ + DELT/$TQ*(QM_ - QF_)
        Q0_ = QF_
        DL_ = $THP
        DW_ = 0.0
        CN_ = 0.0
        CP_ = 0.0
      ELSE
        IF ($TRP .LT. 0.5) THEN
          QF_ = QF_ + DELT/$TQ*(QM_ - QF_)
        ENDIF
        EM_ = E0_ + $NQ*(Q0_ - QF_)
        ER_ = EM_*COS(PH_)
        EI_ = EM_*SIN(PH_)
        ZZ_ = $Rv*$Rv + $Xv*$Xv
        UR_ = ((ER_-VR_)*$Rv + (EI_-VI_)*$Xv)/ZZ_
        UI_ = ((EI_-VI_)*$Rv - (ER_-VR_)*$Xv)/ZZ_
        PU_ = VR_*UR_ + VI_*UI_
        PS_ = $PAV*MIN(1.0, VM_/0.9)
        IF ($TRP .LT. 0.5) THEN
          DW_ = DW_ + DELT/$TW*($MP*(PS_ - PU_) - DW_)
          XX_ = PU_ - $PAV
          IF (XX_ .GT. 0.0 .OR. CN_ .LT. 0.0) CN_ = CN_ - DELT*$KIC*XX_
          CN_ = MIN(0.0, MAX(-$FCAP, CN_))
          IF (PU_ .LT. 0.0 .OR. CP_ .GT. 0.0) CP_ = CP_ - DELT*$KIC*PU_
          CP_ = MAX(0.0, MIN($FCAP, CP_))
          DL_ = DL_ + DELT*TWO_PI*50.0*(1.0 + DW_ + CN_ + CP_
     &        - $KPC*MAX(0.0, XX_) + $KPC*MAX(0.0, -PU_))
          DL_ = MOD(DL_, TWO_PI)
          IF (DL_ .LT. 0.0) DL_ = DL_ + TWO_PI
        ENDIF
        AM_ = SQRT(UR_*UR_ + UI_*UI_)
        KK_ = 1.0
        IF (AM_ .GT. $Igfm) KK_ = $Igfm/AM_
        $THO = DL_
        $IDO = KK_*UR_
        $IQO = -KK_*UI_
        $GFO = DW_ + CN_ + CP_
        $RLO = 1.0
        $GPO = PU_
        $GEO = EM_
        $GKO = KK_
      ENDIF
      STORF(NSTORF) = DL_
      STORF(NSTORF+1) = DW_
      STORF(NSTORF+2) = QF_
      STORF(NSTORF+3) = CN_
      STORF(NSTORF+4) = CP_
      STORF(NSTORF+5) = E0_
      STORF(NSTORF+6) = PH_
      STORF(NSTORF+7) = Q0_
      STORF(NSTORF+8) = VRF_
      STORF(NSTORF+9) = VIF_
      NSTORF = NSTORF + 10"""
LIB = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot()
rp = [d for d in defs if d.get("name") == "RES_Plant"][0]
for old in [d for d in defs if d.get("name") in ("RES_GFM", "gfmctl", "sumgfm")]: defs.remove(old)
# ---- gfmctl definition
d = copy.deepcopy([x for x in LIB.iter("Definition") if x.get("name") == "mult"][0]); d.set("name", "gfmctl"); d.set("id", "1200000930"); d.set("crc", "0"); d.set("group", "")
cat = d.find("form/category")
for p in list(cat):
    if p.tag == "parameter": cat.remove(p)
def par(n, ct, val, desc):
    return ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append"'
                         + (' intent="Input" dim="1"' if ct == "Variable" else "") + f' animate="false"><value>{val}</value><cond type="Enable">true</cond><help /></parameter>')
for n, v, ds in PRM: cat.append(par(n, "Constant", v, ds))
for n, s in SIG: cat.append(par(n, "Variable", 0.0, f"signal {s}"))
sc = d.find("script")
for s in list(sc): sc.remove(s)
ET.SubElement(sc, "segment", name="Fortran", id="930000001", classid="CoreSegment").text = CODE
g = d.find("graphics")
for p in list(g.findall("Port")): g.remove(p)
for i, (n, _) in enumerate(OUT):
    pt = ET.SubElement(g, "Port", id=str(930000100 + i), classid="Port", x="36", y=str(-36 + 36 * i)); pl = ET.SubElement(pt, "paramlist")
    for k, v in (("name", n), ("internal", "false"), ("cond", "true"), ("mode", "2"), ("datatype", "3"), ("electype", "0"), ("dim", "1")): ET.SubElement(pl, "param", name=k, value=v)
defs.append(d)
# ---- RES_GFM
g2 = copy.deepcopy(rp); g2.set("name", "RES_GFM"); g2.set("id", "1200000931"); g2.set("crc", "0")
sch = g2.find("schematic"); xy = lambda u: (int(u.get("x")), int(u.get("y")))
lab = lambda n, p: [u for u in sch.findall("User") if u.get("defn") == "master:datalabel" and pv(u)["Name"].get("value") == n and xy(u) == p]
# S36 sec 41 (paper session + claude-main): no label renames. Before release every original block runs in its original place and order
# (bit-identical to RES_Plant); the PLL and the two final reference sums are copies that take the grid-forming values only once GFREL = 1.
# S36 sec 42 (paper session proposal): the copies read the module signals GFREL/GFTH/GFID/GFIQ by literal name, not through $ parameters,
# so PSCAD sees no dependency on gfmctl, keeps the original block order and loads the previous step's value from STOF.
def override(defname, newname, newid, anchor_ok, extra_params, code):
    for d in [d for d in defs if d.get("name") == newname]: defs.remove(d)    # always refresh
    if True:
        d_ = copy.deepcopy([x for x in LIB.iter("Definition") if x.get("name") == defname][0]); d_.set("name", newname); d_.set("id", newid); d_.set("crc", "0"); d_.set("group", "")
        for n_, ds_ in extra_params: d_.find("form/category").append(par(n_, "Variable", 0.0, ds_))
        sg_ = [x for x in d_.iter("segment") if x.get("name") == "Fortran"][0]; t_ = sg_.text
        if not anchor_ok(t_): sys.exit(f"master:{defname} script not as expected")
        sg_.text = code(t_); defs.append(d_)
override("tvekta", "tvektag", "1200000932", lambda t: t.count(" #IF PMode==1\n      $Theta = $Theta*BY180_PI\n #ENDIF\n#ELSE") == 1, [],
         lambda t: t.replace(" #IF PMode==1\n      $Theta = $Theta*BY180_PI\n #ENDIF\n#ELSE", " #IF PMode==1\n      $Theta = $Theta*BY180_PI\n #ENDIF\n      IF (GFREL .GT. 0.5) $Theta = GFTH\n#ELSE"))
for nm_, id_, gi_ in (("sumgfmd", "1200000933", "GFID"), ("sumgfmq", "1200000934", "GFIQ")):
    override("sumjct", nm_, id_, lambda t: t.rstrip().endswith("#ENDIF") and t.count("#IF DPath<10") == 1, [],
             lambda t, g=gi_: t.rstrip()[:-len("#ENDIF")] + f"      IF (GFREL .GT. 0.5) $OUT = {g}\n#ENDIF")
pll = [u for u in sch.findall("User") if u.get("defn") == "master:tvekta"]
if len(pll) != 1: sys.exit(f"{len(pll)} PLLs in RES_Plant")
pll[0].set("defn", "v2:tvektag"); pll[0].set("name", "v2:tvektag")
for (x_, y_), gi in (((1116, 5040), "GFID"), ((1116, 5256), "GFIQ")):        # the sums whose outputs are IDREF / IQREF (labels at x + 36)
    sj = [u for u in sch.findall("User") if u.get("defn") == "master:sumjct" and xy(u) == (x_, y_)]
    if len(sj) != 1 or not lab("IDREF" if gi == "GFID" else "IQREF", (x_ + 36, y_)): sys.exit(f"reference sum at {x_},{y_} not found")
    nm_ = "v2:sumgfmd" if gi == "GFID" else "v2:sumgfmq"; sj[0].set("defn", nm_); sj[0].set("name", nm_)
cat2 = g2.find("form/category")
for n, v, ds in PRM: cat2.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{ds} (RES_GFM)" content_type="Constant" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append" animate="false"><value>{v}</value><cond type="Enable">true</cond><help /></parameter>'))
X0, Y0 = 1908, 216
occ = [xy(u) for u in sch.findall("User")]
assert not [p for p in occ if X0 - 80 <= p[0] <= X0 + 120 and Y0 - 80 <= p[1] <= Y0 + 260], "gfmctl place not free"
u = ET.SubElement(sch, "User", classid="UserCmp", id="930000200", name="v2:gfmctl", defn="v2:gfmctl", x=str(X0), y=str(Y0), w="40", h="40", z="-1", orient="0", link="-1", disable="false")
pl = ET.SubElement(u, "paramlist", name="", link="-1", crc="0")
for n, _, _ in PRM: ET.SubElement(pl, "param", name=n, value=n)
for n, s in SIG: ET.SubElement(pl, "param", name=n, value=s)
DL = dict(animate="0", display="0", datatype="2", index="1", Unit="", ivalue1="0", rvalue1="0", rvalue2="0", showani="0")
for i, (_, s) in enumerate(OUT):
    v = ET.SubElement(sch, "User", classid="UserCmp", id=str(930000210 + i), name="", defn="master:datalabel", x=str(X0 + 36), y=str(Y0 - 36 + 36 * i), w="20", h="23", z="1", orient="0", link="-1", disable="false")
    q = ET.SubElement(v, "paramlist", link="-1", name="", crc="0")
    for k, val in dict(Name=s, **DL).items(): ET.SubElement(q, "param", name=k, value=val)
imp = [u for u in sch.findall("User") if u.get("defn") == "master:import"][0]
for i, (n, _, _) in enumerate(PRM):                                          # publish each new parameter inside the canvas (P8 rule 2)
    x, y = 2088, 108 + 54 * i
    assert not [p for p in occ if abs(p[0] - x) < 60 and abs(p[1] - y) < 30], f"import place {x},{y} not free"
    v = copy.deepcopy(imp); v.set("id", str(930000300 + i)); v.set("x", str(x)); v.set("y", str(y)); pv(v)["Name"].set("value", n); sch.append(v)
pg = [u for u in sch.findall("User") if u.get("defn") == "master:pgb"][0]
for i, (_, s_) in enumerate(OUT[3:7] + [(None, "THETA")]):                     # record the internal signals (and the grid-forming angle THETA): label - wire - pgb
    x, y = X0 + 436, Y0 + 72 + 36 * i
    v = copy.deepcopy([w for w in sch.findall("User") if w.get("defn") == "master:datalabel"][0]); v.set("id", str(930000400 + i)); v.set("x", str(x)); v.set("y", str(y)); pv(v)["Name"].set("value", s_); sch.append(v)
    w = ET.SubElement(sch, "Wire", classid="WireOrthogonal", id=str(930000410 + i), name="", x=str(x), y=str(y), w="82", h="10", orient="0", disable="false")
    ET.SubElement(w, "vertex", x="0", y="0"); ET.SubElement(w, "vertex", x="72", y="0")
    v = copy.deepcopy(pg); v.set("id", str(930000420 + i)); v.set("x", str(x + 72)); v.set("y", str(y)); q = pv(v); q["Name"].set("value", "THETA_GFM" if s_ == "THETA" else s_)
    for k, val in (("UseSignalName", "0"), ("Display", "0"), ("enab", "1")):
        if k in q: q[k].set("value", val)
    sch.append(v)
defs.append(g2)
open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print(f"RES_GFM and gfmctl added to {a.pscx}")
