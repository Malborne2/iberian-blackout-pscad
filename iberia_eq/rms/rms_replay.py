r"""Pre-event minute replay in the RMS twin (S31 sec 33): the build_v2.py --replay RES drivers on the twin.

usage: python iberia_eq\rms\rms_replay.py C:\PSCAD_work\v4b --design v4 --kqf -1 [--kpod 0.4] [--tend 35.5] [--t0 20] [--tw 5]
                                          [--ramp 270] [--e2scale 1.0] [--extra N:12.5:300 ...] [--out out_rp_v4b.npz]
Drivers, as build_v2.py (RUNLOG S30 sec 16 / 21), time map model = t0 + r / tw for report time r < 76 s:
  RRAMP  secondary-regulation set-point ramp of --ramp MW over r 0 -> 57 s, pro rata on every RES plant ([CA] p.88 less
         the 208 MW of events 2a/2b) [inf]: every group factor - ramp / P_all * ramp(r)
  E2     events 2a (north) and 2b (south) of [FR] Table 3-1 as MW steps at report times (N: 5, 9, 25, 29, 45, 49, 53 s;
         S: 9, 25, 29, 53 s), scaled by --e2scale; RF_g = 1 - RRAMP - sum(MW_step / P_g)
  --ramp-end r    end of the ramp in report seconds (default 57, build_v2; [FR] p.13: about 500 MW from 12:32:00 to 12:32:48)
  --dg MW         net load increase at r = 0 as a pro-rata reduction of all RES ([FR] Fig 1-8: 317 MW net load increase
                  assumed at 12:32:00; modelled as lost embedded generation, S31 sec 33)
  --extra g:r:MW  additional MW step on group g (N, S, O) at report time r (calibration only, documented as [fit])
  --pv on|off      rooftop PV voltage trips as build_v2 (MW per bus from build_<case>.out; band --pv-dv 3 15 kV above the
                  bus V at t0), updated every 10 ms through Sim.stop (S31 sec 34)
Not modelled here (yet): defence plans
(after 12:33:16), the BRKFR / HVDC events (use the tie / HVDC events of rms_sim for the cascade).
Groups as rms_sim.Sim.rgrp (= build_v2 RESGRP): N = CYL, ARA; S = BAD, BAD-TS, WAN, WAN-TS, GRA, CAC, SCE, SE; O = rest.
Writes the rms_sim .npz (plus RF_N / RF_S / RF_O) for replay_compare.py.
"""
import argparse, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case_v2 import load_case
from rms_sim import Sim

ap = argparse.ArgumentParser(); ap.add_argument("work"); ap.add_argument("--design", default="v4")
ap.add_argument("--net", help="S34 sec 19: pandapower net of the case (e.g. iberia_eq/pscad/catsplit_net.p for the Catalonia-split cases); default cal_s29 base")
ap.add_argument("--src", default="stiff", choices=("stiff", "xd2"), help="S34 sec 19: unit start as rms_sim (xd2 = EMF behind Xd'' at the load-flow current: each unit at its own P0 / Q0)")
ap.add_argument("--init-json", help="S34 sec 19: start state from the PSCAD record (iberia_eq/pscad/twin_init_from_pscad.py): unit P / Q by P0/Sbase/Ph0, CE tie P / Q; use with --src xd2")
ap.add_argument("--res-cf", action="store_true", help="S34 sec 19: RES filter Cf as a network branch (PSCAD: rtcbranch, converter-side current control; S32 sec 22), not inside the current loop")
ap.add_argument("--vref", default="state", choices=("state", "lf"), help="S34 sec 20: AVR reference at the 2 s hand-over: state (twin default) or lf = from P0 / Q0 / V0 / Ph0 as PSCAD (icTyp 1)")
ap.add_argument("--dispatch-json", help="S34 sec 20: unit P / Q targets at the 5 s release from the PSCAD record (twin_init_from_pscad.py json): PMH = P (Pmec trim 0), QH = Q")
ap.add_argument("--res-kpf", nargs="*", default=[], help="S34 sec 24: per-plant fixed power factor name=Kpf (e.g. R1_Granada=-0.465), from t 0")
ap.add_argument("--agg-trel", type=float, default=0.0, help="S34 sec 23: first-order lag [s] on the zone-aggregate measurement (PSCAD Trel 0.15, MeasSide 0); 0 = instantaneous (old)")
ap.add_argument("--agg-pre-log", help="S34 sec 22: zone-aggregate pre-event voltages from a PSCAD build log (lines 'aggregate Sbase S at BUS: pre V'), as PSCAD's thresholds; default the twin's own r -1.5..0 mean")
ap.add_argument("--blog", help="S34 sec 19: build_v2 log of the root build (e.g. iberia_eq/pscad/build_v6j12.out); default build_<work tag>.out"); ap.add_argument("--kqf", type=float, default=0.0)
ap.add_argument("--kpod", type=float, default=0.4); ap.add_argument("--tend", type=float, default=35.5); ap.add_argument("--t0", type=float, default=20.0)
ap.add_argument("--tw", type=float, default=5.0); ap.add_argument("--ramp", type=float, default=270.0); ap.add_argument("--ramp-end", type=float, default=57.0)
ap.add_argument("--dg", type=float, default=0.0); ap.add_argument("--e2scale", type=float, default=1.0)
ap.add_argument("--pv", choices=("on", "off"), default="on")   # rooftop PV voltage trips as build_v2 (S31 sec 34)
ap.add_argument("--pv-dv", type=float, nargs=2, default=[3.0, 15.0])
ap.add_argument("--uset", nargs="*", default=[])               # unit=key=value after the design (study only, S31 sec 37)
ap.add_argument("--cascade", action="store_true")
ap.add_argument("--oos", type=float, default=0.0)              # out-of-step relay: open the tie when the FR - CE-West angle exceeds
                                                               # this many degrees (0 = BRKFR forced at 12:33:21.535; S31 sec 39)
ap.add_argument("--agg", nargs="*", default=[])               # zone-aggregate OV stages "A1_WAN,A2_BAD:dV_kV:share:Tt" (S31 sec 39):
                                                               # the Table 3-1 losses not carried by the 11 named plants (events 5a3,
                                                               # 5b2-4, 6a1/2/5/6/9, 8a, 8b), pro rata on the zone aggregates
