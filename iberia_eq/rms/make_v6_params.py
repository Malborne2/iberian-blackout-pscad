r"""v6 excitation design from data (S31 sec 24): which units have a PSS and how fast their AVR is, from the report.

usage: python iberia_eq\rms\make_v6_params.py --name v6a [--ka 80|400] [--nuc slow|ac1c] [--kpss 20] [--t1 0.391] [--t2 0.02]
                                              [--kpss-pt 20] [--kpump -10] [--kma 40] [--groups g=Kpss:T1:T2 ...]
Writes iberia_eq/rms/<name>_params.json = v5_params.json (RES, loads, CE) with unit_params replaced by:

  unit                     AVR                                   PSS            source
  G6 SW CCGT, G7 E CCGT    AC1C (KA --ka, TA 0.02, KF 0.03 TF 1) yes            [FR] Table 2-5 (CCGT: PSS2A/2B/3B, IEEEST)
  G8 PT conventional       AC1C                                  yes (--kpss-pt)[FR] Table 2-6 (PT thermal, large hydro)
  M3-M7 PT pumps           AC1C                                  yes (--kpump)  [FR] Table 2-6 (active in pumping)
  G4 N thermal (coal)      AC1C or --nonpss slow (KA 10, TA 1)   no             [FR] Table 2-5 (coal: no)
  G5 N hydro               AC1C                                  no             [FR] Table 2-5 (hydro: no)
  M1, M2 ES pumps          AC1C                                  no             [inf]: [FR] T2-5 one 5-unit ES pump plant has a PSS
  G1-G3 nuclear            --nuc slow: KA 10, TA 1.0 (S31 sec 7) no             [FR] Table 2-5, p.270 (nuclear: no)
                           --nuc ac1c: as the others
  E1-E3 embedded           slow (pf control): KA 10, TA 1.0      no             V2_BUS_UNIT_LIST sec 2 (embedded: no voltage
                                                                                control, fixed power factor)
  Morocco                  AC1C                                  yes (--kma)    [fit] (no data; Morocco mode, S31 sec 3)
  CE-West / CE-East        v5 values (Tgov / Kgov, Xq1 / Tq01)                  S31 sec 11
AC1C: --ka 80 = the v2-v5 value (S30 sec 18, a jitter fix, no data); --ka 400 = IEEE Std 421.5-2016 AC1C sample data
(KA 400, TA 0.02, KF 0.03, TF 1.0; the PSCAD excac_2016_2 default). --groups overrides the PSS of a group:
ccgt (G6, G7), pt (G8), ma (Morocco), ptp (M3-M7), e.g. ccgt=30:0.3:0.03.
"""
import argparse, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True)
ap.add_argument("--ka", type=float, default=80.0); ap.add_argument("--nuc", choices=("slow", "ac1c"), default="slow")
ap.add_argument("--nonpss", choices=("ac1c", "slow"), default="ac1c")   # G4, G5, M1, M2: AC1C as the PSS units, or slow (KA 10, TA 1; S31 sec 26)
ap.add_argument("--kpss", type=float, default=20.0); ap.add_argument("--t1", type=float, default=0.391); ap.add_argument("--t2", type=float, default=0.02)
ap.add_argument("--kpss-pt", type=float, default=20.0); ap.add_argument("--kpump", type=float, default=-10.0); ap.add_argument("--kma", type=float, default=40.0)
ap.add_argument("--groups", nargs="*", default=[])
ap.add_argument("--uset", nargs="*", default=[])        # per-unit extras "unit=key=value" applied last (S31 sec 27)
a = ap.parse_args()
P = json.load(open(os.path.join(HERE, "v5_params.json"), encoding="utf-8"))
GR = dict(ccgt=["G6 SW CCGT", "G7 E CCGT"], pt=["G8 PT conventional"], ma=["Morocco"], ptp=[f"M{i}" for i in range(3, 8)])
pss = lambda k, t1, t2: dict(Kpss=k, T1=t1, T2=t2, T3=t1, T4=t2)
AC = dict(KA=a.ka, TA=0.02, KF=0.03, TF=1.0); SLOW = dict(KA=10.0, TA=1.0, Kpss=0.0)
U = {}
for u in GR["ccgt"]: U[u] = {**AC, **pss(a.kpss, a.t1, a.t2)}
U["G8 PT conventional"] = {**AC, **pss(a.kpss_pt, a.t1, a.t2)}
for u in GR["ptp"]: U[u] = {**AC, **pss(a.kpump, a.t1, a.t2)}
for u in ("G4 N thermal", "G5 N hydro", "M1", "M2"): U[u] = {**AC, "Kpss": 0.0} if a.nonpss == "ac1c" else dict(SLOW, KF=0.03, TF=1.0)
for u in ("G1 Almaraz II", "G2 Cat nuclear A", "G3 Cat nuclear B"): U[u] = dict(SLOW) if a.nuc == "slow" else {**AC, "Kpss": 0.0}
for u in ("E1 N embedded NW", "E1 N embedded N", "E1 N embedded CYL", "E2 SW embedded SCE", "E2 SW embedded BAD",
          "E2 SW embedded WAN", "E3 E embedded VAL", "E3 E embedded CAT"): U[u] = dict(SLOW, KF=0.03, TF=1.0)
U["Morocco"] = {**AC, **pss(a.kma, 0.262, 0.02)}
for g in a.groups:
    nm, v = g.split("="); k, t1, t2 = (float(x) for x in v.split(":"))
    for u in GR[nm]: U[u].update(pss(k, t1, t2))
for nkv in a.uset:
    nm, k, v = nkv.split("="); U.setdefault(nm, {})[k] = float(v)
U["CE-West"] = P["unit_params"]["CE-West"]; U["CE-East"] = P["unit_params"]["CE-East"]
P["unit_params"] = U
P["_doc"] = f"DERIVED by make_v6_params.py {vars(a)} from v5_params.json (S31 sec 24): excitation set from [FR] Tables 2-5/2-6 and V2 list sec 2. Regenerate, do not edit."
P.pop("_unit_params_src", None)
json.dump(P, open(os.path.join(HERE, f"{a.name}_params.json"), "w", encoding="utf-8"), indent=1)
print(f"wrote {a.name}_params.json: {len(U)} unit entries; KA {a.ka}, nuclear {a.nuc}")
