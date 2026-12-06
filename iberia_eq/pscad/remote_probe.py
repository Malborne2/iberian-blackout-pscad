r"""Can PSCAD be started and driven from this shell? (remote / SSH sessions; RUNLOG S32, agent claude-mac)

usage: python iberia_eq/pscad/remote_probe.py [--case C:/PSCAD_work/<agent>/lt6/lt6.pscx --dur 1.0]
Launches one PSCAD instance with mhi.pscad (minimised) and prints the Windows session it runs in. It then takes a
licence certificate (needed in an SSH session: PSCAD runs in session 0 and starts unlicensed). With --case it loads,
builds and runs that case for --dur s and lists the outputs. Finally it releases the certificate and quits.
Exit code 0 = PSCAD usable from this shell.
"""
import argparse, functools, os, subprocess, sys, time
print = functools.partial(print, flush=True)
ap = argparse.ArgumentParser(); ap.add_argument("--case"); ap.add_argument("--dur", type=float, default=1.0); a = ap.parse_args()
import mhi.pscad
sess = subprocess.run(["tasklist", "/FI", f"PID eq {os.getpid()}", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout.strip()
print("this process (image, pid, session name, session#, mem):", sess)
t0 = time.time()
try:
    pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=180)
except Exception as e:
    print("LAUNCH FAILED:", type(e).__name__, e); sys.exit(2)
print(f"launched in {time.time() - t0:.0f} s")
try:
    print("version:", pscad.version)
    try: print("licensed:", pscad.licensed())
    except Exception as e: print("licensed(): n/a", e)
    pid = getattr(pscad, "pid", None)
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq PSCAD.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout.strip()
    print("PSCAD processes:", out)
    if not pscad.licensed():
        cert = list(pscad.get_available_certificates().values())[0]; pscad.get_certificate(cert)
        print("certificate:", cert, "-> licensed", pscad.licensed())
    if a.case:
        print("loading", a.case); prj = pscad.load(a.case); print("loaded"); name = os.path.splitext(os.path.basename(a.case))[0]; prj = pscad.project(name)
        if pscad.settings().get("ip_address") != "127.0.0.1": pscad.settings(ip_address="127.0.0.1")   # S30 sec 25
        prj.parameters(time_duration=a.dur); print("building")
        t1 = time.time(); prj.build(); print(f"build {time.time() - t1:.0f} s, messages:", [str(m) for m in prj.messages()][-5:])
        t1 = time.time(); prj.run(); 
        while pscad.is_busy(): time.sleep(1)
        print(f"run {a.dur} s simulated in {time.time() - t1:.0f} s wall")
        out = os.path.join(os.path.dirname(a.case), name + ".gf81_x86")
        print("outputs:", sorted(f for f in os.listdir(out) if f.endswith((".out", ".psout", ".exe")))[:12])
finally:
    try: pscad.release_certificate()
    except Exception: pass
    pscad.quit(); print("quit ok")
