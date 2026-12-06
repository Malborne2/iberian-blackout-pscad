r"""Pre-event calibration check of v2 settles (S30 sec 28): settled bus voltages vs the accepted load flow, France tie flow.

usage: python iberia_eq\pscad\cal_pre.py <tag> [<tag2> ...] [--win 24 28] [--net iberia_eq\cal_s29\base_vk3_net.p]
Per bus: PMU |V| mean over the window (pmu.py, kV LL rms) against the load-flow voltage of the case's pandapower state
(400 kV x vm_pu), and the difference. Per run: France AC tie P / Q (breaker BRKFR BP/BQ, 20 ms mean, P > 0 = export)
against the report ([CA] p.104: AC ~ +500 MW at 12:32:00, SOURCES sec 12.1), Spanish 400 kV mean and max.
Writes cal_pre.txt (appended per call) and figs/cal_pre_<firsttag>.png.
"""
import argparse, os, re, sys
import numpy as np
import pandapower as pp
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from legacy_out import load
from pmu import pmu

ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--win", nargs=2, type=float, default=(24.0, 28.0))
ap.add_argument("--net", default=os.path.join(HERE, "..", "cal_s29", "base_vk3_net.p"))
ap.add_argument("--write-cal")   # write a build_v2 --cal JSON from the FIRST tag: res_pref *= LF P / measured P (chained on the run's own --cal)
ap.add_argument("--pmec", action="store_true")         # ... and pmec_mw += LF P - measured P per unit
ap.add_argument("--tie-target", type=float)            # ... and spread (target - measured tie P) over the G* units pro rata to P
a = ap.parse_args(); import json; CALW = {}
net = pp.from_pickle(a.net); key = lambda b: b.replace("-", "_").replace(" ", "_")
VLF = {key(n): 400.0 * v for n, v in zip(net.bus.name, net.res_bus.vm_pu)}
PT = {"PT_N", "PT_S", "PS_PT"}; out = []; fig, ax = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw=dict(width_ratios=[3, 1]))
for k_, tg in enumerate(a.tags):
    t, c = load(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tg), "v2"); w0, w1 = a.win
    if t[-1] < w1 - 0.01: w0, w1 = t[-1] - (w1 - w0), t[-1]
    rows = []
    for ch in c:
        m = re.match(r"V_(.+)\[1\]$", ch)
        if not m or m.group(1) not in VLF: continue
        b = m.group(1); r = pmu(t, *(c[f"V_{b}[{j}]"] for j in (1, 2, 3))); s = (r["t"] >= w0) & (r["t"] <= w1)
        rows.append((b, r["V"][s].mean(), VLF[b]))
    rows.sort(key=lambda x: x[0]); es = [x for x in rows if x[0] not in PT and x[0] != "FR" and not x[0].startswith(("MA", "Morocco"))]
    dt = t[1] - t[0]; n = max(1, int(round(0.02 / dt))); s = (t >= w0) & (t <= w1)
    P = np.convolve(c["PFR"], np.ones(n) / n, "same")[s].mean() if "PFR" in c else np.nan
    Q = np.convolve(c["QFR"], np.ones(n) / n, "same")[s].mean() if "QFR" in c else np.nan
    dv = np.array([x[1] - x[2] for x in es])
    out.append(f"== {tg}: window {w0:g}-{w1:g} s")
    out.append(f"   France AC tie P {P:+7.0f} MW (report ~ +500 at 12:32:00), Q {Q:+6.0f} Mvar")
    out.append(f"   Spanish 400 kV buses ({len(es)}): mean {np.mean([x[1] for x in es]):.1f} kV (load flow {np.mean([x[2] for x in es]):.1f}), "
               f"max {max(x[1] for x in es):.1f} ({max(x[2] for x in es):.1f}); PSCAD - LF: mean {dv.mean():+.2f}, min {dv.min():+.2f}, max {dv.max():+.2f} kV")
    out.append("   bus        PSCAD    LF   diff [kV]")
    out += [f"   {b:9s} {v:6.1f} {vl:6.1f} {v - vl:+6.2f}" for b, v, vl in rows]
    # units (instance -> unit from the build's Main.f, map_instances.py) and RES plants: P, Q against the load flow
    wk = next((ln.split(":", 1)[1].strip() for ln in open(os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tg, "run.log"), errors="replace")
               if ln.startswith("work:")), None)
    blog = os.path.join(HERE, f"build_{os.path.basename(wk)}.out") if wk else None
    if wk and os.path.exists(blog):
        from map_instances import instance_map
        M = instance_map(os.path.join(wk, "v2.gf81_x86"), blog, os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), tg, "v2.infx"))
        ULF = {}; cal0 = {}
        for ln in open(blog, errors="replace"):
            if ln.startswith("calibration file:"): cal0 = json.load(open(ln.split(":", 1)[1].strip()))
            mm = re.match(r"unit (.+?)\s+at (\S+(?: term)?)\s+P\s+(-?[\d.]+) Q\s+([-+\d.]+) S", ln.strip())
            if mm: ULF[mm.group(1).strip()] = (float(mm.group(3)), float(mm.group(4)))
        out.append("   unit (instance)                         P lf / PSCAD     Q lf / PSCAD")
        sp, sq, lp, lq = 0, 0, 0, 0
        for k, d in M.items():
            if not k.startswith("SyncUnit") or f"{k}:POUT" not in c: continue
            p_, q_ = c[f"{k}:POUT"][s].mean() * d["Sbase"], c[f"{k}:QOUT"][s].mean() * d["Sbase"]
            pl, ql = ULF.get(d.get("name", ""), ULF.get(d.get("name", "").split("/")[0], (np.nan, np.nan)))
            out.append(f"   {d.get('name', '?')[:30]:30s} {k[8:]:5s} {pl:6.0f} / {p_:6.0f}   {ql:+5.0f} / {q_:+5.0f}")
            sp += p_; sq += q_; lp += pl; lq += ql
            if k_ == 0 and "name" in d:   # pairs with identical P0/S ("A/B"): their summed deviation is shared equally (S30 sec 28 pass 2)
                nm_ = d["name"].split("/"); u0 = CALW.setdefault("_unit", {})
                for u in nm_:
                    plu = ULF.get(u, (np.nan,))[0]; q0 = u0.get(u, (0.0, 0.0))
                    u0[u] = (plu, q0[1] + p_ / len(nm_))   # each instance of "A/B" credits half its P to A and to B
        out.append(f"   SUM machines                         {lp:6.0f} / {sp:6.0f}   {lq:+5.0f} / {sq:+5.0f}")
        rp, rq, rl = 0, 0, 0
        out.append("   RES plant               bus      P lf / PSCAD    Q PSCAD (VQ*ID - VD*IQ)")
        for k, d in M.items():
            if not k.startswith("RES_Plant") or f"{k}:ID" not in c: continue
            vd, vq, i_d, i_q = (c[f"{k}:{x}"][s] for x in ("VD", "VQ", "ID", "IQ"))
            p_ = (vd * i_d + vq * i_q).mean() * d["Sbase"]; q_ = (vq * i_d - vd * i_q).mean() * d["Sbase"]
            out.append(f"   {d.get('name', '?'):22s} {d.get('bus', '?'):8s} {d.get('mw', np.nan):6.0f} / {p_:6.0f}   {q_:+6.0f}")
            rp += p_; rq += q_; rl += d.get("mw", 0)
            if k_ == 0: CALW.setdefault("res_pref", {})[d["name"]] = cal0.get("res_pref", {}).get(d["name"], 1.0) * d["mw"] / p_
        out.append(f"   SUM RES                          {rl:6.0f} / {rp:6.0f}   {rq:+6.0f}")
        if k_ == 0 and a.write_cal:
            U = CALW.pop("_unit", {}); pm = dict(cal0.get("pmec_mw", {}))
            if a.pmec:
                for u, (pl, p_) in U.items(): pm[u] = pm.get(u, 0.0) + pl - p_
            if a.tie_target is not None:
                G = {u: pl for u, (pl, p_) in U.items() if u.startswith("G")}
                dP = a.tie_target - P - (sum(pl - p_ for pl, p_ in U.values()) if a.pmec else 0.0)   # the --pmec trims move the tie too
                for u, pl in G.items(): pm[u] = pm.get(u, 0.0) + dP * pl / sum(G.values())
            if pm: CALW["pmec_mw"] = {u: round(v, 1) for u, v in pm.items()}
            CALW["res_pref"] = {u: round(v, 5) for u, v in CALW["res_pref"].items()}
            CALW["_from"] = f"cal_pre.py {tg} window {w0:g}-{w1:g} s (chained on {'its --cal' if cal0 else 'no --cal'})"
            json.dump(CALW, open(a.write_cal, "w"), indent=1); out.append(f"   wrote {a.write_cal}")
    x = np.arange(len(rows)); wd = 0.8 / len(a.tags)
    ax[0].bar(x + k_ * wd, [v - vl for _, v, vl in rows], wd, label=tg)
    ax[1].bar(k_, P, label=tg)
