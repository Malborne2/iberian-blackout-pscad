r"""Channel-by-channel comparison of two PSCAD records (claude-sld, S36): readable case vs original chain.
usage: python rec_compare.py <run folder A> <run folder B> [--t0 0 --t1 12.05] [--top 15]
Run folders are full paths or names under PSCAD_RUNS. Prints channels only in one record, then per channel the largest absolute
difference over [t0, t1] relative to the channel's range in A; the --top worst channels and a summary line."""
import argparse, os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); from legacy_out import load
ap = argparse.ArgumentParser(); ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--t0", type=float, default=-1e9)
ap.add_argument("--t1", type=float, default=1e9); ap.add_argument("--top", type=int, default=15)
ap.add_argument("--first", action="store_true", help="list the channels by the first sample where A and B differ at all (bit-exactness probe)")
ap.add_argument("--system", action="store_true", help="only channels not named by a module instance number (SyncUnit(4):..)")
ap.add_argument("--work-a"); ap.add_argument("--work-b", help="build folders (with v2.gf81_x86): unit channels SyncUnit(k):X etc. are renamed by the unit's\n"
                "identity (numeric CALL arguments in Main.f, paired with the v2.map instance order as slip_centre_op.map_calls), so they compare across builds")
ap.add_argument("--pair", type=float, default=0.0, help="pair the unit instances of B to those of A by their traces up to this time [s]\n"
                "(linear assignment over all channels of the instance); instance numbers differ between builds")
A = ap.parse_args()
import re, collections
def ident(work):
    bf = os.path.join(work, "v2.gf81_x86"); mp = open(os.path.join(bf, "v2.map"), encoding="latin-1").read()
    src = re.sub(r"&\s*\n\s*&", "", open(os.path.join(bf, "Main.f"), encoding="latin-1").read()); ren = {}
    for T in ("SyncUnit", "PumpUnit", "RES_Plant"):
        order = []
        for x in re.findall(rf'Path="Main\(0\)\\({T}\(\d+\))', mp):
            if x not in order: order.append(x)
        calls = [tuple(v.strip() for v in a.split(",") if re.fullmatch(r"[-+]?[\d.]+(E[-+]?\d+)?", v.strip()))[:60] for a in re.findall(rf"CALL {T}Dyn\((.*?)\)\s*\n", src, flags=re.S)]
        if len(order) != len(calls): sys.exit(f"{work}: {T} {len(order)} instances in the map, {len(calls)} calls")
        seen = collections.Counter()                         # rating, voltages, H / P0 ... (first 6 numbers; stage values come later)
        for o, c in zip(order, calls):
            k = "/".join(c[:6]); seen[k] += 1; ren[o] = f"{T}<{k}#{seen[k]}>"
    return ren
def renamed(c, work):
    if not work: return c
    R = ident(work); out = {}
    for k, v in c.items():
        h = k.split(":")[0]; out[(R[h] + k[len(h):]) if h in R else k] = v
    return out
def path(r): return r if os.path.isabs(r) else os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\v2_runs"), r)
ta, ca = load(path(A.a), "v2"); tb, cb = load(path(A.b), "v2"); ca = renamed(ca, A.work_a); cb = renamed(cb, A.work_b)
if A.pair:
    from scipy.optimize import linear_sum_assignment
    ma_, mb_ = ta <= A.pair, tb <= A.pair; ren = {}
    def inst(c): g = collections.defaultdict(dict); [g[k.split(":")[0]].__setitem__(k.split(":", 1)[1], np.asarray(v)) for k, v in c.items() if re.match(r"\w+\(\d+\):", k)]; return g
    IA, IB = inst(ca), inst(cb)
    for T in sorted({k.split("(")[0] for k in IA}):
        a_ = sorted(k for k in IA if k.startswith(T + "(")); b_ = sorted(k for k in IB if k.startswith(T + "("))
        C = np.zeros((len(a_), len(b_)))
        for i, ka in enumerate(a_):
            for j, kb in enumerate(b_):
                for suf in set(IA[ka]) & set(IB[kb]):
                    x = IA[ka][suf][ma_]; y = np.interp(ta[ma_], tb[mb_], IB[kb][suf][mb_]); C[i, j] += np.abs(x - y).max() / max(np.ptp(x), 1e-6)
        r_, c_ = linear_sum_assignment(C)
        for i, j in zip(r_, c_): ren[b_[j]] = a_[i]
        print(f"pairing {T}: {len(r_)} instances, worst pair cost {max(C[i, j] for i, j in zip(r_, c_)):.3g}, renamed {sum(a_[i] != b_[j] for i, j in zip(r_, c_))}")
    cb = {(ren[k.split(":")[0]] + k[len(k.split(":")[0]):]) if k.split(":")[0] in ren else k: v for k, v in cb.items()}
only_a, only_b = sorted(set(ca) - set(cb)), sorted(set(cb) - set(ca))
print(f"A {A.a}: {len(ca)} channels, t {ta[0]:.3f}-{ta[-1]:.3f} | B {A.b}: {len(cb)} channels, t {tb[0]:.3f}-{tb[-1]:.3f}")
if only_a or only_b: print("only in A:", only_a[:10], "| only in B:", only_b[:10])
m = (ta >= max(A.t0, tb[0])) & (ta <= min(A.t1, tb[-1])); t = ta[m]; rows = []
keys = sorted(set(ca) & set(cb))
if A.system: keys = [k for k in keys if "(" not in k.split(":")[0]]   # instance-numbered unit channels differ per build
for k in keys:
    ya = np.asarray(ca[k])[m]; yb = np.interp(t, tb, np.asarray(cb[k]))
    rng = max(np.ptp(ya), np.abs(ya).max() * 1e-3, 1e-9); d = np.abs(ya - yb); i = int(d.argmax())
    rows.append((d[i] / rng, k, d[i], t[i], rng))
rows.sort(reverse=True)
if A.first:
    fr = []
    for k in keys:
        ya = np.asarray(ca[k])[m]; yb = np.interp(t, tb, np.asarray(cb[k])); nz = np.nonzero(ya != yb)[0]
        if len(nz): fr.append((t[nz[0]], k, ya[nz[0]], yb[nz[0]]))
    fr.sort(); print(f"bit-identical channels: {len(keys) - len(fr)}/{len(keys)}; first differences:")
    for tt, k, x, y in fr[:A.top]: print(f"  t {tt:9.4f}  {k[-40:]:40s} A {x:.17g}  B {y:.17g}")
    sy = [f for f in fr if "<" not in f[1] and "(" not in f[1].split(":")[0]]
    print("first differences of system channels:")
    for tt, k, x, y in sy[:A.top]: print(f"  t {tt:9.4f}  {k:28s} A {x:.17g}  B {y:.17g}")
print(f"compared {len(rows)} channels over t {t[0]:.3f}-{t[-1]:.3f} s ({len(t)} samples)")
for r, k, d, tt, rng in rows[:A.top]: print(f"  {k:28s} max |A-B| {d:11.5g} at t {tt:8.3f}  ({100 * r:7.3f} % of range {rng:.4g})")
rel = np.array([r[0] for r in rows])
print(f"SUMMARY: channels with max diff < 0.1 % of range: {np.sum(rel < 1e-3)}/{len(rel)}; < 1 %: {np.sum(rel < 1e-2)}; worst {100 * rel.max():.3f} %")
