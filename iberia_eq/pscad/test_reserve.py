"""S36 sec 105: offline test of the priority-chain seat reservation (private slot folder, cap 1). PASS: an other run cannot take the
reserved seat; the chain's next stage (name prefix) takes it at once; a non-priority release leaves no reservation."""
import os, subprocess, sys, shutil, time
D = r"C:\PSCAD_work\solver_slots_tres"; shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
open(os.path.join(D, "PRIORITY"), "w").write("chainx\n"); open(os.path.join(D, "MAX"), "w").write("1")
env = dict(os.environ, PSCAD_SLOTS=D, PSCAD_SLOTS_SCOPE=r"C:\nowhere\*")
def run(bd, to): return subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, r'{os.path.dirname(os.path.abspath(__file__))}'); import solver_slots as s; "
                                       f"ok = s.acquire(r'{bd}', timeout={to}, poll=1); print('TOOK' if ok else 'NONE')"], env=env, capture_output=True, text=True).stdout
r1 = run(r"C:\x\chainxk\v2.gf81_x86", 5); res1 = [f for f in os.listdir(D) if f.startswith("reserve_")]
r2 = run(r"C:\x\other\v2.gf81_x86", 4)
r3 = run(r"C:\x\chainxkg\v2.gf81_x86", 5); res3 = [f for f in os.listdir(D) if f.startswith("reserve_")]
open(os.path.join(D, "PRIORITY"), "w").write("")
r4 = run(r"C:\x\other\v2.gf81_x86", 5)
ok = "TOOK" in r1 and res1 == ["reserve_chainx"] and "NONE" in r2 and "reserved seat" in r3 and "TOOK" in r4
print(r1, res1, r2, r3, res3, r4, sep="\n"); print("RESERVE TEST PASS" if ok else "RESERVE TEST FAIL"); shutil.rmtree(D, ignore_errors=True)
