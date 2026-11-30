r"""Twin against PSCAD on the cascade runs (S31 sec 50): does the twin predict PSCAD's cascade timing, voltages and import?

usage: python iberia_eq\rms\twin_cascade_cal.py [--run] [--jobs 4]
For each PSCAD cascade run that started cold with one setting (rp6k, rp6m, rp6n) plus the droop variants run from the
rp6k snapshot (rp6k_d1 / d2: droop on from 23.0 s; the twin runs them with the droop from the start, so these two
rows only bound the effect), the twin replay is run with the same settings:
  rms_replay.py C:\PSCAD_work\v6i --design v6j --t0 12 --tw 5 --ramp 500 --ramp-end 48 --dg 317 --pv-dv 7 19 --cascade
                --force3 --agg <six southern zone aggregates>:dV2:sh2:0.1 <same>:dV3:sh3:0.1 --uset <G1-G7>=Kiq=..., Kdrp=...
                --tend 36.5 --out sweep\cal_<tag>.npz      (log sweep\cal_<tag>.log)
Then the twin's first trips (relay lines), Badajoz 4a, the last named-group trip and the 49.5 Hz crossing are tabled
against PSCAD's (cascade_events.py output, Iberian machines only). Without --run, only the comparison of existing logs.
"""
import argparse, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); PS = os.path.join(HERE, "..", "pscad")
ap = argparse.ArgumentParser(); ap.add_argument("--run", action="store_true"); ap.add_argument("--jobs", type=int, default=4); a, _ = ap.parse_known_args()
UNITS = ["G1 Almaraz II", "G2 Cat nuclear A", "G3 Cat nuclear B", "G4 N thermal", "G5 N hydro", "G6 SW CCGT", "G7 E CCGT"]
ZONES = "A1_WAN,A2_BAD,A3_CAC,A4_SCE,A5_GRA,A7b_SE_R12"
# tag: (Kiq, Kdrp, dV2, sh2, dV3, sh3)   -- settings of the PSCAD runs (RUNLOG S31 sec 44-48)
CASES = {"rp6k": (0.013, 0, 30, 0.02, 46, 0.12), "rp6m": (0.011, 0, 20, 0.02, 30, 0.12), "rp6n": (0.013, 1, 20, 0.02, 30, 0.12),
         "rp6k_d1": (0.013, 1, 20, 0.02, 30, 0.12), "rp6k_d2": (0.013, 2, 20, 0.02, 30, 0.12)}
ap2 = argparse.ArgumentParser(add_help=False); ap2.add_argument("--case", nargs="*", default=[]); ap2.add_argument("--only", action="store_true")
ap2.add_argument("--extra", default="")
ap2.add_argument("--kiq-south", type=float)                     # S31 sec 53: Kiq of the South-Spain PO 7.4 units G1, G6, G7 ([FR] Fig 4-2/4-3 target)
ap2.add_argument("--kdrp-south", type=float)
ap2.add_argument("--unit-kiq", default="")
ap2.add_argument("--design", default="v6j")
ap2.add_argument("--no-force3", action="store_true")
ap2.add_argument("--uset2", nargs="*", default=[])               # S31 sec 75: extra unit settings "E2_SW_embedded_SCE=KA=20" (underscores = spaces in the name)             # S31 sec 59: Granada (event 3) by its relay only                     # S31 sec 58: twin design file (e.g. v6j_x15: X_IW 15 ohm study)                       # S31 sec 56: per-unit Kiq overrides "G1=0.2,G6=0.05" (unit name prefix)                          # extra rms_replay options, e.g. "--report-times"
b, _ = ap2.parse_known_args()                                   # --case tag:Kiq:Kdrp:dV2:sh2:dV3:sh3 (twin-only design candidates)
if b.only: CASES = {}
for s_ in b.case:
    k_, *v_ = s_.split(":"); CASES[k_] = tuple(float(x) for x in v_)
