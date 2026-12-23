import csv, gzip, glob, os, json, statistics as S, random
from mylib import *
G='/tmp/claude-0/s/812067163339/scratchpad/imp_grid/'
def loadg(d):
    """{pt: {member: (P,T)}} for A,B,C,D plus M4 (mean of the four, field by field) and BD (north pair)"""
    raw={}
    with gzip.open(G+'data/'+d.strftime('%Y%m%d')+'.csv.gz','rt') as f:
        rd=csv.reader(f); next(rd)
        for init,m,kind,h,pt,v in rd:
            x=raw.setdefault(pt,{}).setdefault(m,({},{})); x[0 if kind=='p' else 1][int(h)]=float(v)
    for name,pts in (('M4','ABCD'),('BD','BD')):
        out={}
        for m in raw['A']:
            if not all(m in raw[p] for p in pts): continue
            P={};T={}
            for k,dst in ((0,P),(1,T)):
                for h in raw['A'][m][k]:
                    v=[raw[p][m][k].get(h) for p in pts]
                    if None not in v: dst[h]=sum(v)/len(v)
            out[m]=(P,T)
        raw[name]=out
    return raw
days=sorted(pd(os.path.basename(f)[:8]) for f in glob.glob(G+'data/*.csv.gz'))
DATA={d:loadg(d) for d in days}
samp=json.load(open(G+'out/sample.json'))
kinds={pd(r['init']):r['kind'] for r in samp['rows']}; gid={pd(r['init']):r['storm_id'] for r in samp['rows']}
skill_days=[d for d in days if any(not k.startswith('call') and k not in ('before','after') for k in kinds.get(d,[])) or any(k.startswith('call') for k in kinds.get(d,[]))]
print('fetched run-days',len(days),'in sample rows',len(kinds),'kinds:',sorted({k.split('-')[0] for v in kinds.values() for k in v}))
# check: point A = the stored GEFS file
F0=forecasts('gefs'); bad=0;n=0
for d in days:
    for m,(P,T) in DATA[d]['A'].items():
        for h,v in P.items():
            n+=1; bad+= abs(F0[d][m][0].get(h,-9)-v)>0.011
