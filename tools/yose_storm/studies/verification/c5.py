from mylib import *
from c6 import read_pm, G, PM
import math
def corr(x,y):
    n=len(x); mx=sum(x)/n; my=sum(y)/n
    sx=math.sqrt(sum((a-mx)**2 for a in x)); sy=math.sqrt(sum((b-my)**2 for b in y))
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/(sx*sy)
def mean_series(M,kind):
    out={}
    hs=sorted({h for P,T in M.values() for h in (P if kind==0 else T)})
    for h in hs:
        v=[m[kind][h] for m in M.values() if h in m[kind]]
        if len(v)>=20: out[h]=sum(v)/len(v)
    return out
pairs=0
res={0:{},1:{}}
for off in (-24,-12,-6,0,6,12,24):
    for kind in (0,1):
        X=[];Y=[]
        for fn in sorted(os.listdir(PM)):
            d=pd(fn[:8])
            if d+day not in G: continue
            pm=mean_series(read_pm(d),kind)        # hours already relabelled +12 (counted from 00 UTC of day d)
            nx=mean_series(G[d+day],kind)          # next day's 00 UTC run: its hour h = hour h+24 counted from 00 UTC of day d
            for h,v in nx.items():
                H=h+24+off
                if H in pm: X.append(pm[H]); Y.append(v)
        res[kind][off]=(corr(X,Y),math.sqrt(sum((a-b)**2 for a,b in zip(X,Y))/len(X)),len(X))
n=sum(1 for fn in os.listdir(PM) if pd(fn[:8])+day in G)
print('12 UTC runs with the next day 00 UTC run stored:',n)
for kind,name in ((0,'6-h precipitation (mean of versions)'),(1,'850 hPa temperature (mean of versions)')):
    print(name,' | '.join('%+dh r=%.3f rms=%.2f'%(o,*res[kind][o][:2]) for o in sorted(res[kind])), 'n',res[kind][0][2])
# raw hours in a 12 UTC file
M=read_pm(D(2024,2,27)); P,T=next(iter(M.values())); print('one 12 UTC file: versions',len(M),'p hours (after +12)',min(P),max(P),len(P),'t hours',min(T),max(T),len(T))
