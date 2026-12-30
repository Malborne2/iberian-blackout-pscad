r"""Stage-C variants (r 76 -> 84.5) of a staged real-time base, in the twin's parameter form (S31 sec 84).

usage: python iberia_eq\pscad\make_stagec.py --base v14 --cpus 19,20,21,22 --spec FILE [--dry]
FILE lines (one variant each, '#' comments):  <name> | key=value ...   keys (all optional; base value kept when absent):
  agg1=dV:share:Tt  agg2=dV:share:Tt  agg3=dV:Tt   zone-aggregate OV stages, dV over each aggregate's own pre-event V (the
                    base's stage-A value, read from build_<base>.log); share3 = 1 - share1 - share2 (twin cma_cascade form)
  nuc=G2:G1:G3      nuclear under-frequency [Hz] (P0 1045 / 660 / 1692 = G2 / G1 / G3 in the twin)
  oos=deg           out-of-step angle (live compare X, base 120)
  gra=kV            Granada (event 3) relay threshold, absolute kV at GRA
  alpha=a           load P voltage exponent of the zone loads (patch_alpha.py, base 0.8; S34c sec 58), apply from b1 (r 0)
  unlate=s@r0       unnamed Table 3-1 losses at r >= r0 with uscale s (patch_unscale.py; S34b sec 42)
  unskip=j,..       with unlate: these UN<j> stay 0 (S36 sec 13: unskip=23, the 165 MW CCGT already tripped as G7, owner 2026-12-23)
  ctrip=share:V:T   capacitor-bank OV trip in the DSO shunts (patch_captrip; sec 171)
  core=ES:PT:knee:xair  transformer-core saturation on the load buses, GVA Spain / Portugal, knee flux pu, air-core pu (patch_core; sec 194)
  tforce=Sbase:r,.. named plants forced at report time r, relay threshold kept (sec 155, as v38gk3e)
  rforce=Sbase:r,.. named plants forced at report time r (Tforce, relay parked; S34 sec 25)
  graf=r            Granada forced at report time r (Tforce 12 + r, relay parked; S34 sec 14). Use instead of gra
  tsoq=ZONE=Mvar,.. shunt trim per zone (+ capacitive), from b1: after the Q-hold sample it moves the level (sec 216)
  trel=Sbase:s,..   named-relay measuring lag (sec 202)
  hyst=0.05         overvoltage relays of single plants reset at (1 - hyst) x threshold when Tt1 >= 0.45 s (patch_hyst; sec 202); 0.05:z3 = also the zones' stage 3 (sec 203)
  hyplain=Sbase,..  single plants whose relay has no hysteresis (sec 208)
  rtt=Sbase:s,..    named-relay stage-1 delays (S32 sec 17, relay_offline_thr.py --delay)
  rvt=Sbase:pu,..   named-relay stage-1 thresholds (sec 122: report trip times, relay_report_thr.py)
  drs=d1:d2         DRS beat / return angles (live compares, base 170 / 90; patch_drs.py builds only)
  krt=x:ramp        post-76 Q-hold gain multiplier and ramp [s] on G4-G7 (P0 570 / 290 / 320 / 330; Trt 88)
  trip=P0/Ptrip,..@r[;..@r]  scheduled turbine trip (SyncUnit Ttrip = 12 + r, Ptrip) of the units with these P0 (sec 112)
  xl=NAME:scale,..  scale R / L of named pi sections (sec 112: L11 = CAT-FR, L_CEW = CE source line)
  v3z=ZONE:kV:s,..  per-zone stage-3 threshold and delay (sec 204)
  hvb=r / ptdg=r    move the built HVDC-France block (r 83.960) / PT DG loss step (r 81.000); 99999 = off (S35 sec 18)
  kpss2=60          PSS gain of the Moroccan unit (sec 224)
  ce=Kw[:Ke]        CE equivalent damping (S35 sec 28): PSSK of CEW (SyncUnit P0 -795) [and CEE (P0 0)]; from b1 = from r 0.
                    (Inertia H is FROZEN in the snapshot (snap_gate): an inertia split needs a new cold stage A.)
  psstw=P0:Tw,..    PSS washout time constant of these units (patch_psstw; sec 224)
  meas=Sbase:m,..   named-relay measuring side (RES_Plant MeasSide: 0 plant terminal, 1 POI RMS; S36 Granada at GRA_TS)
  pvb=G:PVo:PVm:d1;..;d14  rooftop-PV band of [FR] Fig 4-80 + DSG driver compensation (patch_pvfig480; S36), from b1
  psslim=0.03       lower PSS limit of the Moroccan unit (patch_psslim; sec 225)
  macab=13.8        Strait cable charging [uF] leaves Spain when BRKMA opens (patch_macable; sec 222)
  agz=ZONE:dkV,..   shift of every stage level of a zone (chain level before the event minus the --pre-from build; sec 220, shift_levels.py --zones)
  t2z=ZONE:Tt,..  per-zone stage-2 delay of the zone aggregates (sec 106: spread the simultaneous stage-2 trips)
  sync=P0:K=V/K=V;..    per-unit SyncUnit values (S36 sec 61; P3)
  uset=K=V:K=V:..;..  SyncUnit values on the unit(s) matched by the first K=V (e.g. V0=1.01971)
  res=Sbase:K=V/K=V;..  per-plant RES_Plant values (S36 sec 50; the v78 measure switches)
  vmin=pu           every RES overvoltage threshold (named plants and zone stages, Vt1-Vt3) raised to at least this value (Part II, P5)
  tmin=s            every RES overvoltage delay (Tt1-Tt3) raised to at least this value (Part II, P5c)
  pat=SCRIPT.py:--a=1,--b=2   any other patch script on the variant's case (';' between several; Part II measures)
  kiq=P0,P0,..:v  kdrp=P0,..:v  kgov=P0,..:v  pss=P0,..:v   SyncUnit Kiq / Kdrp / Kgov / PSSK (sec 103, 118) on these P0; P0 'emb' =
                    the embedded units E1-E3 (1520, 760, 1035, 621, 414, 535); Kiq 0 = pure AVR from r 76 (Q-hold loop frozen)
Each variant: stage_variant.py --from c (restart from <base>b.snp at t 88 = r 76), one CPU each, in parallel.
Values only (module parameters and live compares); the snapshot stays valid (skill P10.4).
BASELINE_stagec.txt (S32 sec 25): every spec line must carry the accepted stage-C keys listed there, or name them in drop=.
"""
import argparse, hashlib, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import snap_gate, json
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--cpus", required=True); ap.add_argument("--spec", required=True)
ap.add_argument("--dry", action="store_true"); ap.add_argument("--snapbase"); ap.add_argument("--only", help="sec 116: run only this variant of the spec (queue jobs)"); ap.add_argument("--from", dest="frm", default="c", choices=("b1", "b2", "c", "c1", "c2"), help="sec 91: b2 = restart at r 55; sec 112: c1 = r 76-80 + snapshot, c2 = r 80-82.5 from --snapbase c1")
ap.add_argument("--dur-c", help="end time t [s] of stage C (stage_variant default 96.5)")
ap.add_argument("--through", action="store_true"); ap.add_argument("--pre-from", help="sec 91: build whose log holds the aggregate pre-event values (variant bases: the original build, e.g. v17)"); a = ap.parse_args()
blog = open(os.path.join(HERE, f"build_{a.pre_from or a.base}.log"), encoding="utf-8", errors="replace").read()
PRE = {m.group(1): float(m.group(3)) for m in re.finditer(r"aggregate Sbase ([\d.]+) at (\S+): pre ([\d.]+)", blog)}
ZSB = {m.group(2).rstrip(":"): m.group(1) for m in re.finditer(r"aggregate Sbase ([\d.]+) at (\S+): pre ([\d.]+)", blog)}
if len(PRE) != 10: sys.exit(f"{len(PRE)} aggregate pre-event values in build_{a.base}.log (expected 10)")
cpus = a.cpus.split(","); procs = []
# S32 sec 25 (claude-mac): accepted stage-C state. A spec line must carry every BASELINE_stagec.txt key or list it in drop=.
BASE = {l.split("|")[0].strip(): l.split("|")[1].strip() for l in open(os.path.join(HERE, "BASELINE_stagec.txt"), encoding="utf-8")
        if l.strip() and not l.startswith("#")}
