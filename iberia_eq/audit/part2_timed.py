"""Independent audit: which Part II cases still carry an event that depends on time only (all runs named in PART2_RESULTS.md).
usage: python iberia_eq/audit/part2_timed.py <case root>   (run logs in <case root>/v2_runs)"""
import os, re, subprocess, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); s = open(H + "/../pscad/mitigation/part2/PART2_RESULTS.md", encoding="utf-8").read()
runs = sorted({m for m in re.findall(r"\b[cv]\d+\w*(?:_\w+)?\b", s) if os.path.isdir(f"{W}/v2_runs/{m}")}); C, miss = {}, []
for r in runs:
    try: C.setdefault(re.split(r"[\\/]", [l for l in open(f"{W}/v2_runs/{r}/run.log", encoding="utf-8", errors="replace") if "work:" in l][-1].split("work:")[1].split()[0])[-1], []).append(r)
    except Exception: miss.append(r)
have = [k for k in C if os.path.exists(f"{W}/{k}/v2.gf81_x86/Main.f")]; clean, timed = 0, []
for k in have:
    o = subprocess.run([sys.executable, "-X", "utf8", H + "/timers.py", f"{W}/{k}"], capture_output=True, text=True, encoding="utf-8")
    if o.returncode or "south RES" not in o.stdout: miss.append(k); continue
    b = [l.strip() for l in o.stdout.split("\n") if ("south RES" in l and " 0 steps" not in l) or ("other:" in l and "{}" not in l) or "mechanical power" in l]
    if b: timed.append((k, C[k], b))
    else: clean += 1
print(f"runs named {len(runs)}, cases {len(C)}, no timed event {clean}, build gone {len(C) - len(have)}: {[k for k in C if k not in have]}, unreadable {miss}")
for x in timed: print(x)