print('point A against the stored GEFS precip values: differing',bad,'of',n)
def med2(mem,n):
    v=[]
    for P,T in mem.values():
        a=daysnow(P,T,n); b=daysnow(P,T,n-1)
        if a is None or b is None: continue
        v.append(a+b)
    v.sort(); return v[len(v)//2] if v else None
def auc(pos,neg):
    s=0.0
    for a in pos:
        for b in neg: s+= 1.0 if a>b else (0.5 if a==b else 0.0)
    return s/(len(pos)*len(neg))
PTS=('A','B','C','D','M4','BD')
for dropbad in (False,True):
    tr=Truth(dropbad)
    for subset,name in ((sorted(kinds),'the sample rows'),):
        rows=[]
        for d in subset:
            if d not in DATA: continue
            for n in (2,3,4,5):
                t=tr.two(d+n*day)
                if t is None: continue
                sc={p:med2(DATA[d][p],n) for p in PTS}
                if None in sc.values(): continue
                rows.append((d,n,t,sc))
        print(f'--- truth with the Jan 2024 rows {"dropped" if dropbad else "kept"}; {name}: {len({r[0] for r in rows})} run-days, {len(rows)} two-report pairs; station 3 in+ {sum(r[2]>=2.99 for r in rows)}, 5 in+ {sum(r[2]>=5 for r in rows)}')
        base={}
        for bar in (2.99,5.0):
            line=[]
            for p in PTS:
                a=auc([r[3][p] for r in rows if r[2]>=bar],[r[3][p] for r in rows if r[2]<bar]); base[(bar,p)]=a
                line.append(f'{p} {a:.3f}')
            print(f'   AUC {bar:.0f} in+: '+' | '.join(line))
        # noise: resample storm groups (sample storm_id), difference from A
        rng=random.Random(5); groups={}
        for r in rows: groups.setdefault(gid.get(r[0],r[0]),[]).append(r)
        gl=list(groups.values())
        for bar in (2.99,5.0):
            diff={p:[] for p in PTS if p!='A'}
            for _ in range(400):
                rs=[r for g in (rng.choice(gl) for _ in gl) for r in g]
                pos=[r for r in rs if r[2]>=bar]; neg=[r for r in rs if r[2]<bar]
                if not pos or not neg: continue
                aA=auc([r[3]['A'] for r in pos],[r[3]['A'] for r in neg])
                for p in diff: diff[p].append(auc([r[3][p] for r in pos],[r[3][p] for r in neg])-aA)
            print(f'   {bar:.0f} in+, other minus A (resampled storm groups, 5%..95%): '+' | '.join(f'{p} {base[(bar,p)]-base[(bar,"A")]:+.3f} ({sorted(v)[int(.05*len(v))]:+.3f}..{sorted(v)[int(.95*len(v))]:+.3f})' for p,v in diff.items()))
# ---------- truth-free scale: calls 3 in+ (median, days 2-5) as often as A at 0.725, over all fetched run-days
cells=[(d,n) for d in days for n in (2,3,4,5)]
cntA=sum((med2(DATA[d]['A'],n) or 0)*0.725>=2.99 for d,n in cells)
SCALE={'A':0.725}
for p in PTS[1:]:
    vals=sorted(((med2(DATA[d][p],n) or 0) for d,n in cells),reverse=True)
    SCALE[p]=round(2.99/((vals[cntA-1]+vals[cntA])/2),3)
print('truth-free scales (A calls 3 in+ in',cntA,'of',len(cells),'cells):',SCALE)
# ---------- levels on the call mornings, watcher logic for one forecast
def level(mem,sc):
    def call(P,T,j):
        a=daysnow(P,T,j); b=daysnow(P,T,j-1) if j>1 else 0.0; c=daysnow(P,T,j-2) if j>2 else 0.0
        am=P.get(24*j+18); pm=P.get(24*j+24)
        if None in (a,b,c,am,pm): return None
        return am<=2.0 and pm<=0.3 and (a+b)*sc>=0.1 and (a+b+c)*sc>=5.0
    def cnt(L):
        k=tot=0
        for P,T in mem.values():
            v=[call(P,T,L),call(P,T,L+1)]
            if None in v: continue
            tot+=1; k+=any(v)
        return (k,tot) if tot>=25 else None
    def wet(n):
        k=tot=0
        for P,T in mem.values():
            s=daysnow(P,T,n+1); p=P.get(24*n+24)
            if s is None or p is None: continue
            tot+=1; k+=(s*sc>=0.1 or p>1.0)
        return k/tot if tot else None
    def start(L):
        e=None
        for n in (L-1,L-2,L):
            if n<0 or n>8: continue
            w=wet(n)
            if w is not None and w+1e-9>=0.5: e=n; break
        if e is None: return L
        while e-1>=0:
            w=wet(e-1)
            if w is None or w+1e-9<0.5: break
            e-=1
        return e
    ok=lambda c,s: c is not None and c[0]/c[1]+1e-9>=s and c[0]+1e-9>=(s-0.1)*31
    ORD=['none','UNDER','LATE','HEADS','POSS','FLY']; best=('none',0.0,None)
    w1=wet(1); dry1=w1 is not None and w1+1e-9<0.5
    for L in range(2,9):
        c=cnt(L)
        if c is None: continue
        sf=start(L); timing=sf==2 and dry1; inwin=3<=L<=8
        if inwin and timing and ok(c,0.9): l='FLY'
        elif inwin and timing and ok(c,0.6): l='POSS'
        elif ok(c,0.6) and (sf<2 or (sf==2 and not dry1)): l='LATE'
        elif inwin and ok(c,0.5): l='HEADS' if sf>=3 else 'UNDER'
        else: continue
        key=(ORD.index(l),c[0]/c[1])
        if key>(ORD.index(best[0]),best[1]): best=(l,c[0]/c[1],(c[0],L,sf))
    return best
calls=['2021-01-22','2021-12-10','2022-12-06','2023-02-19','2023-03-02','2023-03-26','2024-02-27','2025-03-09','2025-03-10','2026-02-13']
strong=['2021-12-10','2024-02-27','2025-03-10','2026-02-13']
B9=[c for c in calls if c!='2025-03-10']
chg={p:[] for p in PTS[1:]}
for ds in calls:
    d=D.fromisoformat(ds); row=[]
    for p in PTS:
        l=level(DATA[d][p],SCALE[p]); row.append(f'{p}: {l[0]:5} {l[2][0] if l[2] else "-"}/31' + (f' L{l[2][1]} s{l[2][2]}' if l[2] else ''))
        if p!='A' and l[0]!=level(DATA[d]['A'],SCALE['A'])[0]: chg[p].append(ds)
    print(' ',ds,' | '.join(row))
for p in chg: print(f'  {p}: level differs from A on {len(chg[p])} of 10 distinct mornings {chg[p]}; counted as the study does (9 rule-B + 4 strong entries): {sum(c in chg[p] for c in B9)+sum(c in chg[p] for c in strong)} of 13')
same={p:sum(level(DATA[d][p],SCALE[p])[0]==level(DATA[d]['A'],SCALE['A'])[0] for d in days) for p in PTS[1:]}
print('  all fetched run-days, same level as A:',{p:f'{v} of {len(days)}' for p,v in same.items()})
