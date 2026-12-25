r"""Wait until a PSCAD solver slot is free (S36 sec 48): blocks while N or more solver slots are busy (solver_slots.busy: live solvers + runs that hold a slot and are building).
The Educational licence allows 8 concurrent solvers; a run started as the 9th is refused ("stage: quit (limit 120 s)") and the queue runner
does not count solvers. Use as the first job of a chain:  W | 1 | - | python iberia_eq/pscad/wait_solver.py --max 8   then  B | 1 | ok:W | ...
usage: python iberia_eq\pscad\wait_solver.py [--max 8] [--poll 30] [--hold 60]
--hold: the free slot must stay free this long (a campaign run that is building has no solver yet).
"""
import argparse, subprocess, time
ap = argparse.ArgumentParser(); ap.add_argument("--max", type=int, default=8); ap.add_argument("--poll", type=int, default=30); ap.add_argument("--hold", type=int, default=60); A = ap.parse_args()
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from solver_slots import busy   # S36 sec 51: live solvers + runs holding a slot
def n(): return busy()
free_since = None
while True:
    k = n(); now = time.time()
    if k < A.max:
        free_since = free_since or now
        if now - free_since >= A.hold: print(time.strftime("%H:%M:%S"), f"solvers {k} < {A.max}: slot free"); break
    else: free_since = None
    time.sleep(A.poll)
