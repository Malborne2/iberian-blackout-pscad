r"""Disk guard (S36 sec 68): while it runs, checks C: every 60 s; below --floor GB free it stops the run_v2 supervisors of the given tags, youngest
first, one per check, until the space is above the floor again. Stops only the listed tags (runs this agent started), by PID.
usage: python iberia_eq\pscad\disk_guard.py --floor 3 --tags v76p10kb1,v76p3kb1 [--hours 12]
"""
import argparse, re, shutil, subprocess, time
ap = argparse.ArgumentParser(); ap.add_argument("--floor", type=float, default=3.0); ap.add_argument("--tags", required=True); ap.add_argument("--hours", type=float, default=12); A = ap.parse_args()
tags = A.tags.split(","); t0 = time.time()
while time.time() - t0 < A.hours * 3600:
    free = shutil.disk_usage("C:\\").free / 1e9
    if free < A.floor:
        o = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }"], capture_output=True, text=True).stdout
        for tg in tags:                                           # youngest first = the order given
            m = [l.split("\t")[0] for l in o.splitlines() if re.search(rf"run_v2\.py\s+{re.escape(tg)}\s", l)]
            if m:
                subprocess.run(["taskkill", "/T", "/F", "/PID", m[0]], capture_output=True)
                print(time.strftime("%H:%M:%S"), f"free {free:.1f} GB < {A.floor} GB: stopped {tg} (PID {m[0]})", flush=True); break
    time.sleep(60)
