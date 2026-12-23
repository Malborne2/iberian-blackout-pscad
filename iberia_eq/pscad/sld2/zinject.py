r"""Copy the source build's block sequence numbers (z, written by PSCAD when the built source case is saved: build_probe.py --save)
onto the same components (same ids) of a readable case, so each module page evaluates its blocks, and breaks its feedback loops,
in the source's order (S36 sec 6).  usage: python zinject.py <saved source .pscx> <readable .pscx> [<out .pscx>]"""
import re, sys
S = open(sys.argv[1], encoding="utf-8").read(); A = sys.argv[2]; O = sys.argv[3] if len(sys.argv) > 3 else A
M = re.search(r'<Definition [^>]*name="Main"[^>]*>.*?</Definition>', S, re.S).group(0)
Z = dict(re.findall(r'<User [^>]*? id="(\d+)"[^>]*? z="(-?\d+)"', M))
T = open(A, encoding="utf-8").read(); n = [0]
def f(m):
    h = m.group(0); i = re.search(r' id="(\d+)"', h).group(1)
    if i in Z and Z[i] != "-1": n[0] += 1; return re.sub(r' z="-?\d+"', f' z="{Z[i]}"', h, count=1)
    return h
T = re.sub(r'<User [^>]*>', f, T); open(O, "w", encoding="utf-8").write(T); print("z set on", n[0], "components")
