r"""P1 spec (RES voltage control, grid code 2 %, plants of 24 % of capacity, as v78pcS24): the res= entries with Vset = VDF0 + IQ0 / Kqv
per plant at t 12.1 s, read from the chain's own record.  usage: python mitigation/part2v2/p1_vset.py --rec v112gfmb1 --build v112gfm [--kline v112k --name v112p2P1k]
Without --name it only prints the values."""
import argparse, os, re, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, TOOLS); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("--rec", required=True); ap.add_argument("--build", required=True); ap.add_argument("--kline", default=""); ap.add_argument("--name", default=""); a = ap.parse_args()
W = os.environ.get("PSCAD_RUNROOT", "C:/PSCAD_work/claude-main"); bf = f"{W}/{a.build}/v2.gf81_x86"; KQV, TAIL = 15.0, "Itot=1.1/Tp1=13/Vset=%.5f/Tqv=0.43/Qlim=0.3"
fs = re.sub(r"&\s*\n\s*&", "", open(bf + "/Main.f", encoding="latin-1").read())
cl = [[v.strip() for v in x.split(",")] for x in re.findall(r"CALL RES_PlantDyn\((.*?)\)\s*\n", fs, flags=re.S)]
order = list(dict.fromkeys(re.findall(r'Path="Main.0..(RES_Plant.\d+.):', open(bf + "/v2.map", encoding="latin-1").read())))
t, c = load(f"{W}/v2_runs/{a.rec}", "v2"); at = lambda k: float(np.interp(12.1, t, np.asarray(c[k], float)[:len(t)]))
assert t[0] <= 12.1 <= t[-1], ("record does not hold t 12.1", t[0], t[-1])
res = []
for sb in (3988.89, 1536.67):
    ch = [o for o, v in zip(order, cl) if f"{float(v[3]):g}" == f"{sb:g}"]; assert len(ch) == 1, (sb, ch)
    v = at(ch[0] + ":VDF") + at(ch[0] + ":IQ") / KQV; res.append(f"{sb:g}:Qmode=1/Kqv={KQV:g}/" + TAIL % v); print(f"{sb:g}: Vset {v:.5f}")
if a.name:
    line = next(l for l in open(os.path.join(TOOLS, "stagec_v80.txt"), encoding="utf-8") if l.split("|")[0].strip() == a.kline)
    kv = dict(x.split("=", 1) for x in line.split("|", 1)[1].split()); kv["res"] = ";".join(([kv["res"]] if "res" in kv else []) + res)
    if a.kline == "v112k": kv.update(casebase="v112k", caseallow=f"@v112_case_allow/{a.name}.txt")   # paper 2026-12-30: exact lever lines only
    out = os.path.join(H, f"stagec_{a.name}.txt"); open(out, "w", encoding="utf-8", newline="\n").write(a.name + " | " + " ".join(f"{k}={x}" for k, x in kv.items()) + "\n"); print(out)
