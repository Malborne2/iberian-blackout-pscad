"""Channels of a running stage from its .out files (claude-main 2027-01-02)."""
import glob, re
import xml.etree.ElementTree as ET
import numpy as np
def out_channels(bf, want):
    root = ET.parse(bf + "/v2.infx").getroot(); names = []
    for a in root.iter("Analog"):
        nm = re.sub(r"^Main\(0\)[:\\]", "", a.get("name")); d = int(a.get("dim", "1")); names += [nm] if d == 1 else [f"{nm}[{k + 1}]" for k in range(d)]
    got, k = {}, 0
    for f in sorted(glob.glob(bf + "/v2_[0-9][0-9].out")):
        with open(f) as fh: fh.readline(); n = len(fh.readline().split()) - 1
        cols = {names[k + c]: c + 1 for c in range(n) if k + c < len(names) and names[k + c] in want}; k += n
        if cols:
            a = np.genfromtxt(f, skip_header=1, usecols=[0] + list(cols.values()), invalid_raise=False)
            for i, nm in enumerate(cols): got[nm] = (a[:, 0] - 12, a[:, i + 1])
    return got
