"""Earlier-stage records of a staged run, read from the stage_variant build logs (RUNLOG S34 sec 153): report_overlay /
cascade_events needed a hand-typed --prefix and --tw 1 for staged real-time runs, and a wrong one gave a flat model curve.
prefix('v42uk3ec') -> ['v42ugb', 'v42ub1'] (latest first, as --prefix expects); the stage-A cold record is not included."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
def prefix(tag):
    out = []; cur = tag
    for _ in range(6):
        name = re.sub(r"(c|b1|b|c1|c2)$", "", cur)
        f = os.path.join(HERE, f"build_{name}.log")
        if not os.path.exists(f): break
        m = re.search(r"variant \S+ of \S+ from \w+ \(.*?[\\/]v2_runs[\\/]([^\\/]+)[\\/]", open(f, encoding="utf-8", errors="replace").read())
        if not m or m.group(1).endswith("a"): break
        out.append(m.group(1)); cur = m.group(1)
    return out
if __name__ == "__main__":
    import sys; print(",".join(prefix(sys.argv[1])))
