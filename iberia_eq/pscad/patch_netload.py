r"""Net load increase before the France swing as a staircase, and the opening level of the Morocco tie (RUNLOG sec 54, agent claude-paper).
usage: python iberia_eq/pscad/patch_netload.py --pscx <case .pscx> --mw 2300 [--r1 77.5 --r2 79.0] [--pf 15600] [--ma 49.6] [--dry]
The 16 unnamed-loss steps UN0..UN15 of patch_v8 (r 77.5-79.4) are built with gain 0 (the area plants stand for those losses). Here each gets 1/16 of --mw, evenly spaced over r1..r2, and lowers
the order of all RES still connected (RF_S). In active power this equals a net load increase; reactive power follows the fixed power factor of the plants.
--pf = RES output at full order that is still connected at r 80 [MW]: 18,852 at r 76.2 (v80kgCpc) less 2,343 named and 1,424 area, / 0.963.
Compare X and gain G are passed in every step: they act after a restart from a snapshot (set_live.py). The master:upramp blocks do not. No component, node or signal is added.
--ma: threshold of the under-frequency relay of the whole tie [Hz]; the report gives two circuits at r 80.23 and 80.47."""
import argparse, re, xml.etree.ElementTree as ET
ap = argparse.ArgumentParser(); ap.add_argument("--pscx", required=True); ap.add_argument("--mw", type=float, default=0.0); ap.add_argument("--r1", type=float, default=77.5); ap.add_argument("--r2", type=float, default=79.0)
ap.add_argument("--pf", type=float, default=15600.0); ap.add_argument("--times", help="paper 2026-12-30 (screening v102pv): own time r of each step UN0..UN15, t0/t1/../t15; default evenly over r1..r2"); ap.add_argument("--ma", type=float); ap.add_argument("--t0", type=float, default=12.0); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
tree = ET.parse(a.pscx); root = tree.getroot(); us = next(d for d in root.iter("Definition") if d.get("name") == "Main").find("schematic").findall("User")
par = lambda u, n: next(q for q in u.iter("param") if q.get("name") == n); xy = lambda u: (int(u.get("x")) // 18, int(u.get("y")) // 18); L = {}
for u in us:
    if u.get("defn") == "master:datalabel": L.setdefault(xy(u), []).append(par(u, "Name").get("value"))
near = lambda u, dx: L.get((xy(u)[0] + dx, xy(u)[1]), []); N = 16
T = [float(x) for x in a.times.split("/")] if a.times else []; assert not T or (len(T) == N and a.mw), "--times needs --mw and 16 values"
if a.mw:
    c = g = 0
    for u in us:
        if u.get("defn") == "master:compare":
            for s in near(u, 2):
                if (m := re.fullmatch(r"UN(\d+)", s)) and int(m[1]) < N: par(u, "X").set("value", f"{a.t0 + (T[int(m[1])] if T else a.r1 + (a.r2 - a.r1) * (int(m[1]) + .5) / N):.3f}"); c += 1
        elif u.get("defn") == "master:gain":
            for s in near(u, -2):
                if (m := re.fullmatch(r"UN(\d+)", s)) and int(m[1]) < N:
                    assert float(par(u, "G").get("value")) == 0, f"{s} is in use (gain {par(u, 'G').get('value')})"; par(u, "G").set("value", f"{-a.mw / N / a.pf:.7g}"); g += 1
    assert c == g == N, f"{c} compares and {g} gains found, {N} expected"; print(f"net load +{a.mw:g} MW in {N} steps, r {a.times or f'{a.r1:g}-{a.r2:g}'}, gain {-a.mw / N / a.pf:.7g} each on RF_S")
if a.ma:
    k = [u for u in us if u.get("defn") == "master:compare" and "BRKMAf" in near(u, -2)]; assert len(k) == 1 and float(par(k[0], "X").get("value")) == 49.4, f"{len(k)} compares on BRKMAf"; par(k[0], "X").set("value", f"{a.ma:g}"); print(f"Morocco tie relay 49.4 -> {a.ma:g} Hz")
if not a.dry: open(a.pscx, "w", encoding="utf-8").write(ET.tostring(root, encoding="unicode")); print("written", a.pscx)
