r"""Test of part2_campaign.py without PSCAD: fake machine, accelerated clock, known true limits and injected faults.
usage: python iberia_eq/pscad/mitigation/part2/part2_test.py        (prints PASS / FAIL per check, exit 1 on failure)"""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import part2_campaign as pc
TRUE = {"P2B": 2700, "P6aB": 1200, "P5B": 1.113, "P2A": 330, "P6aA": 210, "P5A": 1.0805, "P5aA": 1.0812, "P5cB": 1.6, "P2Bd1": 3300, "P2Bd2": 1e9}
H = 3600


class Fake:
    def __init__(s, cfg): s.t = 0.0; s.cfg = cfg; s.runs, s.others, s.disk, s.gone, s.stops, s.rest = {}, 1, 80.0, [], [], 0; s.busy = s.tot = 0.0; s.peak = 0; s.fault = {}; s.wiped = set()
    def now(s): return s.t
    def free(s): return {"disk": s.disk - 0.5 * len(s.up()), "ram": 6.0, "commit": 20.0}
    def up(s): return [j for j, r in s.runs.items() if r["end"] > s.t]
    def solvers(s): return s.others + len(s.up())
    def daemons(s): return s.gone
    def start_daemons(s): s.gone = []; s.rest += 1
    def records_gb(s): return 1.0
    def bad(s, r): return r["size"] < TRUE.get(r["sid"], 1e9)
    def submit(s, active):
        for r in active:
            if r["jid"] not in s.runs:
                f = s.fault.get(r["name"], {}).get(r.get("go", r["tries"])) or s.fault.get(r["sid"], {}).get("all")
                s.runs[r["jid"]] = {"r": dict(r), "t0": s.t, "end": s.t + (60 if f == "build" else 99 * H if f == "silent" else 900 if f else 1.9 * H), "f": f}
        s.peak = max(s.peak, len(s.up()))
    def ended(s, jid):
        j = s.runs[jid]
        if jid in s.wiped: return None                       # its log was removed and the queue ignores the name: the job never runs
        return None if j["end"] > s.t else (1 if j["f"] or jid in s.stops else 0)
    def why(s, r): return {"build": "snap_gate refuses (cannot act)", "disk": "RUN FAILED: only 14.9 GB free on C:"}.get(s.runs[r["jid"]]["f"], "RUN FAILED: solver aborted")
    def live(s, r):
        j = s.runs[r["jid"]]; x = 76 + 24 * (s.t - j["t0"]) / (1.9 * H)
        if j["f"] == "silent": return None
        if j["f"] == "stall": x = min(x, 78)
        return x, (46.0 if s.bad(r) and x > 83.5 else 50.0), False
    def stop(s, r): s.stops.append(r["jid"]); s.runs[r["jid"]]["end"] = s.t
    def score(s, r):
        b = s.bad(r); return {"outcome": "collapsed" if b else "prevented", "f_end": 50, "sep": None, "n_trips": 0, "trips": {}, "f_min": 50, "f_slope": 0, "vcar_max": 1, "vcar_end": 1, "vcar_slope": 0, "r_end": 100}
    def clean(s, r, raw=True, keep=True):
        if not keep and r["jid"] in s.runs: s.wiped.add(r["jid"])


def run(hours, setup=None, during=None, ready=()):
    cfg = json.load(open(os.path.join(HERE, "part2_runs.json"), encoding="utf-8"))
    for q in cfg["searches"]: q["ready"] = q["ready"] or q["id"] in ready
    m = Fake(cfg); d = tempfile.mkdtemp(); C = pc.Campaign(cfg, m, home=d)
    if setup: setup(m, cfg)
    while m.t < hours * H:
        if during: during(m, C)
        C.cycle(); n = len(m.up()); w = bool(C.candidates()[0]) or n == cfg["slots"]; m.busy += n * w; m.tot += cfg["slots"] * w; m.t += 60   # minutes in which work was ready
        if m.t % (7 * H) == 0: C = pc.Campaign(cfg, m, home=d)                    # driver restart in the middle
    return C, m, open(os.path.join(d, "events.log"), encoding="utf-8").read()


res = []; sys.stdout.reconfigure(encoding="utf-8")
def check(n, ok, info=""): res.append(ok); real(("PASS " if ok else "FAIL ") + n + (f"  [{info}]" if info else ""))
real = print; pc.print = lambda *a, **k: None
q = lambda C, i: next(x for x in C.cfg["searches"] if x["id"] == i)
def limits(C, ids):
    for i in ids:
        lo, hi, odd = C.bracket(q(C, i)); yield i, hi is not None and hi >= TRUE[i] and (lo is None or lo < TRUE[i]) and hi - (lo or 0) <= max(q(C, i)["tol"] * 1.001, 0 if lo is not None else 9e9) and not odd, f"{lo}..{hi} true {TRUE[i]}"
