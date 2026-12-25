r"""Do sequence numbers order PSCAD's electrical component code? (claude-sld, S36-sld sec 13; build-only probe)
usage: python zseq_probe.py <in v2.pscx (manual sequence)> <source build dir> <out v2.pscx> [--page Main]
In an automatic or manual build the electrical components that write code (varrlc, pi_section, transformer saturation, node
labels that measure a voltage) all carry z = 1 and PSCAD orders them by position. This gives the k-th such block of the source
build's Main.f the number k (1..N) and shifts every other sequence number >= 1 by N, so the control order is unchanged.
Build and compare Main.f with the source build: same order of the '1:' blocks = sequence numbers control them."""
import sys, os, re, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pscx as X
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("src_build"); ap.add_argument("out"); ap.add_argument("--page", default="Main")
A = ap.parse_args()
F = open(os.path.join(A.src_build, "Main.f"), encoding="latin-1").read()
blocks = []                                                  # (defn, name, component id or None) of each '1:' block, in order
for m in re.finditer(r"^! 1:\[([\w-]+)\][^'\n]*'([^']*)'(.*?)(?=^! -?\d+:\[|\Z)", F, re.M | re.S):
    cid = re.search(r"COMPONENT_ID\(ICALL_NO,(\d+)\)", m.group(3)); blocks.append((m.group(1), m.group(2), cid.group(1) if cid else None))
case = X.Case(A.inp); us, ws = case.items(A.page); ids = {u["id"] for u in us}
def find(d, nm, cid):
    if cid and cid in ids: return cid
    c = [u for u in us if u["defn"] == "master:" + d and u["P"].get("Name") == nm and (d != "nodelabel" or u["P"].get("MeasV") == "1")]
    return c[0]["id"] if len(c) == 1 else None
want, skip = {}, []
for d, nm, cid in blocks:
    i = find(d, nm, cid)
    if i is None: skip.append(f"{d} {nm}"); continue
    want.setdefault(i, len(want) + 1)
N = len(want); print(f"{len(blocks)} electrical code blocks, {N} components numbered; ambiguous blocks left at z 1+N: {skip}")
a, b, pg = case.page(A.page); new = pg; moved = 0
for u in us:
    h = re.match(r"<User [^>]*>", u["raw"]).group(0); z = int(X.attr(h, "z"))
    if u["id"] in want: z2 = want[u["id"]]
    elif z >= 1 and z != 1: z2 = z + N
    elif z == 1: z2 = z + N
    else: continue
    h2 = re.sub(r' z="-?\d+"', f' z="{z2}"', h, count=1); new = new.replace(u["raw"], h2 + u["raw"][len(h):], 1); moved += 1
open(A.out, "w", encoding="utf-8").write(case.T[:a] + new + case.T[b:]); print(f"renumbered {moved}; written {A.out}")
