from mylib import *
import c6, json, statistics as st, random, math
GD='/tmp/claude-0/s/812067163339/scratchpad/imp_grid/'
VAL=station('USC00049855'); HET=station('USC00043939')
def snow(d):
    v=snow1(VAL,d)
    return v if v is not None else snow1(HET,d)
def s48(d):
    a,b=snow(d),snow(d-day)
    if a is None and b is None: return None
    if a is None or b is None:
        v=a if a is not None else b
        return v if v>=2.99 else None
    return a+b
def load_day(init):
    raw={}
    for r in csv.DictReader(gzip.open(GD+'data/'+init+'.csv.gz','rt')):
        m=raw.setdefault(r['pt'],{}).setdefault(r['member'],({}, {}))
        m[0 if r['kind']=='p' else 1][int(r['hour'])]=float(r['value'])
    # blends
    for name,w in (('M4',dict(A=.25,B=.25,C=.25,D=.25)),):
        out={}
        for m in raw['A']:
            if any(m not in raw.get(k,{}) for k in w): continue
            P={};T={}
            for j,tgt in ((0,P),(1,T)):
                for h in raw['A'][m][j]:
                    if all(h in raw[k][m][j] for k in w): tgt[h]=sum(w[k]*raw[k][m][j][h] for k in w)
            out[m]=(P,T)
        raw[name]=out
    return raw
samp=json.load(open(GD+'out/sample.json'))['rows']
PTS=['A','B','D','C','M4']
DATA={r['init']:load_day(r['init']) for r in samp}
grp={r['init']:r['storm_id'] for r in samp}
# check point A against the stored file
G=c6.G; bad=0; n=0
for init,raw in DATA.items():
    i=pd(init)
    for m,(P,T) in raw['A'].items():
        sp=G[i].get(m)
        if sp is None: continue
        for h,v in P.items():
            n+=1; bad+= abs(sp[0].get(h,-9)-v)>0.011
print('point A in the fetched files vs the stored gefs files: %d values compared, %d differ'%(n,bad))
def two(P,T,nn):
    hs=[k*24+h for k in (nn-1,nn) for h in (0,6,12,18)]
    if any(P.get(h) is None or t_at(T,h) is None for h in hs): return None
    return sum(P[h]/25.4*ratio(t_at(T,h)-273.15) for h in hs)
rows=[]
for init,raw in DATA.items():
    i=pd(init)
    for nn in (2,3,4,5):
        t=s48(i+nn*day)
        if t is None: continue
        r=dict(init=init,n=nn,t=t,g=grp[init])
        for p in PTS:
            v=[two(P,T,nn) for P,T in raw[p].values()]; v=[x for x in v if x is not None]
            r[p]=(st.median(v),sum(v)/len(v),sorted(v))
        rows.append(r)
print('run-day x day pairs',len(rows),'station 3 in+',sum(r['t']>=2.99 for r in rows),'5 in+',sum(r['t']>=4.99 for r in rows))
def share(r,p,sc,need): 
    v=r[p][2]; return sum(x*sc>=need for x in v)/len(v)
# truth-free scale per point: member-days at 3 in+ as often as A at 0.725
tgt=sum(x*0.725>=2.99 for r in rows for x in r['A'][2])
SC={}
for p in PTS:
    allv=sorted((x for r in rows for x in r[p][2]),reverse=True)
    SC[p]=round(2.99/allv[tgt-1],3) if p!='A' else 0.725
print('own scale per point (calls 3 in+ as often as A at 0.725):',SC)
for need in (2.99,4.99):
    y=[r['t']>=need for r in rows]
    print('station %s in+ in two reports, days 2-5: AUC by point'%('3' if need<4 else '5'))
    base={}
    for p in PTS:
        base[p]=(auc([r[p][0] for r in rows],y),auc([r[p][1] for r in rows],y),auc([share(r,p,SC[p],need) for r in rows],y))
        print('   %-3s median of versions %.3f | mean of versions %.3f | share of versions calling it (own scale) %.3f'%(p,*base[p]))
    gs=sorted({r['g'] for r in rows}); rng=random.Random(5)
    for p in PTS[1:]:
        dif=[]
        for _ in range(400):
            pick=[rng.choice(gs) for _ in gs]; rr=[r for g in pick for r in rows if r['g']==g]; yy=[r['t']>=need for r in rr]
            if all(yy) or not any(yy): continue
            dif.append(auc([r[p][0] for r in rr],yy)-auc([r['A'][0] for r in rr],yy))
        dif.sort(); print('   %-3s minus A (median score): %+.3f, 90%% range %+.3f to %+.3f (storm groups resampled), better in %.0f%%'%(p,base[p][0]-base['A'][0],dif[int(.05*len(dif))],dif[int(.95*len(dif))],100*sum(d>0 for d in dif)/len(dif)))
# levels on the call mornings
def level(M,sc):
    c6.SC=sc
    w1=c6.wet(M,1); dry1=w1 is not None and w1+1e-9<0.5
    best=('-',0,None)
    order={'-':0,'UNDER/LATE':1,'POSSIBLE':2,'FLY':3}
    for L in range(3,9):
        k,tot=c6.count(M,L)
        if tot<25: continue
        s=c6.start(M,L); timing=(s==2 and dry1)
        lv='-'
        if k/tot+1e-9>=0.9 and k>=0.8*31 and timing: lv='FLY'
        elif k/tot+1e-9>=0.6 and k>=0.5*31 and timing: lv='POSSIBLE'
        elif k/tot+1e-9>=0.5: lv='UNDER/LATE'
        if order[lv]>order[best[0]] or (lv==best[0] and k>best[1]): best=(lv,k,L,s)
    return best
calls=['20210122','20211210','20221206','20230219','20230302','20230326','20240227','20250309','20250310','20260213']
print('level on the 10 distinct call mornings (level, versions, clear day L, snow start):')
chg={p:0 for p in PTS[1:]}; chg13={p:0 for p in PTS[1:]}
dup={'20211210','20240227','20260213'}     # in both the B list and the strong list (13 = 9 + 4)
for init in calls:
    raw=load_day(init) if init not in DATA else DATA[init]
    lv={p:level(raw[p],SC[p]) for p in PTS}
    for p in PTS[1:]:
        if lv[p][0]!=lv['A'][0]: chg[p]+=1; chg13[p]+=1+(init in dup)
    print('  ',init,' | '.join('%s: %s %s/31 L%s s%s'%(p,lv[p][0],lv[p][1],lv[p][2],lv[p][3] if len(lv[p])>3 else '-') for p in PTS))
print('mornings whose level changes against A: of 10 distinct',chg,'| counted as the study does (13 = 9 B + 4 strong)',chg13)