ap.add_argument("--oos-bus", default="FR")                    # angle measured from this bus to CE-West (MAD: the system angle)
ap.add_argument("--rly-tt", type=float, default=0.0)            # S31 sec 51: trip delay of the named relays except Granada [s] (0 = make_replay's 0.1)
ap.add_argument("--kiq-rt", type=float, default=1.0)            # S31 sec 51: Kiq multiplier from r = 76 s on (real-time part of the map; 1/tw = physical)
ap.add_argument("--rly-dv", nargs="*", default=[])             # S31 sec 51: name=dV_kV overrides the relay offset (threshold = own pre-event bus V + dV)
ap.add_argument("--kpf-scale", type=float, default=1.0)         # S31 sec 53: RES Q/P x this (study; [FR] p.126 evacuation-bay Q/P 0.26-0.46 vs model ~0.14)
ap.add_argument("--dg-ramp", type=float, default=0.0)           # S31 sec 53: spread the --dg step over this many report s from 12:32:00 (0 = step)
ap.add_argument("--e2-ramp", type=float, default=0.0)           # S31 sec 53: each event 2a/2b MW step becomes a ramp of this many report s (0 = step)
ap.add_argument("--kiq-rt-units", default="")                  # S31 sec 55: comma list of units the --kiq-rt multiplier applies to (empty = all)
ap.add_argument("--load-beta", type=float, default=0.0)         # S31 sec 56: load Q voltage exponent on the Iberian loads (0 = case, 4.1); [FR] Table 4-23 range 2.9-6.0
ap.add_argument("--rt-only", default="")                        # S31 sec 57: with --report-times, force only these named plants (comma list; empty = all)
ap.add_argument("--rly-bus", nargs="*", default=[])            # S31 sec 58: name=BUS, the bus a named relay measures (default: its plant's POI bus)
ap.add_argument("--unnamed-late", action="store_true")         # S31 sec 58: add the Spanish generation losses of Table 3-1 events 12a, 12b, 19, 21, 32
                                                               # (12:33:20.02-21.50, 1,478 MW; [FR] p.120-123) to --unnamed
ap.add_argument("--unnamed-scale", type=float, default=1.0)     # S31 sec 63: x on the group-form losses (tripped plants take no share of a group factor)
ap.add_argument("--unnamed-from", type=float, default=-1e9)   # S36 sec 16: only the --unnamed-group losses at r >= this (PSCAD make_stagec unlate=s@r0, patch_unscale)
ap.add_argument("--unnamed-group", default="")                  # S31 sec 63: apply --unnamed losses pro rata on this RES group factor (PSCAD form: RF_S)
ap.add_argument("--tap", nargs="*", default=[])                 # S32 sec 19-20: NEW:PARENT:k:X_ohm[:R_ohm[:C_uF]] -- radial load tap: share k of PARENT's
                                                               # "Load" elements behind a line (PSCAD patch_carmona.py; CAR = Carmona)
ap.add_argument("--split", nargs="*", default=[])               # S31 sec 65: NEWBUS:PARENT:X_ohm:plant1,plant2 -- move plants to a new 400 kV bus
                                                               # behind X (e.g. the three Badajoz substations of Table 3-3 instead of one BAD-TS)
ap.add_argument("--oos-beats", type=int, default=1)             # S31 sec 66: slips before the trip ([FR] p.182-183 DRS: two beats); trip when the
                                                               # unwrapped angle reaches (beats - 1) x 360 + --oos degrees
ap.add_argument("--qhold-t", type=float, default=0.0)          # S31 sec 67: QH / VH hold and Q-hold release time (PSCAD patch_qhold.py; 0 = at 5 s)
ap.add_argument("--rtimes", default="")                         # S31 sec 70: name=r,... overrides the forced trip times of --report-times (e.g. a PSCAD run's)
ap.add_argument("--rly-trel", type=float, default=0.05)         # S31 sec 73: relay measurement filter [s] (PSCAD v9/v10 Trel 0.15)
ap.add_argument("--rly-abs", nargs="*", default=[])            # S31 sec 73: name=kV absolute relay thresholds (e.g. a PSCAD run's Vt1 x 400)
ap.add_argument("--report-times", action="store_true")
ap.add_argument("--drv-shape", default="")                      # S31 sec 79: "fig3-5[:r_full]": the RES ramp + net load increase (--ramp, --dg) follow the
                                                               # Spain export decline of Fig 3-5 ([FR] p.127) instead of linear ramps from r 0 (totals unchanged)
ap.add_argument("--rly-tdel", nargs="*", default=[])          # S31 sec 79: name=s per-relay trip delay (timed stage; [CA] p.94-95 > 435 kV for 1.5 s)
ap.add_argument("--uel", default="")                            # S31 sec 79: "Qmin_pu:gain[:GE]" under-excitation limiter on all synchronous units (":GE" = G* and E* units only, as the PSCAD SyncUnit; sec 80) (Q < Qmin pu of S
                                                               # raises the AVR reference by gain x deficit); CSN [EXT-5]: Almaraz II UEL at -500 Mvar = -0.45 pu [inf for the others]
ap.add_argument("--kiq-rt-ramp", type=float, default=0.0)      # S31 sec 79: the --kiq-rt multiplier phases in linearly over this many s from r 76 (0 = step)
ap.add_argument("--fork-at", type=float, default=0.0)          # S31 sec 82: run to report time R once, then each --variants line from that state
ap.add_argument("--variants", default="")                      # file of "tag|options" lines; options may change only what acts after R
                                                               # (--agg, --nuc-uf, --hvdc-uv, --oos, --oos-beats, --kiq-rt, --kiq-rt-ramp, --rly-tdel)
ap.add_argument("--worker", default="w0")                       # S31 sec 82: worker id for --variants <directory>
ap.add_argument("--dt-quiet", default="")                       # S31 sec 82: "dt:r0:r1" coarser step between report times r0 and r1 (quiet minute)
ap.add_argument("--oos-delay", type=float, default=0.0)        # S31 sec 82: trip this many s after the first --oos crossing (two-beat DRS count, [FR] p.182-183; [inf])
ap.add_argument("--ma-uf", type=float, default=49.4)           # S31 sec 83: Morocco tie UF threshold (Hz; 0 = never; [FR]: 49.4 Hz on the Moroccan side)
ap.add_argument("--nuc-uf", default="")                         # S31 sec 78: "Hz:s" nuclear trips by under-frequency of their own rotor instead of the Table 3-1 times
                                                               # (CSN [EXT-5] p.6-7: shut down on minimum frequency at the reactor-cooling-pump busbars; set-point [inf])
ap.add_argument("--hvdc-uv", default="")                        # S31 sec 78: "BUS:kV:s" HVDC block on under-voltage instead of 12:33:23.960 ([CA] p.54, p.105:
                                                               # blocked on Santa Llogaia voltage collapse; threshold [inf])
