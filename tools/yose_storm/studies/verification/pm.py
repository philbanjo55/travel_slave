import csv, gzip, glob, os, statistics as S, math
from mylib import *
PM='/tmp/claude-0/s/812067163339/scratchpad/imp_pm/gefs12/'
F0=forecasts('gefs')
def load12(d):
    out={}
    with gzip.open(PM+d.strftime('%Y%m%d')+'.csv.gz','rt') as f:
        rd=csv.reader(f); next(rd)
        for init,m,kind,h,v in rd:
            assert init==d.strftime('%Y%m%d')
            x=out.setdefault(m,({},{})); x[0 if kind=='p' else 1][int(h)+12]=float(v)     # my relabel: hours from 00 UTC of the same date
    return out
days=sorted(pd(os.path.basename(f)[:8]) for f in glob.glob(PM+'*.csv.gz'))
print('12 UTC runs:',len(days), 'versions:', sorted({len(load12(d)) for d in days}))
# ---------- claim 5: alignment against next day's 00 UTC run (and the same day's)
def corr(a,b):
    n=len(a); ma=sum(a)/n; mb=sum(b)/n
    va=sum((x-ma)**2 for x in a); vb=sum((y-mb)**2 for y in b)
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(va*vb)
def mean(mem,k,h):
    v=[m[k].get(h) for m in mem.values()]; v=[x for x in v if x is not None]
    return sum(v)/len(v) if v else None
R12={d:load12(d) for d in days}
for ref,name in ((1,'next day 00 UTC run'),(0,'same day 00 UTC run')):
    for k,kn in ((0,'6-h precip'),(1,'T850')):
        row=[]
        for off in (-24,-12,-6,0,6,12,24):
            a=[];b=[]
            for d in days:
                r=F0.get(d+ref*day)
                if r is None: continue
                for h in range(24,217,6):     # hour in the 00 UTC frame of day d
                    x=mean(R12[d],k,h+off); y=mean(r,k,h-24*ref)
                    if x is not None and y is not None: a.append(x); b.append(y)
            row.append('%+dh r=%.3f'%(off,corr(a,b)))
        print(f'  vs {name}, {kn}, mean of versions; extra shift put on the relabelled 12 UTC run: '+' | '.join(row))
# ---------- claim 6: afternoon counts
SC=0.725
def call(P,T,j,need=5.0):
    a=daysnow(P,T,j); b=daysnow(P,T,j-1) if j>1 else 0.0; c=daysnow(P,T,j-2) if j>2 else 0.0
    am=P.get(24*j+18); pm=P.get(24*j+24)
    if None in (a,b,c,am,pm): return None
    return am<=2.0 and pm<=0.3 and (a+b)*SC>=0.1 and (a+b+c)*SC>=need
def count(mem,L):
    k=tot=0
    for P,T in mem.values():
        v=[call(P,T,j) for j in ((L,L+1) if L+1<=9 else (L,))]
        if None in v: continue
        tot+=1; k+=any(v)
    return k,tot
def wet(mem,n):
    """share of versions with a snow day n days ahead: next report >= 0.1 in (scaled) or 10AM-4PM of day n over 1 mm"""
    k=tot=0
    for P,T in mem.values():
        s=daysnow(P,T,n+1); p=P.get(24*n+24)
        if s is None or p is None: continue
        tot+=1; k+=(s*SC>=0.1 or p>1.0)
    return k/tot if tot else None
calls=[('2021-01-22','01-30'),('2021-12-10','12-15'),('2022-12-06','12-12'),('2023-02-19','02-25'),('2023-03-02','03-06'),('2023-03-26','03-30'),('2024-02-27','03-03'),('2025-03-09','03-14'),('2025-03-10','03-14'),('2026-02-13','02-19')]
print('morning | clear day (L) | AM count | PM count same clear day | PM best in 3-8 | PM share with snow tomorrow / day after | AM same')
for ds,cl in calls:
    d=D.fromisoformat(ds)
    # the morning call's clear day: the best L in 3..8 on the 00 UTC run
    am=[(count(F0[d],L),L) for L in range(3,9)]
    bestL=max(am,key=lambda x:(x[0][0],-x[1]))[1]
    pmc=count(R12[d],bestL); pmbest=max((count(R12[d],L)[0],L) for L in range(3,9))
    print(f'  {ds} | {(d+bestL*day).isoformat()[5:]} (+{bestL}) [study {cl}] | {count(F0[d],bestL)[0]}/{count(F0[d],bestL)[1]} | {pmc[0]}/{pmc[1]} | {pmbest[0]} on +{pmbest[1]} | {wet(R12[d],1):.2f} / {wet(R12[d],2):.2f} | {wet(F0[d],1):.2f} / {wet(F0[d],2):.2f}')
# ---------- how far the count moves, all 49 runs
diffs=[]
for d in days:
    if d not in F0: continue
    for L in range(3,9):
        a=count(F0[d],L); p=count(R12[d],L)
        if a[1]>=25 and p[1]>=25 and a[0]>=12: diffs.append(p[0]-a[0])
print(f'cells (morning count 12+ of 31, window 3-8): {len(diffs)}; mean change {S.mean(diffs):+.2f}, sd {S.pstdev(diffs):.2f}, median |change| {S.median(abs(x) for x in diffs)}, moved 6+: {sum(abs(x)>=6 for x in diffs)}, largest {max(abs(x) for x in diffs)}')
