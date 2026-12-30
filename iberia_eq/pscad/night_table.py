"""Overnight table (paper order): run, state, record path -> appended to RUNLOG.md."""
import glob, os, re
Q = "C:/PSCAD_work/claude-main/repo/iberia_eq/pscad"; R = "C:/PSCAD_work/claude-main/v2_runs"
rows = []
for stem in ("jobs_s36tq", "jobs_s36tr", "jobs_s36tp", "jobs_s36tl", "jobs_s36tn", "jobs_s36n1", "jobs_s36n2", "jobs_s36n3", "jobs_s36n4", "jobs_s36n5", "jobs_s36n6", "jobs_s36n7", "jobs_s36n8", "jobs_s36n9", "jobs_s36n10", "jobs_s36n11", "jobs_s36n12", "jobs_s36n13", "jobs_s36n14", "jobs_s36n15", "jobs_s36n16", "jobs_s36n17", "jobs_s36n18", "jobs_s36n19", "jobs_s36n20", "jobs_s36n21", "jobs_s36n22", "jobs_s36n23", "jobs_s36n24", "jobs_s36n25", "jobs_s36n26", "jobs_s36n27", "jobs_s36n28", "jobs_s36n29"):
    src = [f for f in glob.glob(f"{Q}/queue.d/{stem}.txt*")] or [f"queue_{stem}.txt"]
    log = open(f"{Q}/{stem}.log", encoding="utf-8", errors="replace").read() if os.path.exists(f"{Q}/{stem}.log") else ""
    for l in open(src[0], encoding="utf-8"):
        if not re.match(r"\w+ \|", l): continue
        jid, _, _, cmd = (x.strip() for x in l.split("|", 3))
        ev = re.findall(rf" (start|end|skip|retry) +{jid}\b(.*)", log); st = "waiting"
        for e, rest in ev:
            st = "running" if e == "start" else ("finished" if "exit 0" in rest else "FAILED" + rest.strip()[:40]) if e == "end" else "skipped" if e == "skip" else st
        m = re.search(r"run_v2\.py (\S+)", cmd) or re.search(r"--only (\S+)", cmd) or re.search(r"--name (\S+)", cmd)
        name = m[1] if m else ""
        hits = sorted(glob.glob(f"{R}/{name}") + glob.glob(f"{R}/{name}[abc]") + glob.glob(f"{R}/{name}b1")) if name else []
        rows.append(f"| {stem[5:]}:{jid} | {name} | {st} | {', '.join(os.path.basename(h) for h in hits)} |")
open("../../RUNLOG.md", "a", encoding="utf-8").write("\n### Overnight table (agent: claude-main; night_table.py). Records under C:/PSCAD_work/claude-main/v2_runs/\n| job | run | state | record folder |\n|---|---|---|---|\n" + "\n".join(rows) + "\n")
print(len(rows), "rows")
