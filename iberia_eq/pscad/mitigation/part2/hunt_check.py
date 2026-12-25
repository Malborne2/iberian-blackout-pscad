"""Oscillation check for the reactor runs: largest 8 to 35 Hz part of the Carmona voltage per 0.5 s window (20 ms phasor magnitude).
A P2 run counts only below 5 kV before the split. usage: python hunt_check.py v68limP2B_8000c ... (PSCAD_RUNS = folder of the records)"""
import os,sys,numpy as np; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); from legacy_out import load
from concurrent.futures import ThreadPoolExecutor
R=os.environ.get('PSCAD_RUNS','C:/PSCAD_work/claude-main/v2_runs')+'/'; A=np.exp(2j*np.pi/3); N=sys.argv[1:]
def one(n):
    t,c=load(R+n,'v2'); r=t-12; h=t[1]-t[0]; z=(c['V_CAR[1]']+A*c['V_CAR[2]']+A*A*c['V_CAR[3]'])*2/3*np.sqrt(1.5)*np.exp(-2j*np.pi*50*t); k=int(round(.02/h)); y=abs(np.convolve(z,np.ones(k)/k,mode='same')); o=[]
    for a in np.arange(76.6,min(r[-1],100)-.5,.5):
        m=(r>=a)&(r<a+.5); q=y[m]-np.polyval(np.polyfit(r[m]-a,y[m],2),r[m]-a); f=np.fft.rfftfreq(m.sum()*4,h); S=abs(np.fft.rfft(q*np.hanning(m.sum()),m.sum()*4))*4/m.sum(); w=(f>8)&(f<35); i=np.where(w)[0][S[w].argmax()]; o.append((round(float(a),1),round(float(S[i]),1),round(float(f[i]))))
    return n,o
with ThreadPoolExecutor(4) as e:
    for n,o in e.map(one,[x for x in N if x!='-v']): m=max(o,key=lambda x:x[1]); print(n,'largest %.1f kV at r %.1f (%d Hz)'%(m[1],m[0],m[2]),o if '-v' in N else '')