def run(tag):
    kiq, kd, d2, s2, d3, s3 = CASES[tag]
    SOUTH = ("G1 Almaraz II", "G6 SW CCGT", "G7 E CCGT")
    UK = dict(x.split("=") for x in b.unit_kiq.split(",") if x)
    def kq(u):
        for pfx, v in UK.items():
            if u.startswith(pfx + " "): return float(v)
        return b.kiq_south if (u in SOUTH and b.kiq_south) else kiq
    us = [f"{u}={k}={v:g}" for u in UNITS for k, v in (("Kiq", kq(u)),
                                                         ("Kdrp", b.kdrp_south if (u in SOUTH and b.kdrp_south is not None) else kd))]
    us = us + [x.split("=", 1)[0].replace("_", " ") + "=" + x.split("=", 1)[1] for x in b.uset2]
    cmd = [sys.executable, os.path.join(HERE, "rms_replay.py"), r"C:\PSCAD_work\v6i", "--design", b.design, "--t0", "12", "--tw", "5", "--ramp", "500",
           "--ramp-end", "48", "--dg", "317", "--pv-dv", "7", "19", "--cascade", *([] if b.no_force3 else ["--force3"]), "--agg", f"{ZONES}:{d2}:{s2}:0.1", f"{ZONES}:{d3}:{s3}:0.1",
           "--uset", *us, "--tend", "36.5", *b.extra.split(), "--out", os.path.join(HERE, "sweep", f"cal_{tag}.npz")]
    with open(os.path.join(HERE, "sweep", f"cal_{tag}.log"), "w") as f: subprocess.run(cmd, cwd=HERE, stdout=f, stderr=subprocess.STDOUT)
if a.run:
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, CASES))
GROUP = ("R2_Badajoz4a", "R3_Badajoz4b", "R4_Badajoz5b1", "R6_Sevilla", "R7_BadajozTS3", "R8_Caceres", "R9_Cadiz", "R10_Malaga", "R11_Cuenca")
def twin(tag):
    p = os.path.join(HERE, "sweep", f"cal_{tag}.log")
    if not os.path.exists(p): return None
    T = {}
    for ln in open(p, encoding="utf-8", errors="replace"):
        m = re.match(r"\s+[\d.]+ s \(r\s+([\d.]+) s\): relay (\S+)", ln)
        if m: T.setdefault(m.group(2), float(m.group(1)))
    return T
def pscad(tag):
    r = subprocess.run([sys.executable, os.path.join(PS, "cascade_events.py"), tag, "--t0", "12"], cwd=PS, capture_output=True, text=True).stdout
    T = {m.group(2): float(m.group(1)) for m in re.finditer(r"^\s+([\d.]+)\s+(R\d+_\S+)", r, re.M)}
    f = re.search(r"f < 49.5: (\S+)", r); imp = re.search(r"peak AC import before separation: (\d+)", r)
    return T, (f.group(1) if f else "-"), (imp.group(1) if imp else "-")
print("tag      | 4a twin / PSCAD | group end twin / PSCAD | Segovia twin / PSCAD | named trips twin / PSCAD | PSCAD 49.5 Hz, import")
for tag in CASES:
    tw = twin(tag); ps = pscad(tag) if os.path.isdir(os.path.join(r"C:\PSCAD_work\v2_runs", tag)) else None
    g = lambda T, k: f"{T[k]:6.2f}" if T and k in T else "     -"
    ge = lambda T: f"{max(T[k] for k in GROUP if k in T):6.2f}" if T and any(k in T for k in GROUP) else "     -"
    P = ps[0] if ps else None
    print(f"{tag:8s} | {g(tw, 'R2_Badajoz4a')} / {g(P, 'R2_Badajoz4a')} | {ge(tw)} / {ge(P)} | {g(tw, 'R5_Segovia')} / {g(P, 'R5_Segovia')} | "
          f"{len(tw) if tw else '-':>2} / {len(P) if P else '-':>2} | " + (f"{ps[1]}, {ps[2]} MW" if ps else "not run"))
print("report   |  76.46 | 79.6 (8b, 19.97) | 79.? | 11 | 80.18, 4609 MW")