ax[0].set_xticks(x + 0.4 - wd / 2); ax[0].set_xticklabels([b for b, _, _ in rows], rotation=70, fontsize=8)
ax[0].axhline(0, c="k", lw=.8); ax[0].axhspan(-2, 2, color="g", alpha=.1); ax[0].set_ylabel("settled PSCAD - load flow [kV]")
ax[0].set_title(f"bus voltage, PMU mean {a.win[0]:g}-{a.win[1]:g} s (green: +-2 kV)"); ax[0].legend(); ax[0].grid(alpha=.3, axis="y")
ax[1].axhline(500, ls=":", c="k"); ax[1].text(-0.4, 510, "report AC ~500 MW", fontsize=8); ax[1].set_ylabel("France AC tie P [MW] (export > 0)")
ax[1].set_xticks(range(len(a.tags))); ax[1].set_xticklabels(a.tags, rotation=30, fontsize=8); ax[1].grid(alpha=.3, axis="y")
fig.tight_layout(); fp = os.path.join(HERE, "figs", f"cal_pre_{a.tags[0]}.png"); fig.savefig(fp, dpi=110)
txt = "\n".join(out); print(txt); print(fp)
open(os.path.join(HERE, "cal_pre.txt"), "a", encoding="utf-8").write(txt + "\n")