for k, ln in enumerate(l for l in open(a.spec, encoding="utf-8") if l.strip() and not l.startswith("#")):
    name, kv = (x.strip() for x in ln.split("|", 1)); P = dict(x.split("=", 1) for x in kv.split())
    if a.only and name != a.only: continue
    drop = set(P.pop("drop", "").split(",")) - {""}
    miss = [k_ for k_ in BASE if k_ not in P and k_ not in drop]
    if miss: sys.exit(f"{name}: spec leaves out accepted stage-C keys {miss} (BASELINE_stagec.txt, RUNLOG S32 sec 25): add them, "
                      f"or write drop={','.join(miss)} on the line if leaving them out is the test")
    for k_ in BASE:
        if k_ in P and P[k_] != BASE[k_]: print(f"{name}: {k_}={P[k_]} deviates from the baseline {BASE[k_]}")
    if drop: print(f"{name}: baseline keys dropped on purpose: {sorted(drop)}")
    sets, live = [], []
    if any(x in P for x in ("agg1", "agg2", "agg3")):
        d1, s1, t1 = (float(x) for x in P["agg1"].split(":")); d2, s2, t2 = (float(x) for x in P["agg2"].split(":")); d3, t3 = (float(x) for x in P["agg3"].split(":"))
        for sb, pre in PRE.items():
            sets.append(f"RES_Plant|Sbase={sb}|Nsub=3,Vt1={(pre + d1) / 400:.4f},Tt1={t1:g},Share1={s1:.4f},Vt2={(pre + d2) / 400:.4f},Tt2={t2:g},"
                        f"Share2={s2:.4f},Vt3={(pre + d3) / 400:.4f},Tt3={t3:g},Share3={max(0.0, 1 - s1 - s2):.4f}")
    if "nuc" in P:
        for p0, hz in zip(("1045", "660", "1692"), P["nuc"].split(":")): sets.append(f"SyncUnit|P0={p0}.0|Wuf={2 * 3.14159265 * float(hz):.3f}")
    if "krt" in P:
        x, rp = (float(v) for v in P["krt"].split(":"))
        for p0 in ("570", "290", "320", "330"): sets.append(f"SyncUnit|P0={p0}.0|Krt1={x - 1:g},IRmp={1 / rp:.4f}")
    for k_ in ("kiq", "kdrp", "kgov", "pss", "ka"):             # sec 103: Catalonia split tests; sec 118: pss = PSSK; S34c sec 109: ka = exciter KA
        if k_ in P:
            ps, v_ = P[k_].split(":"); ps = ps.replace("emb", "1520,760,1035,621,414,535")
            for p0 in ps.split(","): sets.append(f"SyncUnit|P0={float(p0)}|{ {'kiq': 'Kiq', 'pss': 'PSSK', 'ka': 'KA'}.get(k_, k_.capitalize()) }={v_}")
    if "sync" in P:                                             # S36 sec 61: per-unit SyncUnit values, P0:K=V/K=V;P0:... (P3: Kdrp / Kiq of G2, G6, G7)
        for e_ in P["sync"].split(";"):
            p0_, kv_ = e_.split(":", 1); sets.append(f"SyncUnit|P0={float(p0_)}|" + kv_.replace("/", ","))
    if "uset" in P:                                             # paper 2026-12-27: SyncUnit values matched by any parameter, K=V:K2=V2:..;.. (two units share P0 760: match V0)
        for e_ in P["uset"].split(";"):
            m_, *kv_ = e_.split(":"); sets.append(f"SyncUnit|{m_}|" + ",".join(kv_))
    if "const" in P:                                            # paper 2026-12-30 (v112): master:const values by name, NAME:value;.. (small-PV v0 and gain)
        for e_ in P["const"].split(";"):
            nm_, v_ = e_.split(":"); sets.append(f"master:const|Name={nm_}|Value={v_}")
    if "res" in P:                                              # S36 sec 50: per-plant RES_Plant values, Sbase:K=V/K=V;Sbase:... (measure switches of v78g / v78p)
        for e_ in P["res"].split(";"):
            sb_, kv_ = e_.split(":", 1); sets.append(f"RES_Plant|Sbase={sb_}|" + kv_.replace("/", ","))
    if "agz" in P:                                              # S34 sec 220: zone levels moved with the chain's own pre-event level, ZONE:dkV (agg pre values are the --pre-from build's)
        for zt in P["agz"].split(","):
            z, dk = zt.split(":"); q = PRE[ZSB[z]] + float(dk); sets.append(f"RES_Plant|Sbase={ZSB[z]}|Vt1={(q + d1) / 400:.4f},Vt2={(q + d2) / 400:.4f},Vt3={(q + d3) / 400:.4f}")
    if "psstw" in P:                                            # S34 sec 224: PSS washout time constant [s], P0:Tw (a 10 s washout passes the frequency decline and parks the PSS on its limit)
        for zt in P["psstw"].split(","): p0, tw_ = zt.split(":"); sets.append(f"PATCH|patch_psstw.py|--p0 {float(p0):g} --tw {float(tw_):g}")
    if "hvb" in P: sets.append(f"master:compare|X=95.960|X={12.0 + float(P['hvb']):.3f}")   # S35 sec 18: HVDC France block (build_v2 event 51, r 83.960); 99999 = off (mitigation, C6)
    if "ptdg" in P: sets.append(f"master:compare|X=93.000|X={12.0 + float(P['ptdg']):.3f}")  # S35 sec 18: PT DG loss 1,073 MW (patch_ptdg, [FR] Table 3-1 ev 25, r 81.000); 99999 = off
    if "ce" in P:                                               # S35 sec 28 (owner): CE-equivalent fix from r 0 (CEW damping, CEW / CEE inertia split)
        kk = P["ce"].split(":"); sets.append(f"SyncUnit|P0=-795.0|PSSK={float(kk[0]):g}")
        if len(kk) > 1: sets.append(f"SyncUnit|P0=0.0|PSSK={float(kk[1]):g}")
    if "kpss2" in P: sets.append(f"SyncUnit|P0=4033.4|PSSK={float(P['kpss2']):g}")   # S34 sec 224: PSS gain of the Moroccan unit (key pss holds one value for all its units)
    if "meas" in P:
        for sv in P["meas"].split(","): sb_, v_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|MeasSide={int(v_)}")
    if "pvb" in P:                                              # S36 (claude-main): rooftop-PV band of [FR] Fig 4-80, driver compensated
        g_, o_, m_, ds_ = P["pvb"].split(":"); sets.append(f"PATCH|patch_pvfig480.py|--g {float(g_):g} --pvo {float(o_):g} --pvm {float(m_):g} --dsg={ds_.replace(';', ',')}" + (" --carry" if "pvbc" in P else ""))
    if "psslim" in P: ll_, km_ = (P["psslim"].split(":") + [""])[:2]; sets.append(f"PATCH|patch_psslim.py|--ll {float(ll_):g}" + (f" --kmin {float(km_):g}" if km_ else ""))   # S36 sec 40: ll[:kmin]   # S34 sec 225: lower PSS limit of the Moroccan unit
    if "t2z" in P:                                              # sec 106: per-zone stage-2 delay, ZONE:Tt,ZONE:Tt (after the agg keys)
        for zt in P["t2z"].split(","):
            z, tt = zt.split(":"); sets.append(f"RES_Plant|Sbase={ZSB[z]}|Tt2={float(tt):g}")
    if "v3z" in P:                                              # S34 sec 204: per-zone stage-3 threshold [kV] and delay, ZONE:kV:s (after the agg keys)
        for zt in P["v3z"].split(","): z, kv_, tt = zt.split(":"); sets.append(f"RES_Plant|Sbase={ZSB[z]}|Vt3={float(kv_) / 400:.4f},Tt3={float(tt):g}")
    if "rvt" in P:                                              # sec 122: named-relay stage-1 thresholds Sbase:pu (relay_report_thr.py)
        for sv in P["rvt"].split(","):
            sb_, v_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|Vt1={float(v_):.4f}")
    if "kpf" in P:                                              # S34 sec 18: RES fixed power factor Kpf (IQref = Kpf IDref) per plant, Sbase:Kpf
        for sv in P["kpf"].split(","):
            sb_, v_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|Kpf={float(v_):.4f}")
    if "uel" in P:                                              # S34 sec 18: SyncUnit under-excitation limit P0:Uelq:Kuel (DVR += Kuel max(Uelq - Q, 0))
        for sv in P["uel"].split(","):
            p0_, uq_, ku_ = sv.split(":"); sets.append(f"SyncUnit|P0={float(p0_)}|Uelq={float(uq_):.4f},Kuel={float(ku_):g}")
    if "rtt" in P:                                              # S32 sec 17 (claude-mac): named-relay stage-1 delays Sbase:s
        for sv in P["rtt"].split(","):
            sb_, v_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|Tt1={float(v_):g}")
    if "tsoq" in P: sets.append(f"PATCH|patch_tsoq.py|--dq {P['tsoq']}")   # S34 sec 216: fixed shunt trim from r 0, after the Q-hold target is sampled (t 11.5 s)
    if "trel" in P:                                             # S34 sec 202: named-relay measuring lag Sbase:s
        for sv in P["trel"].split(","): sb_, v_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|Trel={float(v_):g}")
    if "hyst" in P: sets.append(f"PATCH|patch_hyst.py|--hy {float(P['hyst'].split(':')[0]):g}" + (" --zone3" if P["hyst"].endswith(":z3") else "") + (f" --plain {P['hyplain']}" if "hyplain" in P else ""))   # S34 sec 202: relay hysteresis ([FR] p.157), no storage
    if "graf" in P: sets.append(f"RES_Plant|Sbase=394.44|Tforce={12.0 + float(P['graf']):.3f},Vt1=1.5")   # S34 sec 14: Granada forced at r, relay parked
    if "gra" in P: sets.append(f"RES_Plant|Sbase=394.44|Vt1={float(P['gra']) / 400:.4f}")   # sec 93: Granada relay threshold [kV]
    if "alpha" in P:                                            # S34c sec 58: load P voltage exponent (patch_alpha.py); from r 0 only
        sets.append(f"PATCH|patch_alpha.py|--alpha {float(P['alpha']):g}")
    if "unlate" in P:                                           # S34b sec 42: unnamed Table 3-1 losses at r >= r0, uscale (patch_unscale.py)
        sc_, r0_ = P["unlate"].split("@"); sets.append(f"PATCH|patch_unscale.py|--uscale {float(sc_):g} --from {float(r0_):g}" + (f" --skip {P['unskip']}" if "unskip" in P else ""))
    if "core" in P:                                             # S34 sec 194: transformer cores (patch_core.py), code + values, no storage
        es_, pt_, kn_, xa_ = P["core"].split(":"); sets.append(f"PATCH|patch_core.py|--es {es_} --pt {pt_} --knee {kn_} --xair {xa_}")
    if "macab" in P: sets.append(f"PATCH|patch_macable.py|--c {float(P['macab']):g}")   # S34 sec 222: Strait cable charging leaves Spain when the Morocco tie opens
    if "ctrip" in P:                                            # S34 sec 171: capacitor-bank OV trip (patch_captrip.py) share:V_pu:T_s
        sh_, v_, t_ = P["ctrip"].split(":")
        sets += [f"master:const|Name=CT_SH|Value={float(sh_):g}", f"master:const|Name=CT_V|Value={float(v_):g}", f"master:const|Name=CT_T|Value={float(t_):g}"]
    if "tforce" in P:                                           # S34 sec 155: forced trip time only (relay threshold kept), as v38gk3e carries
        for sv in P["tforce"].split(","):                        # from v38k3f: the plant trips at report time r or when its relay fires, if earlier
            sb_, r_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|Tforce={12.0 + float(r_):.3f}")
    if "rforce" in P:                                           # S34 sec 25: named plants forced at report time r (Tforce 12 + r, relay parked)
        for sv in P["rforce"].split(","):                       # Sbase:r,..  (approach B forced path; after rvt so Vt1 1.5 wins)
            sb_, r_ = sv.split(":"); sets.append(f"RES_Plant|Sbase={float(sb_):g}|Tforce={12.0 + float(r_):.3f},Vt1=1.5")
    if "xl" in P:                                               # sec 112: scale R / L (positive and zero sequence) of named pi sections
        bx = open(os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), a.base, "v2.pscx"), encoding="utf-8").read()
        for ns in P["xl"].split(","):
            nm, sc = ns.split(":"); blk = [b for b in re.findall(r'<User [^>]*defn="master:pi_section".*?</User>', bx, flags=re.S)
                                          if f'<param name="Name" value="{nm}"' in b]
            if len(blk) != 1: sys.exit(f"pi_section {nm}: {len(blk)} found")
            V = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', blk[0]))
            sets.append(f"master:pi_section|Name={nm}|" + ",".join(f"{q}={float(V[q]) * float(sc):.6g}" for q in ("Rp1", "Lp1", "Rz1", "Lz1")))
    if "trip" in P:                                             # sec 112: scheduled turbine trip (Pmech step Ptrip) of units P0 at report time r
        for grp in P["trip"].split(";"):                        # S34 sec 197: several times, P0/Ptrip,..@r;P0/Ptrip@r
            us, rr = grp.split("@")
            for up in us.split(","):
                p0, ptr = up.split("/"); sets.append(f"SyncUnit|P0={float(p0)}|Ttrip={12 + float(rr):g},Ptrip={ptr}")
    if "pat" in P:                                              # Part II campaign: generic patch, dormancy checked by the patch author
        for one in P["pat"].split(";"): sc_, ar_ = one.split(":", 1); sets.append(f"PATCH|{sc_}|" + ar_.replace(",", " "))
    for key_, par_ in (("vmin", "Vt"), ("tmin", "Tt")):         # Part II P5 / P5c: floor on every relay threshold / delay set above
        if key_ in P:
            fl_ = float(P[key_]); sets = [re.sub(par_ + r"([123])=([\d.]+)", lambda m: f"{par_}{m.group(1)}={max(float(m.group(2)), fl_):.4f}", s)
                                          if s.startswith("RES_Plant|") else s for s in sets]
    if "oos" in P: live.append(f"cmp:120={P['oos']}")
    if "drs" in P:                                              # sec 88: DRS beat / return angles (patch_drs, live compares 170 / 90)
        d1_, d2_ = P["drs"].split(":"); live += [f"cmp:170={d1_}", f"cmp:90={d2_}"]
    bad = snap_gate.check(os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), a.base, "v2.gf81_x86"), sets, os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), a.base, "v2.pscx"))
    if bad and "rep" in P:                                      # patched snapshot (owner 2026-12-28): line values the report's new build holds are
        nc_ = os.path.join(json.load(open(P["rep"]))["new_case"], "v2.pscx")   # passed here; run_v2 repeats the whole check before the solver starts
        held_ = []
        for s_ in sets:
            d_, m_, kv_ = s_.split("|")
            if d_ != "master:pi_section": continue
            base_ = snap_gate.base_values(nc_, d_, m_)
            held_ += [f"{d_}|{m_}.{k}={v}: " for k, v in (x.split("=", 1) for x in kv_.split(",")) if base_ and all(snap_gate.num(q.get(k, "")) == snap_gate.num(v) for q in base_)]
        ok_ = [b for b in bad if any(b.startswith(h) for h in held_)]; bad = [b for b in bad if b not in ok_]
        if ok_: print(f"{name}: {len(ok_)} line values left to the patched-snapshot gate (report {P['rep']})")
        # paper 2026-12-29 (screening runs, owner exemption 2026-12-28): any other FROZEN key passes only if the report is for the
        # snapshot this run restores, its old build holds the value this run's base holds, and its new build exactly the value set
        R_ = json.load(open(P["rep"]))
        if "snp" in P and R_.get("sha256") == hashlib.sha256(open(P["snp"], "rb").read()).hexdigest():
            own_ = os.path.join(os.environ.get("PSCAD_RUNROOT", r"C:\PSCAD_work"), a.base, "v2.pscx")
            def held_v(case, d, m, k): return {snap_gate.num(q.get(k, "")) for q in snap_gate.base_values(case, d, m)}
            for s_ in sets:
                d_, m_, kv_ = s_.split("|")
                if d_ in ("master:pi_section", "PATCH"): continue
                for kk_, v in (x.split("=", 1) for x in kv_.split(",")):
                    h = f"{d_}|{m_}.{kk_}={v}: FROZEN"
                    if h not in bad: continue
                    o_ = held_v(os.path.join(R_["old_case"], "v2.pscx"), d_, m_, kk_)
                    if len(o_) == 1 and o_ == held_v(own_, d_, m_, kk_) and snap_gate.num(v) not in o_ and held_v(os.path.join(R_["new_case"], "v2.pscx"), d_, m_, kk_) == {snap_gate.num(v)}:
                        bad.remove(h); print(f"{name}: {d_}|{m_}.{kk_} {o_.pop()} -> {v} left to the patched-snapshot gate (report {P['rep']})")
    if bad: sys.exit(f"{name}: snap_gate refuses (cannot act after the snapshot restore, sec 113):\n  " + "\n  ".join(bad))
    extra = [x for k_, o_ in (("snp", "--snp"), ("rep", "--patched-report"), ("screen", "--screening"), ("casebase", "--case-base")) if k_ in P for x in (o_, P[k_])] + [x for r_ in P.get("caseallow", "").split(";") if r_ for x in ("--case-allow", r_)]   # paper 2026-12-28: screening runs
    if "vtmin" in P: sets = [re.sub(r"(Vt[123])=([\d.]+)", lambda m: f"{m[1]}={max(float(m[2]), float(P['vtmin'])):.5f}", x) if x.startswith("RES_Plant|") else x for x in sets]   # paper 2026-12-30 (P5)
    cmd = [sys.executable, os.path.join(HERE, "stage_variant.py"), *extra, "--base", a.base, "--from", a.frm, "--name", name, "--cpu", cpus[k % len(cpus)]] + (["--through"] if a.through else []) + (["--dur-c", a.dur_c] if a.dur_c else []) + (["--snapbase", a.snapbase] if a.snapbase else [])
    for s in sets: cmd += ["--set", s]
    for s in live: cmd += ["--live", s]
    print(name, f"cpu {cpus[k % len(cpus)]}:", len(sets), "sets,", live)
    if not a.dry: procs.append(subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
rcs = [p.wait() for p in procs]                                 # sec 148: a refused / failed stage_variant fails make_stagec (was ignored)
if any(rcs): sys.exit(f"make_stagec: stage_variant exit codes {rcs}: see build_<variant>.log in {HERE}")
