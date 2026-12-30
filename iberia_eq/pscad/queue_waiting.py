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
w = waiting()
if "--watch" in sys.argv:
    n = int(sys.argv[sys.argv.index("--watch") + 1])
    while len(w) >= n: time.sleep(240); w = waiting()
print(f"{len(w)} waiting: {' '.join(w)}")
