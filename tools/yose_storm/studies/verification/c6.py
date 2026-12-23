from mylib import *
import statistics as st, math, sys
PM='/tmp/claude-0/s/812067163339/scratchpad/imp_pm/gefs12/'
SC=0.725
def read_pm(d):
    fn=PM+d.strftime('%Y%m%d')+'.csv.gz'
    if not os.path.exists(fn): return None
    M={}
    for r in csv.DictReader(gzip.open(fn,'rt')):
        m=M.setdefault(r['member'],({}, {})); m[0 if r['kind']=='p' else 1][int(r['hour'])+12]=float(r['value'])   # the alignment: hour + 12
    return M
G=load_fc('gefs')
def member(P,T):
    snow={}; dry={}
    for n in range(1,10):
        hs=[n*24+k for k in (0,6,12,18)]
        if all(P.get(h) is not None and t_at(T,h) is not None for h in hs):
            snow[n]=SC*sum(P[h]/25.4*ratio(t_at(T,h)-273.15) for h in hs)
        a,b=P.get(n*24+18),P.get(n*24+24)
        if a is not None and b is not None: dry[n]=(a<=2.0 and b<=0.3)
    return snow,dry
def hit(m,j,need=5.0):
    snow,dry=m
    a=snow.get(j)
    if a is None: return None
    b=snow.get(j-1); c=snow.get(j-2)
    if (b is None and j>1) or (c is None and j>2): return None
    b=b or 0; c=c or 0
    if j not in dry: return None
    return dry[j] and (a+b)>=0.1 and (a+b+c)>=need
def count(M,n):
    k=tot=0
    for key,(P,T) in M.items():
        m=member(P,T)
        if not all(x in m[0] and x in m[1] for x in range(1,9)): continue     # as the watcher: complete to day 8
        hs=[hit(m,j) for j in (n,n+1)]
        if None in hs: continue
        tot+=1; k+=any(hs)
    return k,tot
def wet(M,n):
    k=tot=0
    for key,(P,T) in M.items():
        m=member(P,T); s=m[0].get(n+1); p=P.get(n*24+24)
        if s is None or p is None: continue
        tot+=1; k+=(s>=0.1 or p>1.0)
    return k/tot if tot else None
def start(M,L,thr=0.5):
    e=None
    for n in (L-1,L-2,L):
        if n<0 or n>8: continue
        w=wet(M,n)
        if w is not None and w+1e-9>=thr: e=n; break
    if e is None: return L
    while e-1>=0:
        w=wet(M,e-1)
        if w is None or w+1e-9<thr: break
        e-=1
    return e
if __name__=='__main__':
    calls=[('2021-01-22','2021-01-30','prize'),('2021-12-10','2021-12-15','prize'),('2022-12-06','2022-12-12','prize'),('2023-02-19','2023-02-25','MISS snow no view'),('2023-03-02','2023-03-06','prize'),
           ('2023-03-26','2023-03-30','MISS part'),('2024-02-27','2024-03-03','prize'),('2025-03-09','2025-03-14','prize'),('2025-03-10','2025-03-14','prize'),('2026-02-13','2026-02-19','prize')]
    print('morning    clear day  | AM cnt | PM cnt same clear day | PM cnt best of clear day -1/0/+1 | AM: wet tmrw, start | PM: wet tmrw, start | prev-day PM cnt | outcome')
    diffs=[]
    for d,x,o in calls:
        d=D.fromisoformat(d); x=D.fromisoformat(x); L=(x-d).days
        am=G[d]; pm=read_pm(d); pv=read_pm(d-day)
        a=count(am,L); p=count(pm,L)
        pb=max(count(pm,n)[0] for n in (L-1,L,L+1) if 1<=n<=8)
        diffs.append(p[0]-a[0])
        pvc=count(pv,L+1) if pv and L+1<=8 else None
        print(d,x,'| %2d/%d | %2d/%d | %2d | %.2f +%d | %.2f +%d | %s | %s'%(a[0],a[1],p[0],p[1],pb,wet(am,1),start(am,L),wet(pm,1),start(pm,L),'-' if pvc is None else '%d/%d'%pvc,o))
    print('PM - AM count, same clear day:',diffs,'mean %.1f sd %.1f rms %.1f'%(st.mean(diffs),st.pstdev(diffs),math.sqrt(sum(x*x for x in diffs)/len(diffs))))
    # all fetched afternoons: every cell (L 3..8) where AM or PM count >= 16 (5 in 10)
    dd=[]
    for fn in sorted(os.listdir(PM)):
        d=pd(fn[:8])
        if d not in G: continue
        pm=read_pm(d)
        for L in range(3,9):
            a=count(G[d],L); p=count(pm,L)
            if a[1]>=25 and p[1]>=25 and a[0]>=16: dd.append(p[0]-a[0])
    print('all 49 fetched days, cells 3-8 days ahead with the morning count at 5 in 10+: n',len(dd),'mean %.1f sd %.1f; |diff|>=5 in %d'%(st.mean(dd),st.pstdev(dd),sum(abs(x)>=5 for x in dd)))
