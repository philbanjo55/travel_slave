import json,glob,datetime as dt,sys
import numpy as np
D='/tmp/claude-0/s/812067163339/scratchpad/odds/'
W={}
for f in sorted(glob.glob(D+'wx_*.json')):
    for x in json.load(open(f)): W.setdefault((x['d'],x['k']),{}).setdefault(x['h'],{}).update(x['c'])
TR={}
for x in json.load(open(D+'truth.json')): TR.setdefault(x['d'],{})[x['h']]=(1-x['x'],x['cams'] or 0)
MOD=['ecmw','gem_','gfs_','icon','ukmo']
H=range(8,17)
def day(s): return dt.date.fromisoformat(s)
def pred(d,k):
    """per hour: mean over models of the 3-hour mean cloud; and ECMWF alone"""
    w=W.get((d,k)); 
    if not w or len(w)<8: return None
    out=[]
    for h in H:
        ms=[]
        for m in MOD:
            v=[w[q][m] for q in(h-1,h,h+1) if q in w and m in w[q]]
            if v: ms.append(np.mean(v))
        if len(ms)<3: return None
        out.append(np.mean(ms))
    return np.array(out)
def truth(d,mincam=0):
    t=TR.get(d)
    if not t or len(t)<8: return None
    v=[t[h][0] if h in t else np.nan for h in H]
    return np.array(v,float)
def run(v,hs,n):
    r=0
    for h in hs:
        r=r+1 if v[h-8]==1 else 0
        if r>=n: return 1
    return 0
def season(d): x=day(d); return x.year if x.month>=7 else x.year-1
def fit(X,y,l2=1e-3):
    b=np.zeros(X.shape[1])
    for _ in range(60):
        p=1/(1+np.exp(-X@b)); g=X.T@(y-p)-l2*b; Hs=(X*(p*(1-p))[:,None]).T@X+l2*np.eye(len(b)); b+=np.linalg.solve(Hs,g)
    return b
def feats(m,k): # morning / midday / late mean cloud and lead
    c=m/100; return [1,c.mean(),c.min(),(k-4)/3*(c.mean()-.7)]
DAYS=sorted(d for d in TR if (d[5:7] in('12','01')) and d>='2024-12-01' and truth(d) is not None)
TRIP=[('2026-12-28',2,range(13,17)),('2026-12-29',3,range(8,17)),('2026-12-30',4,range(8,17)),('2026-12-31',5,range(8,17)),('2027-01-01',6,range(8,17)),('2027-01-02',7,range(8,17)),('2027-01-03',8,range(8,17)),('2027-01-04',9,range(8,15))]
if __name__=='__main__':
    print('days with truth',len(DAYS),{s:sum(season(d)==s for d in DAYS) for s in(2024,2025,2026)})
    for d,k,_ in TRIP:
        p=pred(d,k); print(d,k,None if p is None else p.round().astype(int))
    # simple table: day mean cloud vs outcome by lead
    for k in range(1,8):
        rows=[(pred(d,k).mean(),run(truth(d),H,2),run(truth(d),H,4)) for d in DAYS if pred(d,k) is not None]
        a=np.array(rows); s=[]
        for lo,hi in((0,40),(40,55),(55,70),(70,85),(85,101)):
            q=a[(a[:,0]>=lo)&(a[:,0]<hi)]; s.append(f'{lo}-{hi}: {len(q)} d, 2h {q[:,1].mean():.2f} 4h {q[:,2].mean():.2f}' if len(q) else f'{lo}-{hi}: 0')
        print('lead',k,len(a),' | '.join(s))
    # base rates, 10 winters
    for s in range(2016,2027):
        dd=[d for d in TR if d[5:7] in('12','01') and season(d)==s and truth(d) is not None]
        if dd: print(s,len(dd),'2h+ days',round(np.mean([run(truth(d),H,2) for d in dd]),2),'4h+',round(np.mean([run(truth(d),H,4) for d in dd]),2))
