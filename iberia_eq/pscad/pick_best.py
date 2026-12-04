r"""Pick the best-scoring run so far (night_s116.csv) and write the next wave's spec around it (S31 sec 116).

usage: python iberia_eq\pscad\pick_best.py --wave r1|r2|x [--csv night_s116.csv] [--prefix v18g2c_]
Best = lowest score (night_summary.py) among the rows whose name starts with --prefix (v18g2 stage-C runs).
Waves (stage values only: snap_gate passes them; written to stagec_v18g2_<wave>.txt or, for x, stagec_v20xg2_c.txt):
  r1: stage 3 around the best: Tt3 0.7 / 1.5 s; share3 -0.10 / +0.10 (taken from / given to the parked stage-1 share)
  r2: stage 2 around the best: Tt2 -0.15 / +0.15 s; dV2 -1 / +1 kV
  x : the corridor x0.5 base (v20xg2): the best, the best with G2 / G3 Kiq toggled (0 <-> as built), e3c, best Tt2 -0.3 / +0.3 s
"""
import argparse, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--wave", required=True, choices=("r1", "r2", "x")); ap.add_argument("--csv", default=os.path.join(HERE, "night_s116.csv"))
ap.add_argument("--prefix", default="v18g2c_"); A = ap.parse_args()
rows = [r for r in csv.DictReader(open(A.csv, encoding="utf-8")) if r["name"].startswith(A.prefix) and r["spec"] != "?"]
rows.sort(key=lambda r: float(r["score"])); best = rows[0]
print(f"best of {len(rows)}: {best['name']} score {best['score']} ({best['spec']})")
P = dict(x.split("=", 1) for x in best["spec"].split())
d1, s1, t1 = (float(v) for v in P["agg1"].split(":")); d2, s2, t2 = (float(v) for v in P["agg2"].split(":")); d3, t3 = (float(v) for v in P["agg3"].split(":"))
kiq = P.get("kiq")
def line(nm, s1_=s1, d2_=d2, s2_=s2, t2_=t2, d3_=d3, t3_=t3, kiq_=kiq):
    s1_ = max(0.0, s1_)
    return f"{nm} | agg1={d1:g}:{s1_:.4f}:{t1:g} agg2={d2_:.2f}:{s2_:.4f}:{t2_:.3g} agg3={d3_:.2f}:{t3_:.3g}" + (f" kiq={kiq_}" if kiq_ else "")
hdr = f"# S31 sec 116 wave {A.wave}, written by pick_best.py around {best['name']} (score {best['score']}): {best['spec']}\n"
if A.wave == "r1":
    L = [line("v18g2c_r1a", t3_=0.7), line("v18g2c_r1b", t3_=1.5), line("v18g2c_r1c", s1_=s1 + 0.10), line("v18g2c_r1d", s1_=s1 - 0.10)]
    out = "stagec_v18g2_r1.txt"
elif A.wave == "r2":
    L = [line("v18g2c_r2a", t2_=max(0.2, t2 - 0.15)), line("v18g2c_r2b", t2_=t2 + 0.15), line("v18g2c_r2c", d2_=d2 - 1), line("v18g2c_r2d", d2_=d2 + 1)]
    out = "stagec_v18g2_r2.txt"
else:
    L = [line("v20xg2c_b"), line("v20xg2c_bk", kiq_=None if kiq else "1045,1692:0"),
         "v20xg2c_e3c | agg1=200:0.2000:2.947 agg2=24.00:0.5500:1.000 agg3=23.68:1.000",
         line("v20xg2c_bt1", t2_=max(0.2, t2 - 0.3)), line("v20xg2c_bt2", t2_=t2 + 0.3)]
    if best["name"] == "v18g2c_e3c": L = [x for x in L if not x.startswith("v20xg2c_e3c")]     # same values as v20xg2c_b
    out = "stagec_v20xg2_c.txt"
open(os.path.join(HERE, out), "w", encoding="utf-8").write(hdr + "\n".join(L) + "\n"); print(f"written {out}:\n" + "\n".join(L))
