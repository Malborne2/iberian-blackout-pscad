r"""Build-only probe of a case in its own PSCAD (claude-sld, S36): load, build, list every message with its component, quit.
usage: python build_probe.py <work folder with v2.pscx> [--keep-build] [--save]  (--save: save the case after the build, so PSCAD
writes its sequence numbers z into it)   (writes <work>\build_messages.txt)"""
import sys, os, time, atexit
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mhi.pscad
from pscad_licence import ensure_licence
WORK = sys.argv[1]
def L(*m): print(time.strftime("%H:%M:%S"), *m, flush=True)
pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=120)
atexit.register(lambda: pscad.quit())
try:                                                       # sec 19: log this probe's own PSCAD instance (child of this python)
    import subprocess as _sp
    _pid = _sp.run(["powershell", "-NoProfile", "-Command", f"(Get-CimInstance Win32_Process -Filter \"ParentProcessId={os.getpid()} and Name='PSCAD.exe'\").ProcessId"],
                   capture_output=True, text=True, timeout=30).stdout.split()
    L("PSCAD pid", " ".join(_pid) or "?", "(parent python", os.getpid(), ")")
except Exception as _e: L("PSCAD pid unknown:", _e)
ensure_licence(pscad, L)
pscad.load(os.path.join(WORK, "v2.pscx")); prj = pscad.project("v2"); L("loaded")
prj.build(); L("built")
if "--save" in sys.argv: prj.save(); L("saved")
out = []
for m in prj.messages():
    c = getattr(m, "component", None); st = getattr(m, "status", "")
    out.append(f"[{st}] {getattr(m, 'scope', '')} {c} | {getattr(m, 'text', m)} | " + (repr({k: v for k, v in vars(m).items() if k != 'text'}) if hasattr(m, '__dict__') else repr(m)) if st == "error" else f"[{st}] {getattr(m, 'text', m)}")
open(os.path.join(WORK, "build_messages.txt"), "w", encoding="utf-8").write("\n".join(out))
L(f"{len(out)} messages; errors {sum('[error]' in o.lower() for o in out)}")
