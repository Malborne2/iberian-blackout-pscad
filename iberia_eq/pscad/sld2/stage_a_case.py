r"""Reconstruct the case that ran the cold stage A of a build_rt.py build (claude-sld, S36).

build_rt.py runs stage A (cold, t 0 -> 12.05 s, snapshot <name>a) and then writes the stage-B values into the same case (relay
thresholds from the cold stage, stage-B Q-hold gains, Granada relay). The case left in the work folder is therefore the stage-B
case. This script takes it back to stage A: every value that build_v<name>.log sets after "launched <name>a" gets the value the
log set before that line; a value without an earlier set in the log is taken from the build's source case (make_replay's
"variant ... from <folder>"). Every restored value is printed with its origin.
usage: python stage_a_case.py <build log> <stage-B case v2.pscx> <out v2.pscx> [--src <source case v2.pscx>]"""
import sys, re, ast, collections, argparse
ap = argparse.ArgumentParser(); ap.add_argument("log"); ap.add_argument("case"); ap.add_argument("out"); ap.add_argument("--src"); A = ap.parse_args()
L = open(A.log, encoding="utf-8", errors="replace").read().splitlines()
k_a = next(i for i, l in enumerate(L) if re.search(r"launched v\w+a \(attempt", l))
SET = re.compile(r"(\w+): (\d+) instance\(s\) matching (\{.*?\}) set (\{.*\})")
def sets(lines):
    out = collections.OrderedDict()
    for l in lines:
        m = SET.search(l)
        if not m: continue
        d, n, match, kv = m.group(1), int(m.group(2)), ast.literal_eval(m.group(3)), ast.literal_eval(m.group(4))
        for k, v in kv.items(): out[(d, tuple(sorted(match.items())), k)] = (v, n)
    return out
pre, post = sets(L[:k_a]), sets(L[k_a:])
T = open(A.case, encoding="utf-8").read(); S = open(A.src, encoding="utf-8").read() if A.src else None
a0 = T.find('<Definition classid="UserCmpDefn" name="Main"'); a1 = T.find("</Definition>", a0)
def instances(txt, defn, match):
    b0 = txt.find('<Definition classid="UserCmpDefn" name="Main"'); b1 = txt.find("</Definition>", b0)
    for m in re.finditer(rf'<User [^>]*defn="v2:{defn}"[^>]*>.*?</User>', txt[b0:b1], re.S):
        P = dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', m.group(0)))
        if all(P.get(k) == v or (k in P and _num(P[k]) == _num(v)) for k, v in match): yield b0 + m.start(), b0 + m.end(), P
def _num(v):
    try: return float(v)
    except ValueError: return v
edits = []; bad = 0
for (d, match, k), (v_post, n) in post.items():
    if (d, match, k) in pre: v, origin = pre[(d, match, k)][0], "log before stage A"
    elif S is not None:
        got = [P.get(k) for s, e, P in instances(S, d, match)]
        if len(got) != n: print(f"FAIL {d} {dict(match)} {k}: {len(got)} instances in the source case, log says {n}"); bad += 1; continue
        v, origin = got[0], "source case"
    else: print(f"FAIL {d} {dict(match)} {k}: no earlier value in the log and no --src"); bad += 1; continue
    found = list(instances(T, d, match))
    if len(found) != n: print(f"FAIL {d} {dict(match)} {k}: {len(found)} instances in the case, log says {n}"); bad += 1; continue
    for s, e, P in found:
        if P.get(k) != v_post and _num(P.get(k)) != _num(v_post): print(f"note {d} {dict(match)} {k}: case has {P.get(k)}, last log set {v_post}")
        edits.append((s, e, k, v))
    print(f"{d:10s} {str(dict(match)):24s} {k:9s} stage B {v_post:>9s} -> stage A {v:>9s}  ({origin})")
for s, e, k, v in sorted(edits, key=lambda t: -t[0]):
    blk = T[s:e]; nb = re.sub(rf'(<param name="{k}" value=")[^"]*(")', rf"\g<1>{v}\g<2>", blk, count=1)
    if nb == blk and f'name="{k}" value="{v}"' not in blk: print(f"FAIL param {k} not found"); bad += 1
    T = T[:s] + nb + T[e:]
open(A.out, "w", encoding="utf-8").write(T)
print(f"{len(edits)} values restored to stage A; written {A.out}")
sys.exit(1 if bad else 0)
