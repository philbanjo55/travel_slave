from mylib import *
import statistics as st
VAL=station('USC00049855'); HET=station('USC00043939')
def sn(d):
    v=snow1(VAL,d)
    return v if v is not None else snow1(HET,d)
cases=[('2011-03-18','reforecast',0.74),('2017-01-19','gefs11',1.348),('2019-02-02','gefs11',1.348),('2019-11-25','gefs11',1.348),('2021-12-23','gefs',0.725),('2023-02-21','gefs',0.725),('2024-02-28','gefs',0.725),('2026-02-15','gefs',0.725),('2026-02-15','ecmwf',0.907),('2023-11-01','ecmwf',0.907)]
F={}
print('run read | set | forecast: largest 3-report snow in days 1-6, median of versions / 9th-decile / share of versions with 24 in+ | station: largest 3-report new snow in the same days')
for d0,src,sc in cases:
    if src not in F: F[src]=load_fc(src)
    for back in (0,2):
        i=D.fromisoformat(d0)-back*day
        if i not in F[src]: continue
        best=[]
        for P,T in F[src][i].values():
            s={}
            for n in range(1,9):
                hs=[n*24+k for k in (0,6,12,18)]
                if all(P.get(h) is not None and t_at(T,h) is not None for h in hs): s[n]=sc*sum(P[h]/25.4*ratio(t_at(T,h)-273.15) for h in hs)
            m=[s[n]+s[n-1]+s[n-2] for n in range(3,9) if all(k in s for k in (n,n-1,n-2))]
            if m: best.append(max(m))
        if not best: continue
        best.sort()
        obs=max(sum((sn(i+(n-k)*day) or 0) for k in range(3)) for n in range(3,9))
        print(i,src,'| median %.1f in, 9th decile %.1f in, max %.1f, 24 in+ in %d of %d versions | station %.1f in'%(st.median(best),best[int(.9*(len(best)-1))],best[-1],sum(b>=24 for b in best),len(best),obs))
