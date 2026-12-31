import re,sys,json,warnings,numpy as np
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings('ignore'); sys.path.insert(0,'C:/PSCAD_work/claude-paper/repo/iberia_eq/pscad'); from legacy_out import load
G=np.array([77.9,78.1,78.3,78.5,78.7,78.9,79.1,79.3,79.5,79.8,80.1]); AREA={'GRA':1421.11,'BAD':1536.67,'WAN':1902.22,'CAC':1541.67,'SCE':3988.89,'CYL':998.89,'SE':1497.78,'VAL':2015.56,'ARA':1784.44,'PT_S':2978.89}
def job(rec):
    t,c=load('C:/PSCAD_work/claude-main/v2_runs/'+rec,'v2'); r=np.asarray(t)-12; L=len(r); k=int(.06/np.median(np.diff(r))); s=lambda y:np.convolve(np.asarray(y,float)[:L],np.ones(k)/k,'same'); w=(r>76.1)&(r<78.2)
    B={b:s(np.sqrt(sum(np.asarray(c[f'V_{b}[{i}]'],float)[:L]**2 for i in(1,2,3))))/400 for b in AREA}; o={}
    for i in range(1,25):
        if f'RES_Plant({i}):VDF' not in c: continue
        x=lambda n:np.asarray(c[f'RES_Plant({i}):{n}'],float)[:L]; v=s(x('VDF')); b=min(B,key=lambda b:np.mean((v[w]-B[b][w])**2)); p=s(x('VD')*x('ID')+x('VQ')*x('IQ')); q=s(x('VQ')*x('ID')-x('VD')*x('IQ'))
        tr=np.flatnonzero(x('STGSH')<.01); first=r[tr[0]] if len(tr) else 99
        o[i]=(b,first,np.interp(G,r,p),np.interp(G,r,q),np.interp(G,r,x('STGSH')))
    band=sum(np.interp(G,r,np.asarray(c[k],float)[:L])*0 for k in c if k.startswith('PV2s_'))
    pf=np.interp(G,r,s(c['PFR'])); sy=sum(s(c[k]) for k in c if k.startswith('SyncUnit') and k.endswith('POUT')); sq=sum(s(c[k]) for k in c if k.startswith('SyncUnit') and k.endswith('QOUT'))
    return rec,o,np.interp(G,r,sy),np.interp(G,r,sq)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as ex: A=list(ex.map(job,['v112kgCtc','v112kgCvc']))
    print('r',G)
    tot={}
    for rec,o,sy,sq in A:
        P=Q=0; best={}
        for i,(b,first,p,q,sh) in o.items():
            if first<79.2: continue
            best.setdefault(b,[]).append(i)
            if b in AREA and b!='PT_S': P=P+p*AREA[b]; Q=Q+q*AREA[b]
        print(rec,{b:v for b,v in best.items()}); print(' area plants P MW',np.round(P).astype(int)); print(' area plants Q',np.round(Q).astype(int)); print(' sync P',np.round(sy,2)); print(' sync Q',np.round(sq,2)); tot[rec]=(P,Q)
        for b in('SCE','VAL','WAN'):
            i=best[b][-1]; print('  ',b,'P pu',np.round(o[i][2],2),'Q pu',np.round(o[i][3],2),'share',np.round(o[i][4],2))
    a,b=A; print('volt-clock dP',np.round(tot[b[0]][0]-tot[a[0]][0]).astype(int),'dQ',np.round(tot[b[0]][1]-tot[a[0]][1]).astype(int))