ap.add_argument("--unnamed", default="")                       # S31 sec 51: zones that carry the Table 3-1 losses not on named plants, forced at their
                                                               # report times pro rata to zone MW (5a3, 5b2-4, 6a1/2/5/6, 8a, 8b; [FR] Table 3-1 p.120-123)         # S31 sec 51: named plants trip at their Table 3-1 times (diagnostic)
ap.add_argument("--force3", action="store_true")               # event 3 (Granada, 12:32:57.22) forced: the local voltage rise
                                                               # of [FR] p.14 is not in the equivalent (S31 sec 37)              # S31 sec 37: relays, nuclear trips, ties, defence plans
ap.add_argument("--extra", nargs="*", default=[]); ap.add_argument("--out"); ap.add_argument("--dt", type=float, default=0.001)
a = ap.parse_args()
TC = 76.0
def MT(r): return a.t0 + r / a.tw if r < TC else a.t0 + TC / a.tw + (r - TC)
E2 = {"N": [(5, 2.57), (9, 27.51), (25, 19.21), (29, 78.05), (45, 0.59), (49, 14.49), (53, 31.92)],
      "S": [(9, 7.65), (25, 3.43), (29, 2.26), (53, 20.78)]}
for e in a.extra:
    g, r, mw = e.split(":"); E2.setdefault(g, []).append((float(r), float(mw)))

from design import apply_design_case, apply_design
C = load_case(a.work, net_path=a.net, blog=a.blog); CEO = None
if a.init_json:                                                 # S34 sec 19: each unit starts at its PSCAD P / Q (xd2 start), CE at the PSCAD tie
    import json as _js
    IJ = _js.load(open(a.init_json if os.path.isabs(a.init_json) else os.path.join(HERE, "..", "pscad", a.init_json), encoding="utf-8"))
    used = set()
    for u in C["units"]:
        k_ = next((k for k in IJ["units"] if k not in used and abs(float(k.split("/")[0]) - u["P0"]) < 0.6 and abs(float(k.split("/")[1]) - u["S"]) < 1.0
                   and abs(float(k.split("/")[2]) - u["Ph0"]) < 2e-4), None)
        if k_ is None: continue
        used.add(k_); u["P0"], u["Q0"] = IJ["units"][k_]; u["Pmec"] = 0.0          # the PSCAD state already includes the build's Pmec trim
    print(f"init from {IJ['rec']} @ t {IJ['at']}: {len(used)} units at the PSCAD P / Q; tie {IJ['tie'][0]:.0f} MW / {IJ['tie'][1]:.0f} Mvar")
    CEO = dict(P_t=IJ["tie"][0], Q_t=IJ["tie"][1])
if a.res_cf:                                                    # S34 sec 19: Rf-Cf of each plant on its bus, constant Z (rms_sim --cf 1)
    for r_ in C["res"]: C["shunt"][r_["ib"]] += r_["ycf"]
    print(f"RES filter Cf in the network: {sum(r_['ycf'].imag for r_ in C['res']) * 100:.0f} Mvar at 1 pu")
apply_design_case(C, a.design, ce_over=CEO)
for sp_ in a.split:                                             # S31 sec 65: split a bus; new bus V from the moved plants' load-flow injection
    nb_, par_, x_, pl_ = sp_.split(":"); n_ = len(C["buses"]); y_ = 1.0 / (1j * float(x_) / (400.0 ** 2 / 100.0)); ip_ = C["ix"][par_]
    Yn = np.zeros((n_ + 1, n_ + 1), complex); Yn[:n_, :n_] = C["Y"]; Yn[ip_, ip_] += y_; Yn[n_, n_] += y_; Yn[ip_, n_] -= y_; Yn[n_, ip_] -= y_
    C["Y"] = Yn; C["shunt"] = np.append(C["shunt"], 0j); C["buses"] = list(C["buses"]) + [nb_]; C["ix"][nb_] = n_
    Vp_ = C["Vlf"][par_] * np.exp(1j * np.radians(C["Alf"][par_])); S_ = 0j
    for r_ in C["res"]:
        if r_["name"] in pl_.split(","): r_["ib"] = n_; r_["bus"] = nb_; S_ += r_["mw"] / 100.0 * (1 + 1j * r_["Kpf"])
    Vn_ = Vp_ + np.conj(S_ / Vp_) / y_; C["Vlf"][nb_] = abs(Vn_); C["Alf"][nb_] = float(np.degrees(np.angle(Vn_)))
    print(f"split: {nb_} behind {x_} ohm from {par_} with {pl_}: V {abs(Vn_) * 400:.1f} kV ({abs(Vp_) * 400:.1f} at {par_})")
TAPS = {}
for tp_ in a.tap:                                               # S32 sec 20: radial load tap (patch_carmona.py form)
    f_ = tp_.split(":"); nb_, par_, k_, x_ = f_[0], f_[1], float(f_[2]), float(f_[3])
    r_ = float(f_[4]) if len(f_) > 4 else 0.1 * x_; c_ = float(f_[5]) if len(f_) > 5 else 0.0118 * x_ / 0.31
    zb_ = 400.0 ** 2 / 100.0; n_ = len(C["buses"]); ip_ = C["ix"][par_]; y_ = zb_ / (r_ + 1j * x_); bh_ = 1j * 2 * np.pi * 50 * c_ * 1e-6 * zb_ / 2
    Yn = np.zeros((n_ + 1, n_ + 1), complex); Yn[:n_, :n_] = C["Y"]; Yn[ip_, ip_] += y_; Yn[n_, n_] += y_; Yn[ip_, n_] -= y_; Yn[n_, ip_] -= y_
    C["Y"] = Yn; C["shunt"] = np.append(C["shunt"], bh_); C["shunt"][ip_] += bh_; C["buses"] = list(C["buses"]) + [nb_]; C["ix"][nb_] = n_
    vp_ = C["Vlf"][par_]; Vp_ = vp_ * np.exp(1j * np.radians(C["Alf"][par_]))
    mv_ = [e for e in C["expl"] if e["bus"] == ip_ and e["name"].startswith("Load ")]
    S0_ = sum(k_ * (e["P"] * vp_ ** e["al"] + 1j * e["Q"] * vp_ ** e["be"]) for e in mv_)      # moved load at the parent's load-flow V
    Vn_ = Vp_
    for _ in range(50):                                         # fixed point: V_new = V_par - Z (I_load - I_charge)
        vn_ = abs(Vn_); Sl_ = sum(k_ * (e["P"] * vp_ ** e["al"] * (vn_ / vp_) ** e["al"] + 1j * e["Q"] * vp_ ** e["be"] * (vn_ / vp_) ** e["be"]) for e in mv_)
        Vn_ = Vp_ - (np.conj(Sl_ / Vn_) - bh_ * Vn_) / y_
    vn_ = abs(Vn_); C["Vlf"][nb_] = vn_; C["Alf"][nb_] = float(np.degrees(np.angle(Vn_)))
    for e in mv_:
        ne_ = dict(e); ne_["bus"] = n_; ne_["P"] = k_ * e["P"]; ne_["Q"] = k_ * e["Q"]      # same exponential law, at its own bus V
        ne_["name"] = e["name"] + " tap " + nb_; C["expl"].append(ne_); e["P"] *= (1 - k_); e["Q"] *= (1 - k_)
    TAPS[nb_] = par_
    print(f"tap: {nb_} behind {r_:.2f}+j{x_:.2f} ohm, C {c_:.3f} uF from {par_}: {k_:.2f} of {len(mv_)} load(s) = {S0_.real * 100:.0f} MW / {S0_.imag * 100:.0f} Mvar; "
          f"V {vn_ * 400:.1f} kV ({vp_ * 400:.1f} at {par_})")
