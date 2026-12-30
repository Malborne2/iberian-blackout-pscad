r"""Part II v2 spec lines with the base as one parameter (paper PART2_PLAN_V2.md, 2026-12-30). Writes; launches nothing.
usage: python mitigation/part2v2/p2_measures.py --base v102ge2 --c-line stagec_night_ge2C.txt --k v102k
  C: stage C from the base's r 76 snapshot (p2_spec.py line + the measure).   K: stage K from r 0 (the base's K line + the measure), then G and C.
Measures that need a cold stage A or a G stage of their own are listed in COLD / GSTAGE and not written yet."""
import argparse, os, sys
H = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, H); import p2_spec
ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--c-line", required=True); ap.add_argument("--k", required=True); a = ap.parse_args()
B = a.base; S = B.replace("ge2", "").replace("ge", "")          # v102ge2 -> v102
C = {"P5c": dict(tmin="5"), "P6a": "patch_hvdc_q.py:--mvar=1200,--pre=%sb" % B, "P6b": "patch_hvdc_p.py:--mw=1000", "C1": "patch_no_shed.py:--on=1", "C2": "patch_perfect_shed.py:--on=1"}
K = {"P8": dict(pat="patch_pvm.py:--share=1.0"), "P10": dict(pat="patch_auto_shunt.py:--mvar=1200,--pre=,--v1=0.90,--v2=0.91,--ramp=12.5:16.5"),
     "P4e": dict(pat="patch_statcom.py:--layout=CAR:150+CYL:150+SCE:300,--v1-from=%sb1,--width=8" % a.k),
     "P4": {},                                                  # own chain: condensers in stage A
     "P7": {},                                                  # own chain: H +20 % by --set in stage A
     "GFM": dict(res="3988.89:GFon=1/Tgfm=13/TV=0.004;1536.67:GFon=1/Tgfm=13/TV=0.004"),     # v78gkS24; chain with --gfm-both
     "GFM34": dict(res="2978.89:GFon=1/Tgfm=13/TV=0.004;2015.56:GFon=1/Tgfm=13/TV=0.004;1784.44:GFon=1/Tgfm=13/TV=0.004;998.89:GFon=1/Tgfm=13/TV=0.004"),
     "P3F": dict(sync=next(x for x in open(os.path.join(TOOLS, "stagec_s36p3F.txt"), encoding="utf-8").read().split() if x.startswith("sync="))[5:])}
GSTAGE = {"P2r": "one reactor at Granada from r 55.5", "P5": "all overvoltage thresholds at least 1.125 pu from r 55"}
COLD = {"P1": "RES voltage control: Vset per plant from the chain record"}
V112 = B.startswith("v112")                                     # base carries patch_pv2 and patch_delay_shunt
if V112:
    for d in (1, 3): C[f"P2s{d}"] = "patch_delay_apply.py:--mvar=1500,--delay=%d,--south,--pre=%skgb" % (d, S)
    C["P8"] = "patch_pv2.py:--mw=0"; K.pop("P8")
else: COLD.update({"P2s1": "delay timers: shared chain from r 0", "P2s3": "same chain as P2s1"})
assert len(C) + len(K) + len(GSTAGE) + len(COLD) == 18, (len(C), len(K), len(GSTAGE), len(COLD))
srcC = os.path.join(TOOLS, a.c_line); base_pat = dict(x.split("=", 1) for x in next(l for l in open(srcC, encoding="utf-8") if "|" in l).split("|", 1)[1].split())["pat"]
def patch_ramp0(p): import re; return ";".join(re.sub(r"--mw=\d+", "--mw=0", x) for x in p.split(";") if not x.startswith("patch_unscale.py"))
for code, m in C.items():
    extra = m if isinstance(m, dict) else dict(pat=patch_ramp0(base_pat) + ";" + m)
    print(code, "C", p2_spec.build(B, srcC, f"{S}p2{code}", extra))
kline = next(l for f in ("stagec_v80.txt",) for l in open(os.path.join(TOOLS, f), encoding="utf-8") if l.split("|")[0].strip() == a.k)
for code, m in K.items():
    kv = dict(x.split("=", 1) for x in kline.split("|", 1)[1].split()); name = f"{S}p2{code}k"
    for key, val in m.items():
        if key in ("pat", "res") and key in kv: kv[key] += ";" + val
        else: assert key not in kv, (code, key); kv[key] = val
    out = os.path.join(H, f"stagec_{name}.txt"); open(out, "w", encoding="utf-8", newline="\n").write(name + " | " + " ".join(f"{x}={y}" for x, y in kv.items()) + "\n"); print(code, "K", out)
print("to write: G stage", list(GSTAGE), "; cold stage A", list(COLD))
