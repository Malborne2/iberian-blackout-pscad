r"""After a PC restart (S36 sec 95): jobs whose queue log has 'start <id>' with no later 'end <id>' and whose bash (q_<stem>_<id>.log.pid)
is not alive were cut off. A restarted queue_runner would judge them ended (exit ?) and start their dependents. This removes the dangling
'start' lines (backup <stem>.log.bak_reset), so the runner starts those jobs again from their first command. Run it only while no queue
runner is running. Prints what it resets; --dry changes nothing.
usage: python iberia_eq\pscad\queue_reset_interrupted.py [--queue <repo>\iberia_eq\pscad\queue.d] [--dry]
"""
import argparse, glob, os, re, shutil, subprocess
ap = argparse.ArgumentParser(); ap.add_argument("--queue", default=r"C:\PSCAD_work\claude-main\repo\iberia_eq\pscad\queue.d"); ap.add_argument("--dry", action="store_true"); A = ap.parse_args()
HOME = os.path.dirname(os.path.abspath(A.queue))
alive = lambda pid: str(pid) in subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True).stdout
for f in sorted(glob.glob(os.path.join(A.queue, "*.txt"))):
    stem = os.path.splitext(os.path.basename(f))[0]; lg = os.path.join(HOME, stem + ".log")
    if not os.path.exists(lg): continue
    L = open(lg, encoding="utf-8").read().splitlines(); last = {}
    for i, ln in enumerate(L):
        m = re.match(r"\S+ (start|end) +(\S+)", ln)
        if m: last[m.group(2)] = (m.group(1), i)
    cut = []
    for jid, (st, i) in last.items():
        if st != "start": continue
        try: pid = int(open(os.path.join(HOME, f"q_{stem}_{jid}.log.pid")).read())
        except (OSError, ValueError): pid = -1
        if pid > 0 and alive(pid): continue
        cut.append(i); print(f"{stem}: reset {jid} ({L[i].strip()})")
    if cut and not A.dry:
        shutil.copy(lg, lg + ".bak_reset")
        open(lg, "w", encoding="utf-8").write("\n".join(x for i, x in enumerate(L) if i not in cut) + "\n")
