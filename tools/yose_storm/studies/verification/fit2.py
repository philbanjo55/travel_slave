import random, statistics, collections
from mylib import *
from fit import med2, fit
rng=random.Random(11)
T0=Truth(False); T1=Truth(True)
FC={s:forecasts(s) for s in ('gefs','ecmwf','gefs11','reforecast')}
M={s:med2(FC[s]) for s in FC}
def q(x,p): x=sorted(x); return x[int(p*(len(x)-1))]
print('--- winter bootstrap of the count-match scale (2000 resamples), bad rows dropped and kept')
for s in ('gefs','ecmwf','gefs11','reforecast'):
    for tr,name in ((T0,'kept'),(T1,'dropped')):
        inits=sorted(i for i in FC[s] if usable(i,tr.end))
        byw=collections.defaultdict(list)
        for i in inits: byw[wyear(i)].append(i)
        ws=sorted(byw); res=[]
        for _ in range(2000):
            pick=[rng.choice(ws) for _ in ws]
            ii=[i for w in pick for i in byw[w]]
            r=fit(M[s],tr,ii)[0]
            if r: res.append(r)
        loo=[fit(M[s],tr,[i for i in inits if wyear(i)!=w])[0] for w in ws]
        print(f'  {s:10} {name:8} fit {fit(M[s],tr,inits)[0]:.3f} | boot 5-50-95%: {q(res,.05):.3f} {q(res,.5):.3f} {q(res,.95):.3f} | leave one winter out: '+' '.join('%.3f'%x for x in loo))
print('--- other yardsticks for the same scale (bad rows dropped / kept): count match at other bars and leads')
def medn(F,n):
    out={}
    for i,mem in F.items():
        v=[]
        for P,Tt in mem.values():
            a=daysnow(P,Tt,n); b=daysnow(P,Tt,n-1) if n>1 else 0.0
            if a is None or b is None: continue
            v.append(a+b)
        if v: v.sort(); out[i]=v[len(v)//2]
    return out
for s in ('gefs','ecmwf'):
    for n in (2,3,4,5):
        Mn=medn(FC[s],n)
        row=[]
        for need in (1.0,2.99,5.0,8.0):
            for tr in (T1,T0):
                ii=[i for i in sorted(Mn) if usable(i,tr.end) and tr.two(i+n*day) is not None]
                obs=sum(tr.two(i+n*day)>=need for i in ii)
                vals=sorted((Mn[i] for i in ii),reverse=True)
                row.append('%.3f(%d)'%(need/vals[obs],obs) if vals[obs]>0 else 'n/a')
        print(f'  {s} lead {n}d: bar 1in drop/keep {row[0]} {row[1]} | 3in {row[2]} {row[3]} | 5in {row[4]} {row[5]} | 8in {row[6]} {row[7]}')
    # ratio of totals on days where either is >= 1 in, lead 2
    Mn=medn(FC[s],2)
    for tr,name in ((T1,'dropped'),(T0,'kept')):
        ii=[i for i in sorted(Mn) if usable(i,tr.end) and tr.two(i+2*day) is not None]
        so=sum(tr.two(i+2*day) for i in ii); sf=sum(Mn[i] for i in ii)
        print(f'     totals, lead 2, {name}: station {so:.0f} in / forecast median {sf:.0f} in (unscaled) = {so/sf:.3f}')
print('--- ECMWF against GEFS on shared start days: the ECMWF scale that calls 3 in+ (two days ahead) as often as scaled GEFS does')
sh=sorted(i for i in FC['ecmwf'] if i in FC['gefs'] and i.month in (11,12,1,2,3))
for gs in (0.725,0.663):
    cnt=sum(M['gefs'][i]*gs>=2.99 for i in sh); vals=sorted((M['ecmwf'][i] for i in sh),reverse=True)
    print(f'  shared days {len(sh)}; GEFS at {gs}: {cnt} days at 3 in+ -> ECMWF scale {2.99/vals[cnt]:.3f} (range one count either side {2.99/vals[cnt-1]:.3f}-{2.99/vals[cnt+1]:.3f})')
    for need in (5.0,):
        cnt=sum(M['gefs'][i]*gs>=need for i in sh)
        print(f'     same at 5 in+: {cnt} days -> ECMWF scale {need/vals[cnt]:.3f}')
