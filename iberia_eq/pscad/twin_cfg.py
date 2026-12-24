"""Calibrated twin set-up shared by dip_opt.py and bench_twin.py (RUNLOG S34 sec 153: one source, so the benchmark and the
optimiser cannot drift apart). BASE0: network calibration; CL: closed-loop relays + record-driven excitation (exc=1, needed for
the ka. / vrmax. keys); RT: named relays at their report times (Table 3-3); ENV: environment fullnet_swing needs."""
BASE0 = "catls=0.25,ptdg=1073,ccl=165,xew=15"
CL = "exc=1,relay=1,rfix=1,rfixtol=0.3,aggcl=1,cl=1,rpre=1,dsoshed=1,fnet=1,excka=0.03,vrclip=1"   # S34 sec 173: vrclip (record VR clipped at the built ceiling; old code hid VR moves while the noisy estimate sat above 6.03) + excka refit 0.03 (UEL pairs A -12.0/-12.3 vs PSCAD -9.8/-12.1, rms 9.4/8.5; ceiling lever +0.7 vs PSCAD v43 ~0)   # S34 sec 158: excka 0.1 fits the PSCAD UEL pairs (uel_calib.py: twin -10.9 vs PSCAD -9.8 kV)   # S34 sec 154: dsoshed as built (Main.f DSQa_<bus> = -Qdso x M_ES); twin was 20-30 kV high after r 82 without it
RT = ("rt.R2_Badajoz4a=76.443,rt.R3_Badajoz4b=76.82,rt.R4_Badajoz5b1=77.52,rt.R6_Sevilla=77.78,rt.R5_Segovia=77.94,"
      "rt.R7_BadajozTS3=78.36,rt.R8_Caceres=78.41,rt.R9_Cadiz=78.68,rt.R10_Malaga=78.846,rt.R11_Cuenca=78.951")
ENV = {"SCO_P0TOL": "0.06", "SCO_LF": "catsplit_lf_ls25.json", "EXC_REF_SET": "xew=15",
       "PSCAD_RUNS": r"C:\PSCAD_work\claude-main\v2_runs", "PSCAD_WORK": r"C:\PSCAD_work\claude-main"}   # sec 173: run folders (a bare shell lacks them)

def chain_keys(run):
    """S36 sec 26: the twin keys of the run's own build (best_chain.json chains[<prefix>].twin, e.g. v68 -> tieadj=1,catfr=0.5,nfr=0.5,
    cew=2.18 + cores). Without them the twin replays a v49+ record on the v38 France network (ties x2, L_CEW 16 ohm instead of 34.9):
    refit J 7.41 -> 3.11 on v68gw4S1Y6k3ec. Longest matching chain prefix wins; '' if none. Env TWIN_NOCHAIN=1 turns it off."""
    import json, os, re
    if os.environ.get("TWIN_NOCHAIN") == "1": return ""
    C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "best_chain.json"), encoding="utf-8"))["chains"]
    ks = [k for k in C if re.match(re.escape(k) + r"(?![0-9])", run)]
    return C[max(ks, key=len)].get("twin", "") if ks else ""
