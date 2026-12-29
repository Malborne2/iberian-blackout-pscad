import subprocess,sys,json,hashlib,os
W="C:/PSCAD_work/claude-main"; P=f"{W}/snap_t/P0"; os.chdir(f"{W}/w36/iberia_eq/pscad")
def run(mod,rep,snp,work):
    r=subprocess.run([sys.executable,"-c",f"import {mod} as g; g.patched(r'{rep}', r'{snp}', r'{work}')"],capture_output=True,text=True)
    return r.returncode,((r.stdout+r.stderr).strip().splitlines() or [""])
def show(name,x): print(f"{name}: exit {x[0]} | {' / '.join(l.strip() for l in x[1][-3:])[:260]}")
show("1 P0, copy of v100 marked", run("snap_gate",f"{P}/P0.report.json",f"{P}/P0.snp",f"{W}/don_p0"))
show("2 report missing", run("snap_gate",f"{P}/no_such.report.json",f"{P}/P0.snp",f"{W}/don_p0"))
L=open(f"{P}/P0.snp","rb").read().decode("latin1").split("\r\n"); sys.path.insert(0,"."); import snap_setpoint as sp
q=sp.sec(L,"STOF")[0]; sp.put(L,q,sp.val(L,q)+1.0); open(f"{P}/test_bad.snp","wb").write("\r\n".join(L).encode("latin1"))
R=json.load(open(f"{P}/P0.report.json")); R["sha256"]=hashlib.sha256(open(f"{P}/test_bad.snp","rb").read()).hexdigest(); json.dump(R,open(f"{P}/test_bad.report.json","w"))
show("3 one value outside the slots changed (test copy)", run("snap_gate",f"{P}/test_bad.report.json",f"{P}/test_bad.snp",f"{W}/don_p0"))
show("4 another case started (v97)", run("snap_gate",f"{P}/P0.report.json",f"{P}/P0.snp",f"{W}/v97"))
show("5 not marked SCREENING_ONLY", run("snap_gate",f"{P}/P0.report.json",f"{P}/P0.snp",f"{W}/don_p0n"))
T=f"{W}/snap_t/T5"
a=run("_gate_before_tmp",f"{T}/T5.report.json",f"{T}/T5.snp",f"{W}/v97kgT5r"); b=run("snap_gate",f"{T}/T5.report.json",f"{T}/T5.snp",f"{W}/v97kgT5r")
show("6 T5r report, gate before", a); show("6 T5r report, gate after", b); print("6 same result:", a==b)