ALL = ("P2B", "P6aB", "P2A", "P6aA", "P2Bd1", "P2Bd2")
PARTS = []
def part0():
    C, m, ev = run(30); done = sum(r["state"] == "done" for r in C.S["runs"].values())
    for i, ok, inf in limits(C, ("P5B", "P5A", "P5aA", "P5cB")): check(f"tonight's set: limit {i}", ok, inf)
    check("never more than the campaign slots", m.peak == m.cfg["slots"], m.peak); check("runs already answered are stopped, not scored", any(r["state"] == "skipped" for r in C.S["runs"].values())); check("warns before slots run dry", "runs left before slots idle" in ev); check("collapsed runs stopped early", len(m.stops) >= 5, len(m.stops))
    real(f"     {done} runs in 30 h, slots used while work was ready: {100 * m.busy / max(m.tot, 1):.0f} %")
PARTS.append(part0)
def part1():
    C, m, ev = run(60, ready=ALL)
    for i, ok, inf in limits(C, ("P2B", "P6aB", "P2A", "P6aA", "P5B", "P2Bd1")): check(f"all r 76 measures: limit {i}", ok, inf)
    check("no limit found is reported", "P2Bd2 limit: no size" in ev); check("most important first", ev.index("start P2B") < ev.index("start P6aB") < ev.index("start P5B")); check("slots used > 90 %", m.busy / m.tot > 0.9, f"{100 * m.busy / m.tot:.0f} %")
PARTS.append(part1)
def part2():
    def f1(m, cfg): m.fault = {"P2B": {"all": "build"}, "v68limP5B_1p1": {1: "run"}, "v68limP5B_1p12": {1: "stall"}}; m.fault["v68limP5B_1p12"] = {1: "stall"}
    C, m, ev = run(20, f1, ready=("P2B",))
    check("a measure that does not build is parked, others go on", "P2B" in C.S["parked"] and C.bracket(q(C, "P5B"))[1] is not None); check("failed run tried again", C.S["runs"]["P5B@1.1"]["tries"] == 2 and C.S["runs"]["P5B@1.1"]["state"] == "done")
PARTS.append(part2)
def part3():
    def low(m, C): m.disk = 14.0 if 3 * H < m.t < 6 * H else 80.0; m.gone = ["queue_runner.py"] if m.t == 8 * H else m.gone
    C, m, ev = run(14, during=low)
    check("low disk: holds, says so, goes on", "slots idle for 30 min: disk" in ev and C.bracket(q(C, "P5B"))[1] is not None); check("dead queue runner restarted", m.rest == 1, m.rest)
PARTS.append(part3)
def part4():
    def oth(m, C): m.others = 4
    C, m, ev = run(8, during=oth); check("never above the machine slots with others running", m.peak <= m.cfg["machine_slots"] - 4, m.peak)
PARTS.append(part4)
def part5():
    C, m, ev = run(5, lambda m, c: TRUE.update(A0=0)); check("base that does not collapse: paused and reported", "base A does not collapse" in ev and "start P5A" not in ev.split("base A does not collapse")[1])
PARTS.append(part5)
def part6():
    for f, what in (("disk", "a refused run starts again under a new job name"), ("silent", "a run without any output frees its slot and starts again")):
        C, m, ev = run(9, lambda m, c: m.fault.update({"v68limP5B_1p12": {1: f}})); r = C.S["runs"].get("P5B@1.12", {})
        check(what, r.get("state") == "done" and r.get("go", 0) == 2, (r.get("state"), r.get("go")))
PARTS.append(part6)
if len(sys.argv) > 1: PARTS[int(sys.argv[1])](); sys.exit(0 if res and all(res) else 1)
import subprocess                                               # the parts are independent: run together
P = [subprocess.Popen([sys.executable, "-X", "utf8", os.path.abspath(__file__), str(k)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8") for k in range(len(PARTS))]
for p in P: real(p.communicate()[0].rstrip())
cfg = json.load(open(os.path.join(HERE, "part2_runs.json"), encoding="utf-8")); cfg["bases"]["D"] = {"best": {"base": "v99x"}, "keys": {}}; m = Fake(cfg); C = pc.Campaign(cfg, m, home=tempfile.mkdtemp())
C.launch({"id": "D0", "base": "D", "keys": {}}, 0); C.launch(q(C, "B0"), 0); L = [r["line"] for r in C.S["runs"].values()]
check("a base can start from its own chain", "--base v99x " in L[0] and f"--base {cfg['best']['base']} " in L[1])
sys.exit(max([p.returncode for p in P] + [not all(res)]))
