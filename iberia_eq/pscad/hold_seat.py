"""S36 sec 105: hold a solver seat for a priority chain (e.g. while a run is stopped to give its seat to the chain).
Writes <slots>\\reserve_<name> and a placeholder <pid>.slot (seen also by runs started before sec 105), then waits until a run whose
work folder starts with <name> holds a slot, or --minutes pass, and exits (the placeholder goes with it).
usage: python hold_seat.py v76p4n [--minutes 30]"""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import solver_slots as s
ap = argparse.ArgumentParser(); ap.add_argument("name"); ap.add_argument("--minutes", type=float, default=30); A = ap.parse_args()
nm = A.name.lower(); mine = os.path.join(s.DIR, f"{os.getpid()}.slot")
if s._lock():
    try: s.reserve(nm, A.minutes); open(mine, "w", encoding="utf-8").write(f"RESERVED {nm}")
    finally: s._unlock()
print(f"seat held for {nm}", flush=True); t0 = time.time()
try:
    while time.time() - t0 < 60 * A.minutes:
        took = [d for p, d in s._slots().items() if p != os.getpid() and any(x.startswith(nm) for x in d.lower().split(os.sep))]
        if took and not os.path.exists(os.path.join(s.DIR, f"reserve_{nm}")): print("taken over by", took[0], flush=True); break
        time.sleep(2)
finally:
    try: os.remove(mine)
    except OSError: pass