for nkv in a.uset:
    nm_, k_, v_ = nkv.split("=")
    for u_ in C["units"]:
        if u_["name"] in (nm_, nm_.replace("_", " ")): u_[k_] = float(v_)   # S34 sec 24: _ for spaces (shell-safe)
if a.load_beta > 0:                                             # keep Q at the load-flow voltage: coefficient x vlf^(old - new)
    for e_ in C["expl"]:
        if e_["be"] > 0 and not e_["name"].endswith("MA"):
            e_["Q"] = e_["Q"] * C["Vlf"][C["buses"][e_["bus"]]] ** (e_["be"] - a.load_beta); e_["be"] = a.load_beta
sm = Sim(C, a.dt, src=a.src); sm.vref_mode = a.vref
for kv_ in a.res_kpf:                                           # S34 sec 24: per-plant Kpf ([FR] sec 3.2.1.3 Q / P at trip)
    k_, v_ = kv_.split("="); j_ = [r_["name"] for r_ in C["res"]].index(k_); sm.rK[j_] = float(v_)
if a.dispatch_json:
    import json as _js
    DJ = _js.load(open(a.dispatch_json if os.path.isabs(a.dispatch_json) else os.path.join(HERE, "..", "pscad", a.dispatch_json), encoding="utf-8"))
    sm.PMH_T = np.full(sm.nu, np.nan); sm.QH_T = np.full(sm.nu, np.nan); used_ = set()
    for i_, u in enumerate(C["units"][:sm.nu]):
        k_ = next((k for k in DJ["units"] if k not in used_ and abs(float(k.split("/")[0]) - u["P0"]) < 0.6 and abs(float(k.split("/")[1]) - u["S"]) < 1.0
                   and abs(float(k.split("/")[2]) - u["Ph0"]) < 2e-4), None)
        if k_ is None: continue
        used_.add(k_); sm.PMH_T[i_] = DJ["units"][k_][0] / u["S"]; sm.QH_T[i_] = DJ["units"][k_][1] / u["S"]
    print(f"dispatch from {DJ['rec']} @ t {DJ['at']}: {len(used_)} units (PMH, QH at release)")
sm.TQH = a.qhold_t; sm.dt_quiet = float(a.dt_quiet.split(":")[0]) if a.dt_quiet else None; sm.tq = (MT(float(a.dt_quiet.split(":")[1])), MT(float(a.dt_quiet.split(":")[2]))) if a.dt_quiet else (0, 0); sm.UELQ = None if not a.uel else np.where(np.array([u["name"][:1] in ("G", "E") for u in C["units"]]) | (len(a.uel.split(":")) < 3), float(a.uel.split(":")[0]), -99.0); sm.KUEL = float(a.uel.split(":")[1]) if a.uel else 0.0; sm.rK = sm.rK * a.kpf_scale; sm.KPOD = a.kpod; sm.LOAD_KQF = a.kqf; apply_design(sm, a.design)
mw = np.array([r["mw"] for r in C["res"]]); PG = {g: mw[sm.rgrp == g].sum() for g in ("N", "S", "O")}; PALL = mw.sum()
print(f"RES groups MW {', '.join(f'{g} {v:.0f}' for g, v in PG.items())}; ramp {a.ramp} MW over {a.ramp_end} s; E2 x {a.e2scale}; dg {a.dg} MW at r = 0")
DRV = None
if a.drv_shape:                                                 # S31 sec 79: driver shape from the Fig 3-5 export curve
    import csv as _csv
    _R = list(_csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "targets_fig3-5.csv"), encoding="utf-8")))
    _t = np.array([float(x_["t_sim_s"]) for x_ in _R if x_["P_exchange_MW"]]); _p = np.array([float(x_["P_exchange_MW"]) for x_ in _R if x_["P_exchange_MW"]])
    _rf = float(a.drv_shape.split(":")[1]) if ":" in a.drv_shape else 57.0
    _g = np.arange(-4.0, _rf + 0.01, 0.5); _ps = np.array([_p[(_t >= x_ - 2) & (_t < x_ + 2)].mean() for x_ in _g])   # 4 s moving mean
    _p0 = _ps[_g < 12].mean(); _sh = np.clip((_p0 - _ps) / (_p0 - _ps[-1]), 0, 1); _sh = np.maximum.accumulate(_sh); _sh[_g <= 0] = 0.0
    DRV = (_g, _sh); print(f"driver shape from Fig 3-5: export {_p0:.0f} -> {_ps[-1]:.0f} MW by r {_rf:g}; share at r 10/20/30/40/50: "
                           + " / ".join(f"{np.interp(x_, _g, _sh):.2f}" for x_ in (10, 20, 30, 40, 50)))
