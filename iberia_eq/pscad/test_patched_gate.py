r"""Four-case test of snap_gate.patched() for both tools (owner rule 2026-12-28). Writes only under claude-main\snpin\gatetest.
usage: python test_patched_gate.py     (exit 1 if any case does not behave as expected)"""
import hashlib, json, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET
import snap_gate
W = r"C:\PSCAD_work\claude-main"; T = os.path.join(W, "snpin", "gatetest"); HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(T, exist_ok=True)
R = lambda *p: os.path.join(W, *p)
def case(name, src, mainf=None):
    d = os.path.join(T, name); os.makedirs(os.path.join(d, "v2.gf81_x86"), exist_ok=True); shutil.copy(os.path.join(src, "v2.pscx"), d)
    if mainf: shutil.copy(os.path.join(mainf, "v2.gf81_x86", "Main.f"), os.path.join(d, "v2.gf81_x86"))
    return d
def edit(d, defn, pick, values):
    t = ET.parse(os.path.join(d, "v2.pscx")); n = 0
    for u in t.getroot().iter("User"):
        if u.get("defn") != defn: continue
        p = {q.get("name"): q for q in u.iter("param")}
        if pick(p):
            for k, v in values.items(): p[k].set("value", v)
            n += 1
    assert n, "nothing edited"; open(os.path.join(d, "v2.pscx"), "w", encoding="utf-8").write(ET.tostring(t.getroot(), encoding="unicode"))
def report(name, snp, **kw):
    f = os.path.join(T, name); json.dump(dict(sha256=hashlib.sha256(open(snp, "rb").read()).hexdigest(), **kw), open(f, "w"), indent=1); return f
bad = 0
def expect(label, ok, rep, snp, work):
    global bad
    try: snap_gate.patched(rep, snp, work); got, why = True, "passed"
    except SystemExit as x: got, why = False, str(x.code)
    bad += got != ok; print(f"{'as expected' if got == ok else 'WRONG'} | {label}: {why[:420]}")
def flip(snp, out):
    b = bytearray(open(snp, "rb").read()); i = len(b) // 2
    while not chr(b[i]).isdigit(): i += 1
    b[i] = ord("1") if b[i] != ord("1") else ord("2"); open(out, "wb").write(b); return out
# ---- lines: patch_snapline, the one line that differs between v80 and v86, state v80kb1
(d, m, kv, x, y), = [z for z in snap_gate.diffs(R("v80"), R("v86")) if z[0] == "master:pi_section"]
lc = case("lines_new", R("v80"), R("v86")); edit(lc, "master:pi_section", lambda p: p["Name"].get("value") == x["Name"], kv)
snp0 = R("v2_runs", "v80kb1", "v80kb1.snp"); snp1 = os.path.join(T, "lines_patched.snp"); z = float(y["Lp1"].split()[0]) / float(x["Lp1"].split()[0])
subprocess.run([sys.executable, os.path.join(HERE, "patch_snapline.py"), "--snp", snp0, "--mainf", R("v80", "v2.gf81_x86", "Main.f"), "--out", snp1, "--scale", f"{x['Name']}={z:.8g}"], check=True)
base = dict(tool="patch_snapline", old_case=R("v80"), new_case=lc, orig=snp0, orig_sha256=hashlib.sha256(open(snp0, "rb").read()).hexdigest())
rl = report("lines.json", snp1, **base)
expect("lines, correct patched file", True, rl, snp1, lc)
expect("lines, unpatched file (report made for it)", False, report("lines_unpatched.json", snp0, **base), snp0, lc)
expect("lines, one byte changed", False, rl, flip(snp1, os.path.join(T, "lines_flip.snp")), lc)
lo = case("lines_outside", lc, lc); edit(lo, "v2:SyncUnit", lambda p: p["P0"].get("value").startswith("1035"), {"H": "7.0"})
expect("lines, key outside the check (an inertia H)", False, report("lines_outside.json", snp1, **dict(base, new_case=lo)), snp1, lo)
expect("lines, report without orig", False, report("lines_noorig.json", snp1, **{k: v for k, v in base.items() if not k.startswith("orig")}), snp1, lc)
def one_gm(snp, out):                                            # one node conductance off by 0.1 %, the report's sha256 made for the changed file
    L = open(snp, "rb").read().split(b"\r\n"); g = next(i for i, x in enumerate(L) if b"Node conductances [GM]" in x)
    i = next(i for i in range(g + 1, len(L)) if re.fullmatch(rb"\s*-?\d\.\d+E[+-]\d+\s*", L[i]) and abs(float(L[i])) > 1e-3)
    L[i] = f"  {float(L[i]) * 1.001:.16E}".rjust(24).encode(); open(out, "wb").write(b"\r\n".join(L)); return out
