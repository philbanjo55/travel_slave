from mylib import *
import statistics as st
CLOS=[('2019-02-05','2019-02-06','de facto 2019'),('2021-01-19','2021-01-31','wind 2021'),('2023-02-25','2023-03-17','formal 2023'),('2024-03-01','2024-03-03','pre-emptive 2024'),('2026-02-19','2026-02-20','formal 2026')]
CLOS=[(D.fromisoformat(a),D.fromisoformat(b),c) for a,b,c in CLOS]
rows=[]
for src,sc in (('gefs11',1.348),('gefs',0.725)):
    F=load_fc(src)
    for i in sorted(F):
        if i.month not in (11,12,1,2,3,4): continue
        best=[]; when=[]
        for P,T in F[i].values():
            s={}
            for n in range(1,7):
                hs=[n*24+k for k in (0,6,12,18)]
                if all(P.get(h) is not None and t_at(T,h) is not None for h in hs): s[n]=sc*sum(P[h]/25.4*ratio(t_at(T,h)-273.15) for h in hs)
            m=[(s[n]+s[n-1]+s[n-2],n) for n in range(3,7) if all(k in s for k in (n,n-1,n-2))]
            if m: best.append(max(m)[0])
        if len(best)<15: continue
        rows.append((i,st.median(best),src))
for thr in (12,14,16,18,20):
    fl=[r for r in rows if r[1]>=thr]; ev=[]
    for r in fl:
        if ev and (r[0]-ev[-1][-1][0]).days<=6: ev[-1].append(r)
        else: ev.append([r])
    out=[]; hits=set()
    for e in ev:
        a,b=e[0][0],e[-1][0]; tag=None
        for ca,cb,cn in CLOS:
            if a<=cb and ca<=b+8*day: tag=cn; hits.add(cn)
        out.append('%s (%.0f in)%s'%(a,max(x[1] for x in e),' = '+tag if tag else ''))
    print('forecast median 3-day snow (days 1-6, the watcher\'s own reading) >= %d in: %d storms; closures marked %d of 5 %s; other storms %d'%(thr,len(ev),len(hits),sorted(hits),sum(' = ' not in o for o in out)))
    print('     ',' | '.join(out))