def rfg(t):
    f = {}
    if DRV is not None:
        r_ = (t - a.t0) * a.tw if t < MT(TC) else TC + (t - MT(TC)); s_ = float(np.interp(r_, *DRV, right=1.0))
        rr = (a.ramp + a.dg) / PALL * s_
        for g in PG:
            f[g] = 1.0 - rr - sum(a.e2scale * m / PG[g] * float(t >= MT(r)) for (r, m) in E2.get(g, []))
        if a.unnamed_group:
            g = a.unnamed_group
            f[g] -= a.unnamed_scale * sum(mw_ / PG[g] * np.clip((t - MT(rr_)) / 0.05, 0, 1) for rr_, mw_ in UNNAMED_ALL)
        return f
    dgf = (np.clip((t - MT(0)) / (MT(a.dg_ramp) - MT(0)), 0, 1) if a.dg_ramp > 0 else float(t >= MT(0)))
    rr = a.ramp / PALL * np.clip((t - MT(0)) / (MT(a.ramp_end) - MT(0)), 0, 1) + a.dg / PALL * dgf
    def e2f(r):
        if a.e2_ramp <= 0: return float(t >= MT(r))
        return float(np.clip((t - MT(r)) / (MT(r + a.e2_ramp) - MT(r)), 0, 1))
    for g in PG:
        f[g] = 1.0 - rr - sum(a.e2scale * m / PG[g] * e2f(r) for (r, m) in E2.get(g, []))
    if a.unnamed_group:                                           # PSCAD form: each Table 3-1 loss as a 0.05 s ramp on the group factor
        g = a.unnamed_group
        f[g] -= a.unnamed_scale * sum(mw_ / PG[g] * np.clip((t - MT(rr_)) / 0.05, 0, 1) for rr_, mw_ in UNNAMED_ALL)
    return f
base_iref = sm.iref
def iref(t):
    f = rfg(t); return base_iref(t) * np.array([f[g] for g in sm.rgrp])
sm.iref = iref
# rooftop PV (build_v2.py, S30 sec 22 / 28): per Spanish load bus, reference = bus V at t0 (held), latched trip fraction
# rising (T 0.05 s) across V_ref + dv0 .. dv1 kV; zone load factor 1 + PV_MW / P_load * fraction (lost PV = more net load)
import re as _re
PV = {}
blog = open(a.blog or os.path.join(HERE, "..", "pscad", f"build_{os.path.basename(a.work.rstrip(chr(92) + '/'))}.out"), encoding="utf-8", errors="replace").read()
for m_ in _re.finditer(r"rooftop PV (\S+)\s*: load\s+([\d.]+) MW, trips\s+([\d.]+) MW", blog): PV[m_.group(1)] = (float(m_.group(2)), float(m_.group(3)))
bix = {b: i for i, b in enumerate(C["buses"])}
pvb = {b: [k for k, e in enumerate(sm.E) if e["bus"] == bix[b] and not e["name"].startswith("HVDC")] for b in PV if b in bix}
for nb_, par_ in TAPS.items():                                   # S32 sec 20: the tapped share keeps its zone's rooftop-PV band
    if par_ in pvb: pvb[par_] += [k for k, e in enumerate(sm.E) if e["bus"] == bix[nb_] and not e["name"].startswith("HVDC")]
pvs = {b: 0.0 for b in pvb}; pvref = {}; base_lm = sm.lm.copy(); pvlog = []
print(f"rooftop PV: {'on' if a.pv == 'on' else 'off'}, {sum(v[1] for v in PV.values()):.0f} MW on {len(pvb)} buses, band +{a.pv_dv[0]:g}..+{a.pv_dv[1]:g} kV")
def hook(x, t):
    if a.pv != "on" or t < MT(0): return False
    V = np.abs(sm.Vcur) * 400.0
    if not pvref: pvref.update({b: V[bix[b]] for b in pvb})
    chg = False
    for b, ks in pvb.items():
        tgt = float(np.clip((V[bix[b]] - pvref[b] - a.pv_dv[0]) / (a.pv_dv[1] - a.pv_dv[0]), 0, 1))
        if tgt > pvs[b]:
            pvs[b] = min(tgt, pvs[b] + 0.01 / 0.05 * (tgt - pvs[b]) + 1e-12); chg = True
            for k in ks: sm.lm[k] = base_lm[k] * (1 + PV[b][1] / PV[b][0] * pvs[b]) * mz.get(sm.ctry[k], 1.0)
    if chg: sm.refactor()
    pvlog.append((t, sum(PV[b][1] * pvs[b] for b in pvb)))
    return False
# ---------------- cascade (S31 sec 37): the elements of make_replay.py --relays --nuclear and build_v2 --replay ----------------
# RES OV relays: threshold = twin bus V (mean over t0 - 1.5 .. t0) + (report V at trip - report pre-event V), 50 ms filter
RLY = {"R1_Granada": (417.9, 409.0, 0.02), "R2_Badajoz4a": (435.0, 412.5, 0.1), "R3_Badajoz4b": (438.7, 412.5, 0.1),
       "R4_Badajoz5b1": (443.0, 412.5, 0.1), "R7_BadajozTS3": (447.7, 412.5, 0.1), "R6_Sevilla": (437.7, 413.5, 0.1),
       "R9_Cadiz": (248.2 / 220 * 400, 414.0, 0.1), "R8_Caceres": (444.3, 406.0, 0.1), "R5_Segovia": (436.5, 405.0, 0.1),
       "R10_Malaga": (448.6, 415.0, 0.1), "R11_Cuenca": (448.6, 413.0, 0.1)}
RTIMES = {"R1_Granada": 57.22, "R2_Badajoz4a": 76.443, "R3_Badajoz4b": 76.82, "R5_Segovia": 77.368, "R4_Badajoz5b1": 77.52,
          "R6_Sevilla": 77.78, "R7_BadajozTS3": 78.36, "R8_Caceres": 78.41, "R9_Cadiz": 78.68, "R10_Malaga": 78.846, "R11_Cuenca": 78.951}
if a.rtimes: RTIMES = {kv.split("=")[0]: float(kv.split("=")[1]) for kv in a.rtimes.split(",")}
UNNAMED = [(77.547, 33.73), (77.94, 94.0), (77.975, 37.5), (78.02, 71.9), (78.102, 3.0), (78.22, 20.0), (78.54, 63.0), (78.63, 25.7),
           (79.095, 150.0), (79.252, 364.0), (79.26, 70.0), (79.32, 0.71), (79.339, 11.17), (79.38, 6.21), (79.396, 509.0), (79.407, 63.3),
           (79.92, 72.0), (79.951, 12.0), (79.96, 22.3), (79.973, 24.6)]
if a.unnamed_late:
    UNNAMED += [(80.02, 313.0), (80.04, 50.3), (80.10, 48.9), (80.10, 165.0), (80.175, 75.8), (80.20, 305.0), (80.235, 139.5), (80.30, 35.0),
                (80.42, 131.0), (80.476, 212.4), (80.65, 167.7), (80.74, 89.0), (81.08, 170.67), (81.254, 129.0), (81.44, 26.0), (81.503, 140.0)]
UNNAMED_ALL = [x for x in UNNAMED if x[0] >= a.unnamed_from]   # S36 sec 16: --unnamed-from
RN = [r["name"] for r in C["res"]]; UN = [u["name"] for u in C["units"]]
for nd_ in a.rly_dv:
    n_, dv_ = nd_.split("="); RLY[n_] = (float(dv_), 0.0, RLY[n_][2])
