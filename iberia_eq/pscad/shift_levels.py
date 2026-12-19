r"""Stage-C spec for a recalibrated chain: the fitted overvoltage levels of a reference spec moved by the change of each bus's level before the event (RUNLOG S34 sec 212).
usage: python iberia_eq\pscad\shift_levels.py <ref spec> <ref name> <ref B2 run> <new B2 run> <new name> > <new spec>
Shift = mean VDF over r 74-75.8, new minus reference, per plant / zone. Published settings (Sevilla 436.6, Caceres 440, Malaga 439.56 kV; SOURCES sec 21) are NOT moved."""
import os, re, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from legacy_out import load
spec, rn, rb, nb, nn = sys.argv[1:6]; PUB = {"611.11", "87.22", "171.11"}; Z = {"BAD": "A2_BAD", "CAC": "A3_CAC", "SCE": "A4_SCE", "PT_S": "A8_PTS"}
def lev(run):
    bf = os.path.join(os.environ["PSCAD_WORK"], run[:-1], "v2.gf81_x86"); order = []
    for x in re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(os.path.join(bf, "v2.map"), encoding="latin-1").read()):
        if x not in order: order.append(x)
    fs = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); t, c = load(os.path.join(os.environ["PSCAD_RUNS"], run), "v2"); m = (t > 86) & (t < 87.8); o = {}
    for i, v in zip(order, re.findall(r"CALL RES_PlantDyn.(.*?).\s*\n", fs, flags=re.S)): v = [q.strip() for q in v.split(",")]; o[v[2][2:]] = o[f"{float(v[3]):g}"] = float(c[i + ":VDF"][m].mean()) * 400
    return o
A, B = lev(rb), lev(nb); K = dict(x.split("=", 1) for x in next(l for l in open(spec, encoding="utf-8") if l.split("|")[0].strip() == rn).split("|", 1)[1].split()); log = []
def sh(k, kv, tag): d = B[k] - A[k]; log.append(f"{tag} {kv:.2f}{d:+.2f}"); return kv + d
K["rvt"] = ",".join(x if x.split(":")[0] in PUB else f"{x.split(':')[0]}:{sh(f'{float(x.split(chr(58))[0]):g}', float(x.split(':')[1]) * 400, x.split(':')[0]) / 400:.5f}" for x in K["rvt"].split(","))
K["v3z"] = ",".join(f"{z}:{sh(Z[z], float(v), z):.2f}:{t}" for z, v, t in (x.split(":") for x in K["v3z"].split(",")))
print(f"# {rn} levels shifted by the pre-event level change {nb} - {rb} [kV]: " + "; ".join(log)); print(f"{nn} | " + " ".join(f"{a}={b}" for a, b in K.items()))