g1 = one_gm(snp1, os.path.join(T, "lines_gm.snp"))
expect("lines, one node conductance off by 0.1 % (sha256 made for it)", False, report("lines_gm.json", g1, **base), g1, lc)
# ---- transplant: H, state v76kgb patched to v79h
tp = r"C:\PSCAD_work\claude-paper\snap\v76kgb_to_v79h.snp"; t0 = R("v2_runs", "v76kgb", "v76kgb.snp")
tb = dict(tool="snap_transplant", old_case=R("v76kg"), new_case=R("v79hkg"), donor_cases=[R("v76"), R("v79h")],
          donors=[R("v2_runs", a, b) for a, b in (("v76b1", "v76a.snp"), ("v79hb1", "v79ha.snp"), ("v76kb1", "v76kb1.snp"), ("v79hkb1", "v79hkb1.snp"))])
rt = report("tr.json", tp, **tb)
expect("transplant, correct patched file", True, rt, tp, R("v79hkgD"))
expect("transplant, unpatched file (report made for it)", False, report("tr_unpatched.json", t0, **tb), t0, R("v79hkgD"))
expect("transplant, one byte changed", False, rt, flip(tp, os.path.join(T, "tr_flip.snp")), R("v79hkgD"))
pc = case("tr_outside", R("v79hkg")); edit(pc, "v2:SyncUnit", lambda p: p["P0"].get("value").startswith("1035"), {"H": "7.0"})
expect("transplant, key outside the check (an H the donors do not hold)", False, report("tr_outside.json", tp, **dict(tb, new_case=pc)), tp, pc)
# ---- set points: snap_setpoint, the paper's state v80kb1 -> v93 (paper 2026-12-28)
sp = r"C:\PSCAD_work\claude-paper\snap\v93sp\v80kb1_to_v93.snp"; sr = json.load(open(sp.replace(".snp", ".report.json"))); sb = {k: v for k, v in sr.items() if k != "sha256"}
rs = report("sp.json", sp, **sb)
expect("set points, correct patched file", True, rs, sp, sr["new_case"])
expect("set points, one byte changed", False, rs, flip(sp, os.path.join(T, "sp_flip.snp")), sr["new_case"])
expect("set points, one byte changed (sha256 made for it)", False, report("sp_flip.json", os.path.join(T, "sp_flip.snp"), **sb), os.path.join(T, "sp_flip.snp"), sr["new_case"])
so = os.path.join(T, "sp_outside"); os.makedirs(so, exist_ok=True); shutil.copytree(os.path.join(sr["new_case"], "v2.gf81_x86"), os.path.join(so, "v2.gf81_x86"), dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.out", "*.exe", "*.o", "*.psout", "*.snp"))
shutil.copy(os.path.join(sr["new_case"], "v2.pscx"), so); edit(so, "v2:SyncUnit", lambda p: p["P0"].get("value").startswith("1035"), {"H": "7.0"})
expect("set points, key outside the check (an inertia H)", False, report("sp_outside.json", sp, **dict(sb, new_case=so, inputs=dict(sb["inputs"], case_new=so + "/v2.gf81_x86"))), sp, so)
print("TEST", "FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)