if a.rly_tt > 0: RLY = {k: (v[0], v[1], a.rly_tt if k != "R1_Granada" else v[2]) for k, v in RLY.items()}
for kv_ in a.rly_tdel: k_, s_ = kv_.split("="); RLY[k_] = (RLY[k_][0], RLY[k_][1], float(s_))
rly = {RN.index(k): v for k, v in RLY.items() if k in RN}; rbus = {i: bix[C["res"][i]["bus"]] for i in rly}
for nb_ in a.rly_bus:
    n_, b_ = nb_.split("="); rbus[RN.index(n_)] = list(C["buses"]).index(b_)
RABS = {RN.index(nk.split("=")[0]): float(nk.split("=")[1]) for nk in a.rly_abs}
rpre = {}; rvf = {}; rtim = {i: 0.0 for i in rly}; rtrip = {}
# under-frequency stages (build_v2.py): pumps, Spanish / Portuguese LFDD (fractions of zone load), Morocco tie; 0.15 s delay
UFP = {"M1": 49.5, "M2": 49.5, "M3": 49.8, "M4": 49.7, "M5": 49.6, "M6": 49.5, "M7": 49.3}
LES, LPT = 25240.0, 5865.0
UFL = {"ES": [(49.0, 0.040), (48.8, 0.056), (48.6, 0.053), (48.4, 0.051), (48.2, 0.044), (48.0, 0.043), (49.3, 588.0 / LES)],
       "PT": [(49.0, 315 / LPT), (48.8, 293 / LPT), (48.6, 315 / LPT), (48.4, 323 / LPT), (48.2, 282 / LPT), (48.0, 427 / LPT),
              (49.2, 218 / LPT), (49.8, -321 / LPT), (49.5, -575 / LPT)]}
AGG = []                                                        # (plant index, dV, share, Tt, state)
for spec in a.agg:
    zs, dv, sh, tt = spec.split(":")
    for z in zs.split(","):
        if z in RN: AGG.append(dict(i=RN.index(z), dv=float(dv), sh=float(sh), tt=float(tt), tm=0.0, done=False))
agg_pre = {}; AGG_PRE_LOG = {}
if a.agg_pre_log:                                               # S34 sec 22: PSCAD's own pre-event values (make_stagec / build_rt use the same lines)
    import re as _re2
    _bl = open(a.agg_pre_log if os.path.isabs(a.agg_pre_log) else os.path.join(HERE, "..", "pscad", a.agg_pre_log), encoding="utf-8", errors="replace").read()
    for m_ in _re2.finditer(r"aggregate Sbase ([\d.]+) at (\S+): pre ([\d.]+)", _bl):
        sb_ = float(m_.group(1)); j_ = next((k for k, r_ in enumerate(C["res"]) if abs(r_["S"] - sb_) < 0.06), None)
        if j_ is not None and any(g_["i"] == j_ for g_ in AGG): AGG_PRE_LOG[j_] = float(m_.group(3)); agg_pre[j_] = [float(m_.group(3))]
    print("aggregate pre-event V from " + os.path.basename(a.agg_pre_log) + ": " + ", ".join(f"{RN[k]} {v:.1f}" for k, v in AGG_PRE_LOG.items()))
uft = {}; ufd = set(); mz = {"ES": 1.0, "PT": 1.0}; ibr = [i for i, u in enumerate(C["units"]) if u.get("kind") != "ce" and u["name"] != "Morocco"]
casc = []
if a.cascade:
    for t_, ev in (((MT(81.535), "frbrk:open"),) if a.oos <= 0 else ()) + (() if a.hvdc_uv else ((MT(83.960), "hvdc:off"),)) + (() if a.nuc_uf else (
                   (MT(82.702), "trip:G2 Cat nuclear A"), (MT(83.515), "trip:G1 Almaraz II"), (MT(83.590), "trip:G3 Cat nuclear B"))):
        k_, *rest = ev.split(":"); sm.events.append((t_, k_, rest[0] if rest else None, None))
    print("cascade: relays on " + ", ".join(RN[i] for i in rly) + f"; ties / HVDC / nuclear as events; UF stages {len(UFP)} pumps + LFDD")
