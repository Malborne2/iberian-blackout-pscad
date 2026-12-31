"""Waiting jobs of the live queue (queued, not started). usage: python queue_waiting.py [--watch N]: with --watch, exit
when fewer than N wait (paper 2026-12-30: keep at least 4 waiting, report below 3)."""
import glob, os, re, sys, time
B = "C:/PSCAD_work/claude-main/repo/iberia_eq/pscad"
def waiting():
    out = []
    for f in glob.glob(B + "/queue.d/*.txt"):
        lg = f"{B}/{os.path.splitext(os.path.basename(f))[0]}.log"
        log = open(lg, encoding="utf-8", errors="replace").read() if os.path.exists(lg) else ""
        for l in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"(\w+) *\|", l)
            if not m: continue
            ev = re.findall(rf" (start|end|skip|drop|retry) +{m[1]}\b", log)
            if not ev or ev[-1] == "retry": out.append(m[1])
    return out
def ready():
    """Waiting solver jobs whose dependencies are all done (paper 2026-12-30: count only these)."""
    end, spec = {}, {}
    for f in glob.glob(B + "/*.log"):
        stem = os.path.splitext(os.path.basename(f))[0]
        if stem.startswith("jobs_"):
            for i, rc in re.findall(r" end +(\S+) exit (\d+)", open(f, encoding="utf-8", errors="replace").read()): end[stem, i] = int(rc)
    for f in glob.glob(B + "/queue.d/*.txt"):
        stem = os.path.splitext(os.path.basename(f))[0]
        for l in open(f, encoding="utf-8", errors="replace"):
            p = [x.strip() for x in l.split("|", 3)]
            if len(p) == 4 and re.fullmatch(r"\w+", p[0]): spec[p[0]] = (stem, p[1], p[2])
    def done(stem, d):
        if d == "-": return True
        k, *rest = d.split(":"); key = (rest[0], rest[1]) if len(rest) == 2 else (stem, rest[0])
        return key in end and (k == "job" or end[key] == 0)
    return [j for j in waiting() if j in spec and spec[j][1] != "0" and all(done(spec[j][0], d) for d in spec[j][2].split(","))]
if __name__ == "__main__":
    w = ready() if "--ready" in sys.argv else waiting()
    if "--watch" in sys.argv:
        n = int(sys.argv[sys.argv.index("--watch") + 1])
        while len(w) >= n: time.sleep(120); w = ready() if "--ready" in sys.argv else waiting()
    print(f"{len(w)} {'ready' if '--ready' in sys.argv else 'waiting'}: {' '.join(w)}")
