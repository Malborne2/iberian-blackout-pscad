"""A case that a check refuses is not retried (paper 2026-12-30). The queue runner retries every job that fails within 150 s,
so a refusal is noted for the dashboard and the process ends only after 151 s."""
import json, os, sys, time
T0 = time.time()
FILE = os.path.join(os.environ.get("PSCAD_RUNS", r"C:\PSCAD_work\claude-main\v2_runs"), "_refused.json")
def load():
    try: return json.load(open(FILE, encoding="utf-8"))
    except (OSError, ValueError): return {}
def note(name, why):
    d = load(); d[name] = dict(t=time.time(), why=why); json.dump(d, open(FILE, "w", encoding="utf-8"))
def clear(name):
    d = load()
    if d.pop(name, None): json.dump(d, open(FILE, "w", encoding="utf-8"))
def stop(name, why):
    note(name, why); print(f"REFUSED {name}: {why} (not retried)", flush=True)
    time.sleep(max(0.0, 151 - (time.time() - T0))); sys.exit(1)