def cascade_step(x, t):
    V = np.abs(sm.Vcur) * 400.0; dt_ = 0.01
    if MT(0) - 1.5 <= t < MT(0):
        for i in rly: rpre.setdefault(i, []).append(V[rbus[i]])
        for g_ in AGG:
            if g_["i"] not in AGG_PRE_LOG: agg_pre.setdefault(g_["i"], []).append(V[bix[C["res"][g_["i"]]["bus"]]])
        return False
    if t < MT(0): return False
    if a.kiq_rt != 1.0 and t >= MT(76.0) and a.kiq_rt_ramp > 0:          # S31 sec 79: ramped multiplier
        if not hasattr(sm, "kiq_base"): sm.kiq_base = sm.Kiq.copy(); casc.append((t, f"Kiq x {a.kiq_rt:g} ramped over {a.kiq_rt_ramp:g} s from r 76"))
        fr_ = min(1.0, (t - MT(76.0)) / a.kiq_rt_ramp); km_ = 1.0 + (a.kiq_rt - 1.0) * fr_
        sel_ = np.ones_like(sm.Kiq, dtype=bool) if not a.kiq_rt_units else np.array([u["name"] in a.kiq_rt_units.replace("_", " ").split(",") for u in C["units"]][:len(sm.Kiq)])
        sm.Kiq = np.where(sel_, sm.kiq_base * km_, sm.kiq_base)
    elif a.kiq_rt != 1.0 and t >= MT(76.0) and not getattr(sm, "kiq_rt_done", False):
        kmul = np.ones_like(sm.Kiq) if not a.kiq_rt_units else np.array([a.kiq_rt if u["name"] in a.kiq_rt_units.replace("_", " ").split(",") else 1.0 for u in C["units"]][:len(sm.Kiq)])
        sm.Kiq = sm.Kiq * (kmul if a.kiq_rt_units else a.kiq_rt); sm.kiq_rt_done = True; casc.append((t, f"Kiq x {a.kiq_rt:g} from r 76 s (real-time part)"))
    if a.force3 and t >= MT(57.22) and RN.index("R1_Granada") not in rtrip:
        i3 = RN.index("R1_Granada"); sm.rfac[i3] = 0.0; rtrip[i3] = t; casc.append((t, "event 3 R1_Granada FORCED (12:32:57.22)"))
    for g_ in AGG:                                                      # zone-aggregate stages: trip a share of the plant
        i = g_["i"]; b_ = bix[C["res"][i]["bus"]]
        if g_["done"] or i in rtrip: continue
        g_["vf"] = g_.get("vf", V[b_]) + (dt_ / a.agg_trel * (V[b_] - g_.get("vf", V[b_])) if a.agg_trel > 0 else V[b_] - g_.get("vf", V[b_]))   # S34 sec 23: PSCAD VMF = lag(VDF, Trel)
        g_["tm"] = g_["tm"] + dt_ if g_["vf"] > np.mean(agg_pre[i]) + g_["dv"] else 0.0
        if g_["tm"] >= g_["tt"]:
            g_["done"] = True; sm.rfac[i] = max(0.0, sm.rfac[i] - g_["sh"])
            casc.append((t, f"aggregate {RN[i]} stage +{g_['dv']:g} kV: -{g_['sh'] * C['res'][i]['mw']:.0f} MW ({V[b_]:.1f} kV)"))
    if a.report_times:                                                  # Table 3-1 (SOURCES sec 4, [FR] p.120-123), report s after 12:32:00
        for nm_, rr_ in RTIMES.items():
            if a.rt_only and nm_ not in a.rt_only.split(","): continue
            i_ = RN.index(nm_)
            if i_ not in rtrip and t >= MT(rr_): sm.rfac[i_] = 0.0; rtrip[i_] = t; casc.append((t, f"relay {nm_} FORCED at report time {rr_}"))
    if a.unnamed and not a.unnamed_group:
        zi = [RN.index(z) for z in a.unnamed.split(",")]; zmw = np.array([C["res"][i]["mw"] for i in zi])
        while UNNAMED and t >= MT(UNNAMED[0][0]):
            rr_, mw_ = UNNAMED.pop(0)
            for i_, m_ in zip(zi, zmw): sm.rfac[i_] = max(0.0, sm.rfac[i_] - mw_ * m_ / zmw.sum() / m_)
            casc.append((t, f"Table 3-1 unnamed loss {mw_:g} MW at report {rr_} (pro rata on {len(zi)} zones)"))
    for i, (vt, vr, tt) in rly.items():
        if i in rtrip: continue
        thr = RABS[i] if i in RABS else np.mean(rpre[i]) + (vt - vr); rvf[i] = rvf.get(i, V[rbus[i]]) + dt_ / a.rly_trel * (V[rbus[i]] - rvf.get(i, V[rbus[i]]))
        rtim[i] = rtim[i] + dt_ if rvf[i] > thr else 0.0
        if rtim[i] >= tt:
            sm.rfac[i] = 0.0; rtrip[i] = t; casc.append((t, f"relay {RN[i]} ({rvf[i]:.1f} > {thr:.1f} kV)"))
    f = 50.0 * float(np.mean(x["w"][ibr]))
    if a.oos > 0 and "tie" in C and not getattr(sm, "tie_open", False):
        i_, j_, _ = C["tie"]; i_ = bix[a.oos_bus] if a.oos_bus in bix else i_
        aw = float(np.degrees(np.angle(sm.Vcur[i_] / sm.Vcur[j_]))); pa = getattr(sm, "oos_prev", aw)
        sm.oos_unw = getattr(sm, "oos_unw", aw) + ((aw - pa + 180) % 360 - 180); sm.oos_prev = aw
        da = abs(sm.oos_unw) if a.oos_beats > 1 else abs((aw + 180) % 360 - 180)
        if da > a.oos + 360.0 * (a.oos_beats - 1) and not hasattr(sm, "oos_arm"): sm.oos_arm = t; casc.append((t, f"out-of-step relay armed ({da:.0f} deg)"))
        if hasattr(sm, "oos_arm") and t - sm.oos_arm >= a.oos_delay - 1e-9:
            sm.apply_event("frbrk", "open", None, t); casc.append((t, f"out-of-step: tie angle {da:.0f} deg > {a.oos:g} -> France tie opened"))
    chg = False
    for m, thr in UFP.items():
        if m in UN and ("P", m) not in ufd:
            uft[("P", m)] = uft.get(("P", m), 0.0) + dt_ if f < thr else 0.0
            if uft[("P", m)] >= 0.15: ufd.add(("P", m)); sm.on[UN.index(m)] = False; chg = True; casc.append((t, f"pump {m} ({thr} Hz)"))
    for c_, lst in UFL.items():
        for j, (thr, fr) in enumerate(lst):
            k_ = ("L", c_, j)
            if k_ in ufd: continue
            uft[k_] = uft.get(k_, 0.0) + dt_ if f < thr else 0.0
            if uft[k_] >= 0.15: ufd.add(k_); mz[c_] = max(0.05, mz[c_] - fr); chg = True; casc.append((t, f"LFDD {c_} {thr} Hz {fr:+.3f}"))
    if "Morocco" in UN and ("MA",) not in ufd:
        uft[("MA",)] = uft.get(("MA",), 0.0) + dt_ if f < a.ma_uf else 0.0
        if uft[("MA",)] >= 0.05:
            ufd.add(("MA",)); chg = True; casc.append((t, f"Morocco tie open ({a.ma_uf:g} Hz): branch MA-B - MA opened, Morocco runs as its own island"))
            sm.ma_open = True                                            # S31 sec 83: was "Morocco unit + load off" with the tie left in: the dead
                                                                         # Moroccan nodes made the network matrix singular (WAN -60 kV artefact)
    if a.nuc_uf:                                                        # S31 sec 78: nuclear units on under-frequency of their own rotor
        fu0_, du_ = map(float, a.nuc_uf.split(":")[:2])                  # optional 3rd field "G2=47.8,G1=47.5" per-unit Hz (sec 81, [CA] phase 3: 47.79 Hz)
        fper_ = {kv_.split("=")[0]: float(kv_.split("=")[1]) for kv_ in a.nuc_uf.split(":")[2].split(",")} if len(a.nuc_uf.split(":")) > 2 else {}
        for nu_ in ("G2 Cat nuclear A", "G1 Almaraz II", "G3 Cat nuclear B"):
            fu_ = fper_.get(nu_.split()[0], fu0_)
            if nu_ not in UN or ("N", nu_) in ufd or not sm.on[UN.index(nu_)]: continue
            fn_ = 50.0 * float(x["w"][UN.index(nu_)]); uft[("N", nu_)] = uft.get(("N", nu_), 0.0) + dt_ if fn_ < fu_ else 0.0
            if uft[("N", nu_)] >= du_: ufd.add(("N", nu_)); sm.apply_event("trip", nu_, None, t); casc.append((t, f"nuclear {nu_} under-frequency ({fn_:.2f} < {fu_:g} Hz)"))
    if a.hvdc_uv and ("HV",) not in ufd:                                 # S31 sec 78: HVDC block on under-voltage at its AC bus
        hb_, hk_, hd_ = a.hvdc_uv.split(":"); vh_ = V[bix[hb_]]
        uft[("HV",)] = uft.get(("HV",), 0.0) + dt_ if vh_ < float(hk_) else 0.0
        if uft[("HV",)] >= float(hd_): ufd.add(("HV",)); sm.apply_event("hvdc", "off", None, t); casc.append((t, f"HVDC blocked on under-voltage at {hb_} ({vh_:.0f} < {hk_} kV)"))
    if chg:
        for k, e in enumerate(sm.E):
            if e["name"].startswith("HVDC") or e["name"] == "Load MA": continue
            c_ = sm.ctry[k]; pvf = 1.0
            b = next((bb for bb, ks in pvb.items() if k in ks), None)
            if b is not None: pvf = 1 + PV[b][1] / PV[b][0] * pvs[b]
            sm.lm[k] = base_lm[k] * mz.get(c_, 1.0) * pvf
        sm.refactor()
    return (not np.isfinite(f)) or f < 46.0
