r"""Build a patched copy of a case without running it, to read its generated code (liveness of a patch before a snapshot restart).
usage: python build_check.py <source case> <new folder> "patch_x.py --a 1 --b 2" ...        (the source is not changed)"""
import os, shutil, subprocess, sys
import mhi.pscad
here = os.path.dirname(os.path.abspath(__file__)); src, dst = sys.argv[1], sys.argv[2]
if os.path.exists(dst): sys.exit("check folder exists already")
shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.out", "*.psout", "*.snp", "run_v2.lock", ".variant_done", "*.exe", "*.o", "SCREENING_ONLY"))
for p in sys.argv[3:]:
    name, *args = p.split()
    r = subprocess.run([sys.executable, os.path.join(here, name), "--pscx", os.path.join(dst, "v2.pscx"), *args], capture_output=True, text=True); print(r.stdout[-2500:], r.stderr[-800:])
    if r.returncode: sys.exit(f"{name} failed")
os.environ["PATH"] = os.path.join(dst, "v2.gf81_x86") + os.pathsep + os.environ["PATH"]
pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=60)
try:
    if not pscad.licensed():
        c = pscad.get_available_certificates(); c = next(iter(c.values())) if isinstance(c, dict) else c[0]; pscad.get_certificate(c)
    pscad.load(os.path.join(dst, "v2.pscx")); prj = pscad.project("v2"); prj.build()
    print("errors:", [str(m.text) for m in prj.messages() if str(getattr(m, "status", "")).lower() == "error"][:5])
finally:
    pscad.quit()
