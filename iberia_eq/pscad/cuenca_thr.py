# usage (from the executor tree iberia_eq/pscad): python cuenca_thr.py <case> <path of cuenca_volt.py>
# Cuenca trip time (plain 1.2 s timer, reset below threshold) against the threshold, from the recorded dq voltage
import sys
src=open(sys.argv[2]).read().split("w=lambda")[0]; exec(src)
m=r>76.35; R_=r[m]; V=v[m]; out=[]
def trip(th):
    s=None
    for a,b in zip(R_,V):
        if b>th:
            s=a if s is None else s
            if a-s>=1.2: return round(a,2)
        else: s=None
print(KK,"trip time by threshold:",{th:trip(th) for th in (1.081,1.083,1.0845,1.086,1.0875,1.089,1.0905,1.092,1.094)})
