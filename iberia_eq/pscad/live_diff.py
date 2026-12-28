"""Which component parameters that differ between two builds are LIVE after a snapshot restore? Decided on PSCAD's generated Fortran (RUNLOG sec 70, agent claude-paper).
Code in ...Dyn_Begin / ...Out_Begin runs only at a start from zero: a value there is frozen in a snapshot. Code in ...Dyn / ...Out runs every step: a literal there is live.
usage: live_diff.py <old case folder> <new case folder> [--moved RAMP1_CFG,...]   exit 0 only if every start-up difference is a module call (its parameters are checked one by one by snap_gate) or a call listed in --moved (moved by the snapshot tool)."""
import os, re, sys, difflib, collections
def subs(case, m):
    t = re.sub(r"&\s*\n\s*&", "", open(os.path.join(case, "v2.gf81_x86", m + ".f"), encoding="latin1").read())
    return {re.search(r"SUBROUTINE (\w+)", x)[1]: [l.strip() for l in x.split("\n") if l.strip() and not l.startswith("!")] for x in re.split(r"\n(?=      SUBROUTINE )", t) if "SUBROUTINE " in x[:60]}
def diff(old, new, moved=()):
    mods = sorted(f[:-2] for f in os.listdir(os.path.join(new, "v2.gf81_x86")) if f.endswith(".f")); live, frozen, passed = [], [], collections.Counter()
    if mods != sorted(f[:-2] for f in os.listdir(os.path.join(old, "v2.gf81_x86")) if f.endswith(".f")): return live, ["other modules"], passed
    for m in mods:
        a, b = subs(old, m), subs(new, m)
        if a.keys() != b.keys(): return live, [f"{m}: other routines"], passed
        for s in a:
            for z in difflib.unified_diff(a[s], b[s], n=0, lineterm=""):
                if z[0] not in "+-" or z[:3] in ("+++", "---"): continue
                c = re.match(r"CALL (\w+?)(Dyn|Out)(_Begin)?\(", z[1:]); q = re.match(r"CALL (\w+)", z[1:])
                if c and c[1] in mods: passed["module call " + c[1]] += 1
                elif not s.endswith("_Begin"): live.append(f"{s}: {z}")
                elif q and q[1] in moved: passed["moved " + q[1]] += 1
                else: frozen.append(f"{s}: {z}")
    return live, frozen, passed
if __name__ == "__main__":
    mv = tuple(sys.argv[sys.argv.index("--moved") + 1].split(",")) if "--moved" in sys.argv else (); l, f, p = diff(sys.argv[1], sys.argv[2], mv)
    print(f"live lines {len(l)}, frozen lines {len(f)}, checked elsewhere {dict(p)}"); [print("  FROZEN", x[:150]) for x in f[:6]]; print("OK" if not f else "REFUSED"); sys.exit(bool(f))
