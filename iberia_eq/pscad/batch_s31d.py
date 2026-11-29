r"""Calibration batch of S31 sec 28: twin bias on the 0.6 Hz north mode and the inter-area mode (two q dampers, CE).

usage: python iberia_eq\pscad\batch_s31d.py        (background; log batch_s31d.log next to this script)
Five cases, all from C:\PSCAD_work\v5c_q2 (v5c with Nqaxw 2) + gate_gov.py + the design applied by apply_design_pscad.py
(design vs case EMPTY) + HVDC-block compare 43.160 -> 12.0 (set_live.py): cold 20 s, settle 0-12 s, 1,000 MW
ring-down 12-20 s (replay logic from 21 s), snapshot 11.5 s. run_v2.py checks (sec 28) on by default: pre-release
balance at 4.85 s (stop only on gross offsets), spread > 0.5 Hz twice, or growth for 3 s above 0.25 Hz.
Twin predictions (rms_modes --eq locked --fmax 6, case v5c_q2) recorded before the launch:
  v6g   design d2                                0.595 Hz sigma +0.069; IA 0.199 Hz 3.42 %   (sweep/modes_v6g.txt)
  v6e   v6, no G3 / M1 / M2 PSS, embedded KA 80  0.587 Hz sigma +0.166; IA 0.203 Hz 2.77 %   (sweep/v6e_base.txt)
  v6gns d2 with slow nuclear (KA 10, TA 1)       0.563 Hz sigma -0.055; IA 0.179 Hz -4.65 %  (sweep/modes_v6gns.txt)
  v6gem d2 with embedded KA 80                   0.592 Hz sigma +0.081; IA 0.204 Hz 1.62 %   (sweep/modes_v6gem.txt)
  v5cg  v5 design (v5c_q2) + governor gate       all stable; IA 0.185 Hz 3.25 %             (sweep/modes_v5c_q2_f6.txt)
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); LOG = os.path.join(HERE, "batch_s31d.log")
def log(m): open(LOG, "a", encoding="utf-8").write(time.strftime("%H:%M:%S ") + m + "\n")
RUNS = [("v6g_20s", "v6g", "0"), ("v6e_20s", "v6e", "2"), ("v6gns_20s", "v6gns", "4"), ("v6gem_20s", "v6gem", "6"), ("v5cg_20s", "v5cg", "10")]
for tag, case, cpu in RUNS:
    out = open(os.path.join(HERE, f"run_v2_{tag}.out"), "w")
    subprocess.Popen([sys.executable, os.path.join(HERE, "run_v2.py"), tag, "--work", rf"C:\PSCAD_work\{case}", "--dur", "20", "--snap", "11.5",
                      "--affinity", cpu, "--priority", "High", "--gui-affinity", "8-23"], cwd=HERE, stdout=out, stderr=subprocess.STDOUT)
    log(f"launched {tag} (C:\\PSCAD_work\\{case}, CPU {cpu})"); time.sleep(90)
log("batch launched")