def hook2(x, t):
    if hook(x, t): return True
    return cascade_step(x, t) if a.cascade else False
sm.stop = hook2
def _pvsave(o, pr):                                              # S31 sec 84: rooftop-PV trips on the output time grid (event 1 split)
    if not pvlog: return
    _pt = np.array([x_[0] for x_ in pvlog]); _pm = np.array([x_[1] for x_ in pvlog]); _k = np.r_[np.diff(_pt) > 0, True]
    o["PV_trip"] = np.interp(o["t"], _pt[_k], _pm[_k], left=0.0)
    pr("rooftop PV tripped [MW] at r 30 / 57 / 76 / 79.6 / end: " + " / ".join(f"{np.interp(MT(x_), _pt[_k], _pm[_k], left=0.0):.0f}" for x_ in (30, 57, 76, 79.6)) + f" / {_pm[-1]:.0f}")
def _finish(o, out_path, logf=None):
    pr = (lambda m: print(m, file=logf)) if logf else print
    for t_, m_ in casc: pr(f"  {t_:7.3f} s (r {(t_ - a.t0) * a.tw if t_ < a.t0 + TC / a.tw else TC + t_ - a.t0 - TC / a.tw:6.2f} s): {m_}")
    tt = o["t"]; F = [rfg(x) for x in tt]
    for g in ("N", "S", "O"): o[f"RF_{g}"] = np.array([f[g] for f in F])
    _pvsave(o, pr)
    from rms_sim import VB
    np.savez_compressed(out_path, buses=np.array(C["buses"]), units=np.array([u["name"] for u in C["units"]]), res=np.array([r["name"] for r in C["res"]]),
                        Vlf=np.array([C["Vlf"][b] * VB for b in C["buses"]]), **o); pr(f"written {out_path}")
if a.fork_at > 0:                                               # S31 sec 82: shared prefix once, then the variants from the fork state
    import copy, shlex
    sm.fork_t = MT(a.fork_at); o = sm.run(a.tend)
    if o is not None: sys.exit("fork time not reached")
    _G = globals(); _KEYS = [k_ for k_, v_ in list(_G.items()) if not k_.startswith("_") and (k_ == "sm" or isinstance(v_, (dict, list, set, np.ndarray)))]
    _SNAP = copy.deepcopy({k_: _G[k_] for k_ in _KEYS}); _ARGV = sys.argv[1:]; print(f"fork at r {a.fork_at:g}: {len(_KEYS)} state objects saved", flush=True)
    def _lines():                                               # file: its lines; directory: worker mode (S31 sec 82) - serve <dir>/*.<worker>.job
        if not os.path.isdir(a.variants):                       # files until <dir>/STOP exists; each job file -> .done after its variants ran
            yield from open(a.variants, encoding="utf-8"); return
        wk = _ARGV[_ARGV.index("--worker") + 1] if "--worker" in _ARGV else "w0"
        while not os.path.exists(os.path.join(a.variants, "STOP")):
            jobs = sorted(f for f in os.listdir(a.variants) if f.endswith(f".{wk}.job"))
            if not jobs: time.sleep(2); continue
            jf = os.path.join(a.variants, jobs[0]); L = open(jf, encoding="utf-8").read().splitlines(); os.replace(jf, jf[:-4] + ".run")
            yield from L
            os.replace(jf[:-4] + ".run", jf[:-4] + ".done")
    import time
    for _ln in _lines():
        if not _ln.strip() or _ln.startswith("#"): continue
        _vt, _va = _ln.rstrip().split("|", 1)
        _G.update(copy.deepcopy(_SNAP)); a = ap.parse_args(_ARGV + shlex.split(_va))
        import types as _types; base_iref = _types.MethodType(type(sm).iref, sm)          # the RES reference must read the restored sm
        AGG = [dict(i=RN.index(z), dv=float(sp_.split(":")[1]), sh=float(sp_.split(":")[2]), tt=float(sp_.split(":")[3]), tm=0.0, done=False)
               for sp_ in a.agg for z in sp_.split(":")[0].split(",") if z in RN]
        o = sm.run(a.tend, resume=sm.fork_state)
        with open(os.path.join(HERE, "sweep", f"cal_{_vt}.log"), "w", encoding="utf-8") as _lf:
            print(f"variant {_vt} of fork r {a.fork_at:g}: {_va}", file=_lf); _finish(o, os.path.join(HERE, "sweep", f"cal_{_vt}.npz"), _lf)
        print(f"variant {_vt} done", flush=True)
    sys.exit(0)
o = sm.run(a.tend)
for t_, m_ in casc: print(f"  {t_:7.3f} s (r {(t_ - a.t0) * a.tw if t_ < a.t0 + TC / a.tw else TC + t_ - a.t0 - TC / a.tw:6.2f} s): {m_}")
tt = o["t"]; F = [rfg(x) for x in tt]
for g in ("N", "S", "O"): o[f"RF_{g}"] = np.array([f[g] for f in F])
_pvsave(o, print)
out = a.out or os.path.join(HERE, f"out_rp_{os.path.basename(a.work)}.npz")
from rms_sim import VB
np.savez_compressed(out, buses=np.array(C["buses"]), units=np.array([u["name"] for u in C["units"]]), res=np.array([r["name"] for r in C["res"]]),
                    Vlf=np.array([C["Vlf"][b] * VB for b in C["buses"]]), **o)   # same layout as rms_sim.py
print("written", out)
