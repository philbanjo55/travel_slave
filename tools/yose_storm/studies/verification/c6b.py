from c6 import *
storms=[('2021-01-22',8,'P',False),('2021-12-10',5,'P',True),('2022-12-06',6,'P',False),('2023-02-19',6,'M',False),('2023-03-02',4,'P',False),('2023-03-26',4,'M',False),('2024-02-27',5,'P',True),('2025-03-09',5,'P',False),('2025-03-10',4,'P',True),('2026-02-13',6,'P',True)]
res=[]
for d,L,o,strong in storms:
    d=D.fromisoformat(d); pm=read_pm(d); k,t=count(pm,L); w1=wet(pm,1); s=start(pm,L)
    res.append((d,k,o,strong,(s==2 and w1<0.5)))
print('threshold on the afternoon count (same clear day) applied to every call morning; one trip per storm (9 Mar / 10 Mar 2025 = one storm)')
for timing in (False,True):
    for X in (16,19,22,24,25,28):
        kept={}
        for d,k,o,strong,tim in res:
            if k>=X and (tim or not timing):
                key='2025-03' if d.year==2025 else str(d)
                kept.setdefault(key,o)
        p=sum(v=='P' for v in kept.values()); m=sum(v=='M' for v in kept.values())
        print('  afternoon >= %d of 31%s: %d trips, %d prizes, %d misses'%(X,' + afternoon timing intact' if timing else '',len(kept),p,m))
print('  for reference: every call 9 trips 7 prizes 2 misses; strong calls only 4 trips 4 prizes 0 misses')
for d,L in (('2022-11-04',5),('2023-01-11',8),('2023-03-25',5),('2025-12-22',5)):
    d=D.fromisoformat(d); pm=read_pm(d); a=count(G[d],L); p=count(pm,L)
    print('  afternoon-only call check',d,'clear day +%d: AM %d/%d PM %d/%d, PM wet tomorrow %.2f start +%d'%(L,a[0],a[1],p[0],p[1],wet(pm,1),start(pm,L)))
