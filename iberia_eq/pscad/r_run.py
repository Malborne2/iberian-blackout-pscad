"""v112r: v112 with every setting of v112ge2Cw from the start, Granada and Badajoz 4a plain relays (paper 2026-12-31).
  k           stages K, G, C to r 88 from the v112 cold snapshot (v112a.snp), 4a 1.0746 / 9.9 s from r 0
  kq          the same chain with 4a 1.0731 / 9.9 s from r 0: no setting changes during the run (paper 2027-01-02)
  q           kq with the final (middle) group delays MID (paper 2027-01-02)
  q2          q with Granada Vt1 GRA from r 0, stage K only
  fa|fb       the final chains from r 0 (paper 2027-01-02): A = the v112r4 values, B = v112r3 with 4a delay 10.13 s
  g1|g2|g3    stages G and C (r 55-88) from v112kb1: Badajoz 4a relay test at 1.0703/11, 1.0746/9.9, 1.0661/12.4 s
usage: python r_run.py <k|g1|g2|g3> <cpu> [--dry]      (STAGE_CHECK_ONLY=1 builds and checks, no run)"""
import ast, os, re, subprocess, sys
import v112_run as v
AL = dict(k=("1.0746", "9.9"), g1=("1.0703", "11"), g2=("1.0746", "9.9"), g3=("1.0661", "12.4"), kq=("1.0731", "9.9"), q=("1.0731", "9.9"), q2=("1.0731", "9.9"), fa=("1.0731", "9.9"), fb=("1.0731", "10.13"), fa2=("1.0731", "9.86"), fc=("1.0731", "9.9"), fd=("1.0731", "9.86"), fe=("1.0731", "9.86"), fg=("1.0731", "9.88"), ff=("1.0731", "9.82"))
SHORT = (("1902.22", "0.05"), ("1541.67", "0.05"), ("3988.89", "0.3"), ("1536.67", "0.6"), ("1421.11", "0.85"), ("1497.78", "1.05"))   # chain "v112 G" (paper 2027-01-02)
FINAL = dict(fa=("1.03141", "0.86"), fb=("1.03147", "0.5"), fa2=("1.03141", "0.86"), fc=("1.03141", "0.86"), ff=("1.03141", "0.86"), fd=("1.03131", "0.86"), fe=("1.03151", "0.86"), fg=("1.03141", "0.86"))   # Granada Vt1, Tt1 of the two final chains (paper 2027-01-02, RUNLOG sec 474)
GRA = "1.03147"   # Granada Vt1 chosen from the measurement run (RUNLOG sec 466)
MID = (("1902.22", "0.05"), ("1541.67", "0.05"), ("3988.89", "0.4"), ("1536.67", "0.7"), ("1421.11", "0.95"), ("1497.78", "1.15"))   # group stage-1 delays, paper 2027-01-02: WAN CAC SCE BAD GRA SE
def built(case):
    log = open(os.path.join(v.HERE, f"build_{case}.log"), encoding="utf-8", errors="replace").read()
    return ast.literal_eval(re.search(r"sets: (\[.*\])", log).group(1))
# Part II 3.0 first stages (paper 2027-01-02): final A values (fa2) from r 0 plus the lever of the measure's own v112 stage K
MEASURE = dict(ref=("v112", "v112k"), gfm=("v112gfm", "v112gfmk"), p1=("v112p1", "v112p1k"), p4=("v112p4", "v112p4k"), p10=("v112", "v112p10s800k"),
               p4e=("v112", "v112p4ek"), gfm34=("v112gfm", "v112gfm34k"), p3f=("v112", "v112p3fk"), p7=("v112p7", "v112p7k"))
what, cpu = sys.argv[1], sys.argv[2]
code = None
if what.startswith("A"): code, what = what[1:], "fa2"
first = built(MEASURE[code][1]) if code else built("v112k") if what in ("k", "kq", "q", "q2", "fa", "fb", "fa2", "fc", "fd", "fe", "ff", "fg") else v.g_sets("ref2")
merged, pats = {}, []
for s in first + built("v112ge2Cw"):
    d, sel, kv = s.split("|", 2)
    if d == "PATCH":
        if s not in pats: pats.append(s)
        continue
    merged.setdefault((d, sel), {}).update(x.split("=", 1) for x in kv.split(","))
merged[("RES_Plant", "Sbase=394.44")].update(Trel="0.15", Tt1="0.5")
merged[("RES_Plant", "Sbase=646.67")].update(Vt1=AL[what][0], Tt1=AL[what][1])
if what == "q2": merged[("RES_Plant", "Sbase=394.44")]["Vt1"] = GRA
if what in FINAL: merged[("RES_Plant", "Sbase=394.44")].update(Vt1=FINAL[what][0], Tt1=FINAL[what][1])
if what in ("q", "q2", "fa", "fb", "fa2", "fc", "fd", "fe", "ff", "fg"):
    for sb, tt in (SHORT if what == "fg" else MID): merged[("RES_Plant", "Sbase=" + sb)]["Tt1"] = tt
hyst = [p for p in pats if "patch_hyst.py" in p]; assert len(hyst) == 1
plain = re.search(r"--plain (\S+)", hyst[0]).group(1)
pats[pats.index(hyst[0])] = hyst[0].replace("--plain " + plain, "--plain " + plain + ",394.44,646.67")
if code in ("gfm", "gfm34", "p1"):              # trips also reduce grid-forming / voltage-control plants (sec 229); before gate-on
    i = next(k for k, p in enumerate(pats) if "patch_gateon.py" in p); assert not any("patch_ctltrip" in p for p in pats); pats.insert(i, "PATCH|patch_ctltrip.py|")
sets = [f"{d}|{sel}|" + ",".join(f"{a}={b}" for a, b in m.items()) for (d, sel), m in merged.items()] + pats
name, base, frm = ("v112r" + what, "v112", "b1") if what in ("k", "kq", "q", "q2", "fa", "fb", "fa2", "fc", "fd", "fe", "ff", "fg") else (f"v112rG4p{what[1]}", "v112k", "b2")    # tag <name>b1 / <name>b: the run guard watches it
if what in FINAL: name = "v112" + what
if code: name, base = "v112A" + code, MEASURE[code][0]
a = [sys.executable, os.path.join(v.HERE, "stage_variant.py"), "--base", base, "--from", frm, "--name", name, "--cpu", cpu, "--dur-c", "100"] + ([] if what == "q2" or code else ["--through"])          # q2: stage K only, its signals are compared before stage G
os.environ["PSCAD_COLLAPSE_STOP"] = "1"          # stop 5 s after a collapse
for s in sets: a += ["--set", s]
print(name, "from", base, frm, len(sets), "sets")
if "--dry" in sys.argv:
    print("\n".join(s for s in sets if "646.67" in s or "394.44" in s or s.startswith("PATCH"))); sys.exit()
os.chdir(v.W + "/w36"); raise SystemExit(subprocess.run(a).returncode)
