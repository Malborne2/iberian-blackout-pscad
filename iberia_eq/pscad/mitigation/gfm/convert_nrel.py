r"""Convert the NREL Kenyon PSCAD 4.6.3 library and 9-bus case to PSCAD 5.1 format by loading and saving them in PSCAD (NREL_COMPARISON.md).

usage: python iberia_eq/pscad/mitigation/gfm/convert_nrel.py C:\PSCAD_work\claude-main\nrel_conv
The folder holds copies of Kenyon_Library.pslx and 9_Bus_Zero_Inertia.pscx (from fetch_nrel.py). Writes Kenyon_Library_51.pslx and nine_bus_51.pscx there.
The NREL files are not committed (no licence file)."""
import os, sys, time
import mhi.pscad
W = os.path.abspath(sys.argv[1])
pscad = mhi.pscad.launch(minimize=True, splash=False, timeout=90)
try:
    if not pscad.licensed():
        c = pscad.get_available_certificates(); c = next(iter(c.values())) if isinstance(c, dict) else c[0]; pscad.get_certificate(c)
    pscad.load(os.path.join(W, "Kenyon_Library.pslx")); pscad.load(os.path.join(W, "9_Bus_Zero_Inertia.pscx"))
    print(pscad.projects())
    lib = pscad.project("Kenyon_Library"); lib.save_as(os.path.join(W, "Kenyon_Library_51.pslx"))
    case = pscad.project("9_Bus_Zero_Inertia"); case.save_as(os.path.join(W, "nine_bus_51.pscx"))
    print("saved", os.listdir(W))
finally:
    pscad.quit()
