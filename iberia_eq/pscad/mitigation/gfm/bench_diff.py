"""Bit-identity check of two bench runs (S36 sec 42): every channel the two runs share is compared sample by sample.
Prints the number of shared channels, the largest absolute difference with its channel, and the first time any channel differs.
Usage: python bench_diff.py <bench case dir or run record dir A> <... B>   (legacy .out files, read with legacy_out.load)
Channel paths differ only in the module name (RES_Plant vs RES_GFM), so the module part is dropped before matching."""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from legacy_out import load

def chans(d):                                                            # bench case dir, or a run record dir (v2_runs/<rec>, prefix v2) -> {channel without module name: (t, y)}
    t, c = load(os.path.join(d, "gfmb.gf81_x86"), "gfmb") if os.path.isdir(os.path.join(d, "gfmb.gf81_x86")) else load(d, "v2")
    return {re.sub(r"RES_(Plant|GFM)(\[\d+\])?", "MOD", k): (np.asarray(t), np.asarray(v)) for k, v in c.items()}

A, B = chans(sys.argv[1]), chans(sys.argv[2]); keys = sorted(set(A) & set(B))
mx, mk, t0, tk = 0.0, "", None, ""
for k in keys:
    (ta, a), (tb, b) = A[k], B[k]; n = min(len(a), len(b)); d = np.abs(a[:n] - b[:n])
    if d.max() > mx: mx, mk = float(d.max()), k
    nz = np.nonzero(d)[0]
    if len(nz) and (t0 is None or ta[nz[0]] < t0): t0, tk = float(ta[nz[0]]), k
print(f"shared channels {len(keys)} (only A {len(set(A) - set(B))}, only B {len(set(B) - set(A))})")
print(f"max |diff| {mx:.6g} at {mk}")
print("BIT-IDENTICAL" if mx == 0 else f"first difference t = {t0:.6f} s at {tk}")
