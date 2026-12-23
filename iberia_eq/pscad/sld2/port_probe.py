r"""Ask PSCAD where it sees components and their ports (claude-sld, S36 build diagnosis).
usage: python port_probe.py <work folder> <canvas> <iid> [<iid> ...]"""
import sys, os, time, atexit
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mhi.pscad
from pscad_licence import ensure_licence
WORK, CANVAS, IIDS = sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]]
pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=120); atexit.register(lambda: pscad.quit())
ensure_licence(pscad, lambda *m: None)
pscad.load(os.path.join(WORK, "v2.pscx")); prj = pscad.project("v2"); cv = prj.canvas(CANVAS)
print("canvas size", cv.size if not callable(cv.size) else cv.size())
for i in IIDS:
    c = prj.component(i) if hasattr(prj, "component") else cv.component(i)
    print(i, c.defn_name, "loc", c.location, "ports", {k: (v.location if hasattr(v, "location") else v) for k, v in (c.ports().items() if hasattr(c.ports(), "items") else enumerate(c.ports()))})
