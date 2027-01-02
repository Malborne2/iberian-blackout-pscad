"""Signal numbering of a record in the order of the CALLs in Main.f, from the record's own v2.infx (RUNLOG sec 256).
The order in <case>/v2.map is right only if the map belongs to the same build as the record: a chain that rebuilds one case folder per
stage (v112fa2: b1, b, c) renumbers its units each time. Returns map-like text, so a script can use it in place of v2.map."""
import os, re
def mp(rec, case):
    f = os.path.join(rec, "v2.infx")
    if not os.path.exists(f): return open(os.path.join(case, "v2.gf81_x86", "v2.map"), encoding="latin-1").read()
    o = {}
    for a, i in re.findall(r'name="(Main\(0\)\\\w+\(\d+\)):[^"]*" index="(\d+)"', open(f, encoding="latin-1").read()): o[a] = min(o.get(a, 10 ** 9), int(i))
    return "\n".join(f'Path="{a}:' for a in sorted(o, key=o.get))
