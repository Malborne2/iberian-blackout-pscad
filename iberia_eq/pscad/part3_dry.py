"""Dry builds of every Part II 3.0 later stage on a base (STAGE_CHECK_ONLY, no run), then the paper's audit and a case_diff against
the REF case of the same version and stage. usage: python part3_dry.py <base> <path of part2_case_audit.py>   (env as stage_variant)
A measure chain's ref_check refusal is listed as 'gate' (no declaration for these stages yet); any other failure as 'FAIL'."""
import os, re, subprocess, sys, shutil
import part3_run as p
base, audit = sys.argv[1], sys.argv[2]; W = os.environ["PSCAD_RUNROOT"]
def run(a, **kw): return subprocess.run([sys.executable, *a], capture_output=True, text=True, cwd=p.HERE, **kw)
def diff(a, b): return {l for l in run(["case_diff.py", f"{W}/{a}", f"{W}/{b}", "--allow", "^$"]).stdout.splitlines() if l and not l.startswith(("REFUSED", "differences", "case_diff"))}
jobs = [tuple(x.split(":")) for x in sys.argv[3:]] or [(c, v, "g") for v in "EF" for c in p.R55 + p.R0] + [(c, v, "c") for v in "EF" for c in p.R55 + p.R0 + p.R76]
bad = 0
for code, ver, stage in jobs:
    name = p.case_of(code, ver, stage); log = os.path.join(p.HERE, f"build_{name}.log")
    if os.path.exists(log): os.remove(log)
    r = run(["part3_run.py", code, ver, stage, "0", "--base", base], env=dict(os.environ, STAGE_CHECK_ONLY="1"))
    text = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else r.stdout + r.stderr
    res = "pass" if "CHECK PASS " + name in r.stdout else "gate" if "failed: " in text and re.findall(r"(\S.*) failed: ", text)[-1].find("ref_check") >= 0 else "FAIL"
    info = [res]
    if res == "FAIL": bad += 1; info.append((r.stderr or text).strip().splitlines()[-2:])
    else:
        if stage == "c":
            a = run([audit, base, name], env=dict(os.environ, PSCAD_CASES=W)); info.append(f"audit {a.returncode}"); bad += a.returncode != 0
        if code != "ref":
            d = diff(p.case_of("ref", ver, stage), name); info.append(f"diff to REF {len(d)}")
            if code in p.R0:
                k = diff("v112Aref", "v112A" + code); info.append(f"K lever {len(k)}, extra {len(d - k)}, missing {len(k - d)}")
                if d != k: info.append(sorted(d ^ k)[:4])
            elif len(d) <= 40: info.append(sorted({re.sub(r"^v2:(\S+) \S+ \S+\s+(\S+) .*", r"\1.\2", x) for x in d}))
    print(f"{name:18s}", *info, flush=True)
print("problems:", bad)
