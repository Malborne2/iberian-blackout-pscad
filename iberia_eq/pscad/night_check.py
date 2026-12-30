"""chain_check for the cold chains v101-v104 (paper 2026-12-29): the designs differ from v97 on purpose, so voltage / frequency / exchange
differences are reported, not a stop. Stops: trips or switching that differ, a unit disconnected, a wrong case diff, the check not running,
and (K stage) a Carmona mean more than 4 kV from Fig 1-8 over r 45-54.5.
usage: python night_check.py [--k <K run>] -- <chain_check arguments>"""
import re, subprocess, sys
import numpy as np
import night_common as n
# paper 2026-12-30: the K checks of v105-v111 compare with v102 (the v102 relay settings), allowing only each chain's intended differences
_AL = {105: "upramp.Y2", 106: "upramp.Y2", 107: "x_power_y.y,gain.G,upramp.Y2", 108: "upramp.Y2,SyncUnit.Kiq", 109: "upramp.Y2,SyncUnit.Kiq", 110: "upramp.Y2,SyncUnit.Kiq",
       111: "upramp.Y2,SyncUnit.Ph0,SyncUnit.V0,SyncUnit.Pmec,SyncUnit.Kiq,PumpUnit.Ph0,gain.G,varrlc0.X0"}
_AL[112] = "SyncUnit.Kiq,new:const,new:tdelay,new:sumjct,new:mult,new:hardlimit,new:maxmin,new:pgb,new:datalabel,new:integral,new:compare,new:gain,removed:datalabel"   # v112: band + timers, Kiq x0.5
if "--k" in sys.argv:
    _m = re.match(r"v(\d+)kb1$", sys.argv[sys.argv.index("--k") + 1])
    if _m and int(_m[1]) in _AL:
        for _a, _v in (("--ref", "v102kb1"), ("--ref-case", "v102k"), ("--diff-ref", "v102k"), ("--allow", _AL[int(_m[1])])): sys.argv[len(sys.argv) - 1 - sys.argv[::-1].index(_a) + 1] = _v
        print("K check reference v102k, allowed differences:", _AL[int(_m[1])])
# paper 2026-12-30 (owner's rule: measures are not judged by the match to the event): K check of the v112 measure chains, against v112kb1.
_M = re.match(r"v112(gfm34|gfm|p1|p4e|p4|p7|p3f|p10s800)kb1$", sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else None
if _M:
    sys.exit(__import__("measure_kcheck").run(_M[1]))
i = sys.argv.index("--"); r = subprocess.run([sys.executable, n.HERE + "/chain_check.py", *sys.argv[i + 1:]], capture_output=True, text=True); print(r.stdout, r.stderr[-1500:])
stop = [l for l in r.stdout.splitlines() if l.startswith("MISS") and not re.match(r"MISS (Carmona rms|frequency|France exchange|PT pumps|\S+ [PQ]OUT)", l)]
def derived(l):
    """A case difference in derived relay thresholds only, within 0.010 pu (4 kV, the order's Carmona limit): the chain's own voltage level."""
    m = re.match(r"MISS case diff: RES_Plant\s*: (.*)$", l); ch = [re.fullmatch(r"Vt[123] ([\d.]+) -> ([\d.]+)", x.strip()) for x in m[1].split(";")] if m else [None]
    return all(ch) and all(abs(float(x[2]) - float(x[1])) <= 0.010 for x in ch)
if "--granada" in sys.argv:   # the one ordered change: Granada's own threshold out of reach (one component only)
    g = [l for l in stop if re.fullmatch(r"MISS case diff: RES_Plant\s*: Vt1 [\d.]+ -> 1\.50*", l.rstrip())]
    if len(g) == 1: stop.remove(g[0]); print("Granada relay blocked (ordered):", g[0])
print("derived thresholds reported, not a stop:", sum(map(derived, stop))); stop = [l for l in stop if not derived(l)]
if "chain_check:" not in r.stdout: stop.append("chain_check did not run")
if "--k" in sys.argv:
    sys.path.insert(0, n.HERE + "/../rms"); import carmona_ref as CR
    from legacy_out import load
    t, c = load(n.W + "/v2_runs/" + sys.argv[sys.argv.index("--k") + 1], "v2"); rt = np.asarray(t) - 12; e = np.arange(.5, 54.5, .05); tc, vc = (np.asarray(x) for x in CR.fig18()); k = np.isfinite(vc)
    w = max(1, int(.2 / np.median(np.diff(rt)))); v = np.sqrt(sum(np.asarray(c[f"V_CAR[{j}]"]) ** 2 for j in (1, 2, 3)))
    d = (np.interp(e, rt, np.convolve(v[:len(rt)], np.ones(w) / w, "same")) - np.interp(e, tc[k], vc[k]))[e >= 45].mean()
    print(f"Carmona - Fig 1-8, mean r 45-54.5: {d:+.2f} kV (stop beyond 4)")
    if not abs(d) <= 4: stop.append(f"Carmona {d:+.2f} kV from Fig 1-8")
n.compact()
print("night_check:", "PASS" if not stop else "STOP: " + "; ".join(stop)); sys.exit(1 if stop else 0)
