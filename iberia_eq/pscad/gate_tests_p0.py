import subprocess,sys,json,hashlib,os
W="C:/PSCAD_work/claude-main"; P=f"{W}/snap_t/P0r"; os.chdir(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,".")
import snap_gate as g, snap_setpoint as sp
def run(rep,snp,work):
    r=subprocess.run([sys.executable,"-c",f"import snap_gate as g; g.patched(r'{rep}', r'{snp}', r'{work}')"],capture_output=True,text=True)
    return r.returncode,((r.stdout+r.stderr).strip().splitlines() or [""])
def show(name,x): print(f"{name}: exit {x[0]} | {' / '.join(l.strip() for l in x[1][-3:] if 'only one of' not in l)[:230]}")
rep,snp=f"{P}/P0r.report.json",f"{P}/P0r.snp"
show("1 P0r, copy of v100 marked", run(rep,snp,f"{W}/don_p0"))
show("2 report missing", run(f"{P}/no_such.report.json",snp,f"{W}/don_p0"))
I=json.load(open(rep))["inputs"]; so=sp.slots(I["case_old"])[0]; O,T=sp.R(I["snp"]),sp.R(snp)
print("3 rule on P0r itself:", g.setpoint_changes(O,T,so))
B=list(T); q=[p for p in sp.sec(O,"STOF") if p not in {sp.sec(O,"STOF")[i-1] for _,i,_ in so}][0]; sp.put(B,q,sp.val(B,q)+1.0); print("4 one other value changed:", g.setpoint_changes(O,B,so)[0])
print("5 STOF changed, STOR not (the old P0.snp):", g.setpoint_changes(O,sp.R(f"{W}/snap_t/P0/P0.snp"),so)[0])
H,hs=sp.stor(O,so); F=sp.sec(O,"STOF"); j=next(k for k,((_,i,_),_) in enumerate(zip(so,hs)) if sp.val(O,F[i-1])!=sp.val(T,F[i-1])); B=list(T); sp.put(B,H[hs[j]],sp.val(T,H[hs[j]])+1e-3); print("6 new STOR differs from new STOF:", g.setpoint_changes(O,B,so)[0])
show("7 old P0.snp with its old report", run(f"{W}/snap_t/P0/P0.report.json",f"{W}/snap_t/P0/P0.snp",f"{W}/don_p0"))
show("8 another case started (v98)", run(rep,snp,f"{W}/v98"))
show("9 not marked SCREENING_ONLY", run(rep,snp,f"{W}/don_p0n"))
show("10 synthetic extra gain parameter", run(rep,snp,f"{W}/don_one"))
show("11 T5r (snap_transplant) report", run(f"{W}/snap_t/T5/T5.report.json",f"{W}/snap_t/T5/T5.snp",f"{W}/v97kgT5r"))
