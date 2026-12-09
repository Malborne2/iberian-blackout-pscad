"""S33 sec 29 (claude-mac): RES generation lost by trips in a stage record, all trip kinds, read with the record's OWN build.

Why: report_overlay's index-free loss for staged runs counted only the named relays (T_<name>) and the group factors RF_g. The
zone aggregates (A1-A9, A7b) trip in stages (STGSH = share still in service: 1 -> 1 - share3 -> share1; stage 3 is the fast one) and their T_A* flags stay 0, so their
trips were left out and the model curve went flat at ~r 79 while the aggregates kept tripping.

agg_tripped_mw(rec, build) -> (r, MW, rows): sum over the aggregate instances of (1 - STGSH(t)) x their P just before their
first stage trip
(P = (VD ID + VQ IQ) x Sbase). Instances are matched to Sbase / names by the build's Main.f call order (channel-map trap, S33 sec 18).
"""
import os, re, numpy as np
from legacy_out import load
def instances(build):
    bf = os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work\claude-main"), build, "v2.gf81_x86")
    mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read()
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read())
    cl = [[v.strip() for v in a.split(",")] for a in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
    order = [x for _, x in sorted((int(p), x) for p, x in re.findall(r'PGB\((\d+)\)[^\n]*Path="Main.0..(RES_Plant.\d+.):TRIP"', mp))]
    return [(ch, v[2][2:], float(v[3])) for ch, v in zip(order, cl)]
def build_of(rec):
    """work folder (build) of a run, from its run.log 'work:' line"""
    for l in open(os.path.join(os.environ["PSCAD_RUNS"], rec, "run.log"), encoding="utf-8", errors="replace"):
        if l.startswith("work:"): return os.path.basename(l.split(":", 1)[1].strip().rstrip("\\/"))
def agg_tripped_mw(rec, build, t=None, c=None):
    if c is None: t, c = load(os.path.join(os.environ["PSCAD_RUNS"], rec), "v2")
    r = t - 12; tot = np.zeros_like(r); rows = []
    for ch, nm, sb in instances(build):
        sh = np.asarray(c[ch + ":STGSH"], float)
        if not nm.startswith("A") or sh.min() >= 1: continue
        p = (np.asarray(c[ch + ":VD"]) * np.asarray(c[ch + ":ID"]) + np.asarray(c[ch + ":VQ"]) * np.asarray(c[ch + ":IQ"])) * sb
        k1 = int(np.argmax(sh < 1)); p0 = p[max(0, k1 - 5)]
        tot += (1 - sh) * p0; rows.append((nm, p0, [(round(float(r[i + 1]), 2), round(float(sh[i + 1]), 2)) for i in np.flatnonzero(np.diff(sh) != 0)]))
    return r, tot, rows
if __name__ == "__main__":
    import sys; rec = sys.argv[1]; build = sys.argv[2] if len(sys.argv) > 2 else build_of(rec); r, tot, rows = agg_tripped_mw(rec, build)
    for nm, p0, ts in rows: print(f"{nm:14s} P before trip {p0:7.0f} MW  stage trips at r {ts}")
    for x in (78, 78.5, 79, 79.5, 80, 80.5, 81, 81.5, 82): print(f"r {x:5.2f}: aggregate MW tripped {np.interp(x, r, tot):7.0f}")
