"""own reading of the stored forecast rows -> per morning, per target day: count, storm start. Saves calls.pkl"""
import sys,csv,gzip,glob,pickle,datetime as dt,collections,json
S='/tmp/claude-0/s/812067163339/scratchpad'; EC=S+'/ecr_study'; PR=EC+'/proj/tools/yose_storm'
sys.dont_write_bytecode=True
sys.path.insert(0,EC)
D=dt.date; day=dt.timedelta(days=1)
RT=[(-2,7.0),(-1,5.5),(0,5.3),(1,3.7),(2,1.5),(3,1.0),(4,.67),(5,0.)]
def ratio(t):
    if t<=-2: return 7.0
    if t>=5: return 0.0
    for (a,x),(b,y) in zip(RT,RT[1:]):
        if a<=t<=b: return x+(y-x)*(t-a)/(b-a)
SC=dict(reforecast=.740,gefs=.725,gefs11=1.348,ecmwf=.907,ecr=1.205)
NV=dict(reforecast=5,gefs=31,gefs11=21,ecmwf=50,ecr=10)
def member(P,T,sc):
    """per report n 1..9: snow (24h to 10AM-ish of day n: 4 buckets), am mm, pm mm; pm0"""
    snow={};am={};pm={}
    def tt(h):
        if h in T: return T[h]
        v=[T[x] for x in (h-6,h+6) if x in T]
        return sum(v)/len(v) if v else None
    for n in range(1,10):
        tot=0;ok=True
        for h in range(24*n,24*n+24,6):
            t=tt(h)
            if h not in P or t is None: ok=False;break
            tot+=P[h]/25.4*ratio(t-273.15)
        if ok: snow[n]=tot*sc
        if 24*n+18 in P and 24*n+24 in P: am[n]=P[24*n+18]; pm[n]=P[24*n+24]
    return snow,am,pm,P.get(24)
def hit(m,j,need=5.):
    s,am,pm,_=m
    if any(x>=1 and x not in s for x in (j,j-1,j-2)) or j not in am: return None
    a,b,c=[s.get(x,0) for x in (j,j-1,j-2)]
    return am[j]<=2.0 and pm[j]<=.3 and a+b>=.1 and a+b+c>=need
def wet(ms,n):
    k=t=0
    for s,am,pm,p0 in ms:
        p=p0 if n==0 else pm.get(n)
        if n+1 not in s or p is None: continue
        t+=1;k+=s[n+1]>=.1 or p>1.0
    return k/t if t else None
def start(w,L):
    e=next((n for n in (L-1,L-2,L) if 0<=n<=8 and w[n] is not None and w[n]>=.5-1e-9),None)
    if e is None: return None
    while e>0 and w[e-1] is not None and w[e-1]>=.5-1e-9: e-=1
    return e
def rows(src):
    F={}
    if src=='ecr':
        import numpy as np; raw={}
        for y in range(2016,2023): raw.update(pickle.load(open(f'{EC}/cache/ecr_{y}.pkl','rb')))
        new={}
        for c,s,i in raw:
            if c=='a': new[i]=max(new.get(i,''),s)
        off=(-.87,-.76,.06)
        for i,s in new.items():
            p,t=raw[('a',s,i)]; ms={}
            for m in range(10):
                T={24*k:float(t[m,k]) for k in range(11)}
                for k in range(10):
                    for j in (1,2,3): T[24*k+6*j]=float(t[m,k]+(t[m,k+1]-t[m,k])*j/4+off[j-1])
                ms[m]=({6*(h+1):float(p[m,h]) for h in range(40)},T)
            F[D(int(i[:4]),int(i[4:6]),int(i[6:8]))]=ms
        return F
    for f in sorted(glob.glob(f'{PR}/{src}/*.csv.gz')):
        if 'summary' in f: continue
        for r in csv.DictReader(gzip.open(f,'rt')):
            i=r['init']; i=D(int(i[:4]),int(i[4:6]),int(i[6:8]))
            m=F.setdefault(i,{}).setdefault(r['member'],({},{}))
            v=float(r.get('value') or r.get('near'))
            if src=='ecmwf' and i<D(2024,2,29) and r['kind']=='p': v/=.89
            m[0 if r['kind']=='p' else 1][int(r['hour'])]=v
    return F
def go(src):
    out={}
    for i,mem in rows(src).items():
        if i.month not in (11,12,1,2,3,4) or i<D(1999,11,1): continue
        ms=[member(P,T,SC[src]) for P,T in mem.values()]
        w={n:wet(ms,n) for n in range(9)}; o=[]
        for L in range(2,10):
            k=t=0
            for m in ms:
                hs=[hit(m,j) for j in range(L,min(L+2,10))]
                if None in hs: continue
                t+=1;k+=any(hs)
            if t<.8*NV[src]: continue
            sf=start(w,L); o.append((L,k,t,sf))
        out[i]=(o,w)
    return src,out
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor as X
    with X(5) as ex: A=dict(ex.map(go,SC))
    pickle.dump(A,open(S+'/lateall_a/calls.pkl','wb'))
    for s in A: print(s,len(A[s]),min(A[s]),max(A[s]))
    import collections
    for s in A: print(s,sorted(collections.Counter(i.year+(i.month>6) for i in A[s]).items()))
