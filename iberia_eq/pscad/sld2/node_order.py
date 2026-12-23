r"""Node order of a PSCAD build (claude-sld, S36): the node names of Main.dta in the order of their numbers (base names, one per
line). gen.py SLD_NODEORDER=<file> writes Main in that order so that the readable case gets the same node numbering (and the
same network-matrix fill-in, i.e. the same solver speed) as the source build.
usage: python node_order.py <build folder v2.gf81_x86> > order.txt"""
import sys, os
m = {}
for l in open(os.path.join(sys.argv[1], "Main.dta"), encoding="utf-8", errors="replace"):
    if "//" in l and l.strip()[:1].isdigit():
        t = l.split("//")[0].split(); c = l.split("//")[1].split()
        for k in range(2):
            if k < len(t) and t[k].isdigit() and k + 1 < len(c): m[int(t[k])] = c[k + 1].split("(")[0]
seen = []
for k in sorted(m):
    if m[k] not in seen: seen.append(m[k])
print("\n".join(seen))
