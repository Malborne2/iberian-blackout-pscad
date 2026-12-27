r"""Spanish grid code voltage control for RES_Plant (S36 sec 139; SOURCES.md sec 25; paper session 2026-12-27): first-order lag and reactive limit on
the droop output. Used only on the case it is applied to.

usage: python iberia_eq\pscad\patch_qlag.py --pscx <case>\v2.pscx [--sbase 3988.89,1536.67 --tqv 0.43 --qlim 0.30]
The Qmode-1 gain block (IQDROOP = Kqv (Vset - VDF)) becomes v2:qdroop, a copy of master:gain. RES_Plant gets the Constant parameters Tqv [s] and
Qlim [pu], 0 on every plant unless named in --sbase. With Tqv = 0 and Qlim = 0:  OUT = G * IN, as before. Otherwise, before Tp1 (the switch time)
the lag state follows the constant-power-factor reference IQREF_FF, so there is no step at the switch; from Tp1 the droop output is limited to
+-Qlim and then lagged with Tqv (the limit is ahead of the lag, so the state cannot wind up). Adds one storage value per plant: old snapshots of a
patched case's base cannot be assumed to load.
"""
import argparse, copy, sys
import xml.etree.ElementTree as ET

CODE = """#IF DPath<10
!  $COM
#STORAGE REAL:1
#LOCAL REAL RVQ
      RVQ = $G * $IN
      IF ($TQL .GT. 0.0 .OR. $QL .GT. 0.0) THEN
        IF (TIME .LT. $TS) THEN
          STORF(NSTORF) = $X0
        ELSE
          IF ($QL .GT. 0.0) RVQ = MAX(-$QL, MIN($QL, RVQ))
          IF ($TQL .GT. 0.0) THEN
            STORF(NSTORF) = STORF(NSTORF) + (RVQ - STORF(NSTORF))*(1.0 - EXP(-DELT/$TQL))
          ELSE
            STORF(NSTORF) = RVQ
          ENDIF
        ENDIF
        RVQ = STORF(NSTORF)
      ENDIF
      NSTORF = NSTORF + 1
      $OUT = RVQ
#ENDIF"""


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--sbase", default="")
    ap.add_argument("--tqv", type=float, default=0.0); ap.add_argument("--qlim", type=float, default=0.0); a = ap.parse_args()
    root = ET.parse(a.pscx).getroot(); defs = root.find("definitions"); pv = lambda u: {q.get("name"): q for q in u.iter("param")}
    rp = [d for d in defs if d.get("name") == "RES_Plant"][0]; sch = rp.find("schematic")
    if [d for d in defs if d.get("name") == "qdroop"]: sys.exit("already patched")
    G = [u for u in sch.findall("User") if u.get("defn") == "master:gain" and pv(u)["G"].get("value") == "Kqv"]
    if len(G) != 1: sys.exit(f"the Kqv gain block was found {len(G)} times")
    lib = ET.parse(r"C:\Program Files (x86)\PSCAD\5.1.0\master.pslx").getroot(); d = copy.deepcopy([x for x in lib.iter("Definition") if x.get("name") == "gain"][0])
    d.set("name", "qdroop"); d.set("id", "1200000930"); d.set("crc", "0"); d.set("group", ""); cat = d.find("form/category")
    for n, desc, ct in (("TQL", "Lag time constant [s], 0 = none", "Constant"), ("QL", "Output limit [pu], 0 = none", "Constant"), ("TS", "Switch time [s]", "Constant"), ("X0", "Value before the switch (signal)", "Variable")):
        cat.append(ET.fromstring(f'<parameter type="Real" name="{n}" desc="{desc}" content_type="{ct}" min="-1E+308" max="1E+308" unit="" group="" helpmode="Append"'
                                 + (' intent="Input" dim="1"' if ct == "Variable" else "") + ' animate="false"><value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
    s = [x for x in d.iter("segment") if x.get("name") == "Fortran"][0]; s.text = CODE
    defs.append(d)
    u = G[0]; u.set("defn", "v2:qdroop"); u.set("name", "v2:qdroop"); pl = u.find("paramlist"); q = pv(u)
    for k, v in (("TQL", "Tqv"), ("QL", "Qlim"), ("TS", "Tp1"), ("X0", "IQREF_FF")):
        (q[k].set("value", v) if k in q else ET.SubElement(pl, "param", name=k, value=v))
    form = rp.find("form/category"); imps = [w for w in sch.findall("User") if w.get("defn") == "master:import"]
    for name, desc, y, nid in (("Tqv", "Voltage-control lag [s], 0 = none (patch_qlag)", 360, "1200000931"), ("Qlim", "Voltage-control limit [pu], 0 = none (patch_qlag)", 432, "1200000932")):
        form.append(ET.fromstring(f'<parameter type="Real" name="{name}" desc="{desc}" content_type="Constant" min="0" max="1000" unit="" group="" helpmode="Append" animate="false">'
                                  '<value>0.0</value><cond type="Enable">true</cond><help /></parameter>'))
        if [w for w in sch.findall("User") if abs(int(w.get("x")) - 2232) < 80 and abs(int(w.get("y")) - y) < 40]: sys.exit(f"place for the {name} import not free")
        v = copy.deepcopy(imps[0]); v.set("id", nid); v.set("x", "2232"); v.set("y", str(y)); pv(v)["Name"].set("value", name); sch.append(v)
    want = [float(x) for x in a.sbase.split(",") if x]; hit = 0; n = 0
    for w in root.iter("User"):
        if w.get("defn", "").endswith(":RES_Plant"):
            q = pv(w); on = any(abs(float(q["Sbase"].get("value")) - x) < 1e-6 for x in want); hit += on; n += 1
            for k, v in (("Tqv", a.tqv), ("Qlim", a.qlim)):
                val = f"{v if on else 0.0:g}"
                (q[k].set("value", val) if k in q else ET.SubElement(w.find("paramlist"), "param", name=k, value=val))
    if hit != len(want): sys.exit(f"--sbase named {len(want)} plants, found {hit}")
    open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode"))
    print(f"droop lag/limit: Tqv {a.tqv:g} s, Qlim {a.qlim:g} pu on {hit} of {n} RES_Plant instances; written {a.pscx}")


if __name__ == "__main__": main()
