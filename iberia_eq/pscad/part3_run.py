"""Part II 3.0 later stages (paper 2027-01-02, PART2_PLAN_V3.md; RUNLOG sec 487). Each stage = the chosen base's own built case with
only (1) the clock-timed events off, (2) the two forced relays (F), (3) the measure's lever. Nothing from v112_run.py (2.0 values).

usage: python part3_run.py <code> <E|F> <g|c> <cpu> --base <v112fa2|v112fg>      (STAGE_CHECK_ONLY=1 builds and checks, no run)
  from r 0  (base = the measure's 0-55 s case v112A<code>): gfm gfm34 p1 p4 p4e p10 p3f p7        g = r 55-76, c = from r 76
  from r 55 (base = the chosen best run):                   ref p2r p5 p5c                         g, c
  from r 76 (base = the REF case of the same version):      p2s1 p2s3 p6a p6b c1 c2                c only
Cases: v112A<code>_E / _F (stage g), v112A<code>_EC / _FC (stage c).
Before every stage c: part2_case_audit.py <base> <case> must exit 0 (python part3_run.py does not replace that gate).
"""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get("PSCAD_RUNROOT", "C:/PSCAD_work/claude-main")
R0 = ("gfm", "gfm34", "p1", "p4", "p4e", "p10", "p3f", "p7"); R55 = ("ref", "p2r", "p5", "p5c"); R76 = ("p2s1", "p2s3", "p6a", "p6b", "c1", "c2")
FG = {"394.44": dict(Vt1="1.5000", Tt1="0.02", Trel="0.15", Tforce="69.270"),      # Granada trips at r 57.27 (timer 69.220 gave r 57.22)
      "646.67": dict(Vt1="1.2000", Tt1="0.42", Trel="0.15", Tforce="88.440")}      # Badajoz 4a at r 76.44
SHORT = {"1902.22": "0.05", "1541.67": "0.05", "3988.89": "0.3", "1536.67": "0.6", "1421.11": "0.85", "1497.78": "1.05"}   # base G's group delays
G17 = ("660.0", "1045.0", "1692.0", "570.0", "290.0", "320.0", "330.0")            # units of G1-G7

def case_of(code, ver, stage): return f"v112A{code}_{ver}" + ("C" if stage == "c" else "")

def plan(code, ver, stage, base):
    """(case, base case, restart point, sets, extra stage_variant arguments)."""
    assert code in R0 + R55 + R76 and ver in ("E", "F") and stage in ("g", "c") and base in ("v112fa2", "v112fg"), (code, ver, stage, base)
    assert not (stage == "g" and code in R76), f"{code} starts at r 76 from v112Aref_{ver}: stage c only"
    if stage == "g": parent = f"v112A{code}" if code in R0 else base
    else: parent = case_of("ref" if code in R76 else code, ver, "g")
    px = open(f"{W}/{parent}/v2.pscx", encoding="utf-8", errors="ignore").read()
    res = [dict(re.findall(r'<param name="(\w+)" value="([^"]*)"', u)) for u in re.findall(r'<User [^>]*defn="v2:RES_Plant"[^>]*>.*?</User>', px, re.S)]
    assert len(res) == 21 and len({p["Sbase"] for p in res}) == 21, "RES plants not told apart by Sbase"
    sets, extra, pats = {}, [], ["PATCH|patch_unscale.py|--uscale 0 --from 80"]                   # the 15 listed losses
    def put(d, sel, **kv): sets.setdefault((d, sel), {}).update(kv)
    put("SyncUnit", "P0=330.0", Ttrip="1e9")                                                       # the 330 MW unit
    if re.search(r'name="X" value="95\.960?"', px): put("master:compare", "X=95.960", X="99999")   # HVDC block
    first = stage == ("g" if code in R0 + R55 else "c")                                            # the stage where the lever goes in
    if stage == "g" and code in R0 and base == "v112fg":                                           # dormant values of G, set before their timers start
        for sb, tt in SHORT.items(): put("RES_Plant", "Sbase=" + sb, Tt1=tt)
        put("RES_Plant", "Sbase=646.67", Tt1="9.88")
    if first and code in ("p5", "p5c"):
        keys, floor = (("Vt1", "Vt2", "Vt3"), 1.125) if code == "p5" else (("Tt1", "Tt2", "Tt3"), 5.0)
        for p in res:
            new = {k: f"{floor:g}" for k in keys if k in p and float(p[k]) < floor}
            if new: put("RES_Plant", "Sbase=" + p["Sbase"], **new)
    if ver == "F" and first and code not in R76:                                                   # forced relays win over the lever
        for sb, kv in FG.items(): put("RES_Plant", "Sbase=" + sb, **kv)
    if first and code == "p2r":
        pats.append("PATCH|patch_auto_shunt.py|--mvar=150 --only=GRA --pre= --v1=0.90 --v2=0.91 --ramp=67.5:68.5")
    if stage == "c":
        for p0 in G17:
            if re.search(rf'name="P0" value="{re.escape(p0)}"', px): put("SyncUnit", "P0=" + p0, Kiq="0")
        lever = {"p2s1": f"patch_delay_apply.py|--mvar=1500 --delay=1 --south --pre={base}b", "p2s3": f"patch_delay_apply.py|--mvar=1500 --delay=3 --south --pre={base}b",
                 "p6a": f"patch_hvdc_q.py|--mvar=1200 --pre={base}b", "p6b": "patch_hvdc_p.py|--mw=1000", "c1": "patch_no_shed.py|--on=1", "c2": "patch_perfect_shed.py|--on=1"}.get(code)
        if lever: pats.append("PATCH|" + lever)
        extra += ["--dur-c", "142"]                                                                # to r 130; stops 5 s after a collapse
    out = [f"{d}|{s}|" + ",".join(f"{k}={v}" for k, v in kv.items()) for (d, s), kv in sets.items()] + pats
    return case_of(code, ver, stage), parent, "c" if stage == "c" else "b2", out, extra

if __name__ == "__main__":
    code, ver, stage, cpu = sys.argv[1:5]; base = sys.argv[sys.argv.index("--base") + 1]
    name, parent, frm, sets, extra = plan(code, ver, stage, base)
    a = [sys.executable, os.path.join(HERE, "stage_variant.py"), "--base", parent, "--from", frm, "--name", name, "--cpu", cpu] + extra
    for s in sets: a += ["--set", s]
    if stage == "c": os.environ["PSCAD_COLLAPSE_STOP"] = "1"
    print(name, "from", parent, frm, len(sets), "sets", flush=True)
    os.chdir(os.path.dirname(os.path.dirname(HERE))); raise SystemExit(subprocess.run(a).returncode)
