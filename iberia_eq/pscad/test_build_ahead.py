r"""S36 sec 96: offline test of the build-ahead token in solver_slots.py (no PSCAD). Three processes start together on a private slot folder
with one slot (PSCAD_SLOTS_MAX=1, no solvers in scope). Expected: one takes the slot, one the build-ahead token, the third waits; the token
holder gets the slot only after the slot holder exits; never two slot files at once.
usage: python iberia_eq\pscad\test_build_ahead.py
"""
import os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) > 1 and sys.argv[1] == "--child":
    sys.path.insert(0, HERE); import solver_slots as S
    say = lambda *x: print(f"{time.time() - float(sys.argv[3]):5.1f}s {sys.argv[2]}:", *x, flush=True)
    m = S.acquire_or_prebuild("bt_" + sys.argv[2], poll=1, log=say); say("mode", m)
    if m == "pre":
        time.sleep(2); say("built"); S.acquire("bt_" + sys.argv[2], poll=1, log=say); S.drop_pre(); say("slot after build")
    time.sleep(6); say("exit"); sys.exit(0)
d = tempfile.mkdtemp(prefix="slots_test_"); env = dict(os.environ, PSCAD_SLOTS=d, PSCAD_SLOTS_MAX="1", PSCAD_SLOTS_SCOPE=r"C:\no_such_dir\*")
t0 = str(time.time()); P = [subprocess.Popen([sys.executable, __file__, "--child", n, t0], env=env) for n in "ABC"]; time.sleep(0.2)
peak = 0
while any(p.poll() is None for p in P):
    peak = max(peak, sum(f.endswith(".slot") for f in os.listdir(d))); time.sleep(0.2)
print(f"peak slot files {peak} (must be 1); exit codes {[p.returncode for p in P]}"); sys.exit(0 if peak == 1 else 1)
