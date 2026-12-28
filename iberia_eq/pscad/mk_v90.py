"""Writes the specs, job files and stage-B gate of the v90 order (paper 2026-12-28, paper RUNLOG sec 54) from the v80 files, so the lines are copies by construction."""
import re
L = {l.split("|")[0].strip(): l.strip().split("|", 1)[1].strip() for l in open("stagec_v80.txt", encoding="utf-8") if "|" in l and not l.startswith("#")}
def change(s, key, val):
    s, n = re.subn(rf"(?<!\S){key}=\S+", f"{key}={val}", s); assert n == 1, (key, n); return s
new = L["v80kgCp"]
new = change(new, "t2z", "BAD:1.26,CAC:1.46,SCE:2.9,PT_S:3.1")
new = change(new, "v3z", "BAD:456.62:2.9,CAC:448.26:2.9,SCE:458.24:2.9,PT_S:440.80:3.3,WAN:447.80:2.9,GRA:448.60:2.9,SE:443.88:2.9")
cn = new + " pat=patch_gateon.py:;patch_netload.py:--mw=2300,--ma=49.6"
rf = "646.67:76.443,161.11:76.82,131.11:77.52,611.11:77.78,130:77.94,120:78.36,87.22:78.41,170:78.68,171.11:78.846,588.89:78.951"
cf = change(cn, "rforce", rf); cz = change(cf, "pat", "patch_gateon.py:;patch_netload.py:--ma=49.6")
k = L["v80k"] + " alpha=1.2"
open("stagec_v90.txt", "w", encoding="utf-8", newline="\n").write("# paper 2026-12-28: v90 order. k lines = v80k + alpha=1.2; C lines = v80kgCp + NEW (net load, filters off after a trip, later stage delays)\n" +
    "".join(f"{n} | {v}\n" for n, v in (("v80Lk", k), ("v90k", k), ("v92k", k), ("v80kgCn", cn), ("v80kgCf", cf), ("v80kgCz", cz), ("v80LkgC", cn))))
J = {l.split("|")[0].strip(): [x.strip() for x in l.strip().split("|", 3)] for l in open("queue_jobs_s36v80.txt", encoding="utf-8") if "|" in l and not l.startswith("#")}
G80 = J["G80"][3]; SPEC = "iberia_eq/pscad/stagec_v90.txt"; CD = "cd /c/PSCAD_work/claude-main/w36 && python iberia_eq/pscad/"
def K(base, name): return f"{CD}make_stagec.py --base {base} --from b1 --pre-from {base} --cpus {{cpu}} --spec {SPEC} --only {name}"
def G(src, name):
    s = G80.replace("--base v80k --from b2 --name v80kg ", f"--base {src} --from b2 --name {name} "); assert s != G80; return s
open("queue_jobs_s36v80L.txt", "w", encoding="utf-8", newline="\n").write("# paper 2026-12-28: v80L = v80 from r 0 with load P exponent 1.2; C80L is queued with the stage C runs\n" +
    f"K80L | 1 | - | {K('v80', 'v80Lk')}\nG80L | 1 | ok:K80L | {G('v80Lk', 'v80Lkg')}\n")
EXTRA = ('--set "master:upramp|X1=0.3|Y2=0.9" --set "SyncUnit|P0=1035.0|Pmec=-0.170" --set "SyncUnit|P0=621.0|Pmec=-0.114" --set "SyncUnit|P0=414.0|Pmec=-0.204" '
         '--set "SyncUnit|V0=1.03177|Pmec=-0.133" --set "SyncUnit|P0=330.0|Pmec=0.000000"')   # no single parameter is unique to the 535 MW unit at V0 1.03177: set by V0, then put the 330 MW unit back to 0
for v, lce, allow in (("v90", "1.5", "SyncUnit.Pmec,upramp.Y2"), ("v92", "1.375", "SyncUnit.Pmec,upramp.Y2,L_CEW")):
    out = [f"# paper 2026-12-28: cold chain {v} = v80 + orders 0.9 + four unit trims; L_CEW {lce}; stage C held"]
    for j in ("A", "B"):
        c = J[j + "80"][3].replace("--name v80 ", f"--name {v} ").replace("--a-from v80 ", f"--a-from {v} ").replace("L_CEW=1.5", f"L_CEW={lce}")
        if j == "B":
            c, n = re.subn(r"--verify-ref \S+ --verify-allow \S+", f"--verify-ref C:/PSCAD_work/claude-main/v80/v2.pscx --verify-allow {allow}", c); assert n == 1
        out.append(f"{j}{v[1:]} | 1 | {'-' if j == 'A' else 'ok:A' + v[1:]} | {c} {EXTRA}")
    out += [f"S{v[1:]} | 0 | ok:B{v[1:]} | {CD}v90_check.py --run {v}b", f"K{v[1:]} | 1 | ok:S{v[1:]} | {K(v, v + 'k')}", f"G{v[1:]} | 1 | ok:K{v[1:]} | {G(v + 'k', v + 'kg')}"]
    open(f"queue_jobs_s36{v}.txt", "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
