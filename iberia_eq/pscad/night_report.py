r"""Morning summary of the S31 sec 116 overnight batch: ranked table from night_s116.csv and report overlays of the best
v18g2 run and the best corridor-x0.5 (v20xg2) run.

usage: python iberia_eq\pscad\night_report.py [--csv night_s116.csv]   -> night_s116_report.txt, figs/overlay_<run>.png
"""
import argparse, csv, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--csv", default=os.path.join(HERE, "night_s116.csv")); A = ap.parse_args()
rows = sorted(csv.DictReader(open(A.csv, encoding="utf-8")), key=lambda r: float(r["score"]))
cols = ["name", "score", "f495", "f490", "f480", "BRKFR", "BRKM3", "rocof_80_803", "rocof_803_806", "dcat815", "dcat82", "dcat83", "spec"]
out = ["report: f < 49.5 / 49 / 48 at 80.18 / 80.60 / 82.04, France 81.40, Morocco 80.47; La Cereal -1 Hz/s at 80.56", " | ".join(cols)]
out += [" | ".join(str(r.get(c, "")) for c in cols) for r in rows]
open(os.path.join(HERE, "night_s116_report.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n"); print("\n".join(out))
for pfx, base in (("v18g2c_", "v18g2b"), ("v20xg2c_", "v20xg2b")):
    b = [r for r in rows if r["name"].startswith(pfx) and float(r["score"]) < 99]
    if b:
        subprocess.run([sys.executable, os.path.join(HERE, "report_overlay.py"), b[0]["run"], "--tw", "1", "--xlim", "76", "84.5", "--prefix", base])
        print(f"best {pfx}: {b[0]['run']} -> figs/overlay_{b[0]['run']}.png")
