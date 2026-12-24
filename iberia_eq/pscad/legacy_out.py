r"""Read PSCAD legacy output (PlotType 1): <case>.infx channel index + <case>_NN.out files (time + up to 10 channels each).

usage (module): from legacy_out import load; t, ch = load(r"C:\PSCAD_work\lt7_base\lt7.gf81_x86", "lt7")
       ch is {name: array}, name as in the .infx without the Main(0) prefix, e.g. "VHV", "SyncUnit(0):QOUT",
       arrays expanded for dim > 1 as "<name>[k]".
usage (cli):    python iberia_eq\pscad\legacy_out.py <gf81 folder> <case>      -> prints the channel list
"""
import glob, os, re, sys
import numpy as np
import xml.etree.ElementTree as ET

# S31 sec 124: the PSCAD work root. PSCAD_WORK (env) wins; else C:\PSCAD_work if it exists (the owner's machine); else the
# repository mirror data/pscad_work (build files exported by export_records.py). Run records missing on disk are read from
# data/records/<run>.npz (export_records.py), so every analysis tool works without PSCAD. PSCAD_RECORDS_ONLY=1 forces the
# exported records (to test a setup without PSCAD).
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.environ.get("PSCAD_WORK") or (r"C:\PSCAD_work" if os.path.isdir(r"C:\PSCAD_work") else os.path.join(REPO, "data", "pscad_work"))
RECORDS = os.path.join(REPO, "data", "records")


def load(folder, case):
    if os.environ.get("PSCAD_RECORDS_ONLY") or not os.path.exists(os.path.join(folder, f"{case}.infx")):   # sec 124: exported record
        npz = os.path.join(RECORDS, os.path.basename(os.path.normpath(folder)) + ".npz")
        own = os.path.join(folder, f"{case}.npz")                     # Part II campaign: full record kept in the run folder, raw .out deleted
        if os.path.exists(own) and not os.environ.get("PSCAD_RECORDS_ONLY"): npz = own
        if os.path.exists(npz):
            d = np.load(npz, allow_pickle=False)
            D = d["data"]; return d["t"].astype(float), {n: D[k].astype(float) for k, n in enumerate(d["names"])}   # S36: unpack the array once (was once per channel)
    root = ET.parse(os.path.join(folder, f"{case}.infx")).getroot()
    names = []
    for a in root.iter("Analog"):
        nm = a.get("name"); nm = re.sub(r"^Main\(0\)[:\\]", "", nm); nm = re.sub(r"^RECORDERS(\(\d+\))?[:\\]", "", nm)   # S35 sec 24: modular case keeps its recorders in RECORDERS
        d = int(a.get("dim", "1"))
        names += [nm] if d == 1 else [f"{nm}[{k + 1}]" for k in range(d)]
    cols, t = [], None
    for f in sorted(glob.glob(os.path.join(folder, f"{case}_[0-9][0-9].out"))):
        try:
            a = np.loadtxt(f, skiprows=1, ndmin=2)
        except ValueError:                       # S30: a disk-full write left malformed rows; keep the valid prefix
            rows, w = [], None
            for ln in open(f, errors="replace").read().split("\n")[1:]:
                p = ln.split()
                if not p: continue
                if w is None: w = len(p)
                try:
                    if len(p) != w: raise ValueError
                    rows.append([float(x) for x in p])
                except ValueError:
                    break
            a = np.array(rows, ndmin=2)
            print(f"legacy_out: {os.path.basename(f)} malformed after row {len(rows)} (t = {a[-1, 0]:.4f} s); truncated")
        if t is None: t = a[:, 0]
        n = min(len(t), len(a)); t = t[:n]; cols = [c[:n] for c in cols] + [a[:n, k] for k in range(1, a.shape[1])]
    c_ = dict(zip(names, cols))
    for a_, b_ in (("PFR", "PFRB"), ("QFR", "QFRB")):            # S34c sec 116: French hub split -> AC exchange = both tie breakers
        if a_ in c_ and b_ in c_:
            n_ = min(len(c_[a_]), len(c_[b_])); c_[a_ + "_A"] = c_[a_]; c_[a_] = c_[a_][:n_] + c_[b_][:n_]
    return t, c_


if __name__ == "__main__":
    t, ch = load(sys.argv[1], sys.argv[2])
    print(f"{len(t)} samples, t {t[0]:.3f} .. {t[-1]:.3f} s; channels:", list(ch))
