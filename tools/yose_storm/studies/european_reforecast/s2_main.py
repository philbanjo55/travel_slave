"""main result: the live fly rule on the European reforecast (questions 2, 3, 5) + base rates"""
import ecrlib as E, collections, json, random, sys
from ecrlib import C, ab, AR, day, D, P
SC=json.load(open('results_scale.json'))['main']; O={}
run=E.make(E.fc(),SC['odd'][0]); N='ecr'
W=collections.Counter(C.wyear(i) for i in run.inits); O['scale']=SC; O['start_days']=len(run.inits); O['winter_equiv']=round(len(run.inits)/151,2); O['days_by_winter']=dict(W)
# fast tables == the project's own functions
a,ua=E.sim(N,.6,fast=False); b,ub=E.sim(N,.6); assert a==b and ua==ub; a9,u9=E.sim(N,.9,fast=False); b9,_=E.sim(N,.9); assert a9==b9
print('look-up tables give the same trips as the project functions:',len(a),len(a9))
strong,B=b9,b; poss=[t for t in B if t['share']+1e-9<.9]
O['ungraded_mornings']=ub
def wq(sel): return round(sum(n for w,n in W.items() if sel(w))/151,2)
PER=['2000-2006','2007-2015','2016-2022']
O['bands']={}
def block(nm,tr):
    d=dict(all=E.tally(tr)); d['all']['ci90']=E.wilson(d['all']['prize'],d['all']['trips'])
    for p in PER: d[p]=E.tally([t for t in tr if E.period(t['wy'])==p]); d[p]['winters']=wq(lambda w:E.period(w)==p)
    d['odd winters']=E.tally([t for t in tr if t['wy']%2]); d['even winters']=E.tally([t for t in tr if t['wy']%2==0])
    O['bands'][nm]=d; print(nm,d['all']); return d
block('strong (9-10 of 10)',strong); block('strong + possible (6+ of 10)',B); block('possible band (6-8 of 10)',poss)
def facts(t):
    i=t['i']; L=(t['X']-i).days; sd=E.stay_days(t); r=E.best_ok(N,i); st=[E.snow_in(S,i+2*day,sd[-1]) for S in (C.VAL,C.HET)]
    # median version's own snow over the reports of the stay
    ms=sorted(sum(m[0].get(n,0) for n in range(2,min(9,L+1)+1)) for m in run.M[i]); 
    miss=''
    if t['out']!='prize':
        cl=[d for d in sd if P.get(d) is not None and ab.TR['clear'].get(d)]; mx=max((ab.TR['fresh'].get(d) or 0) for d in sd)
        tot=max(st[0][0],st[1][0])
        near=[d for d in [sd[0]-k*day for k in (0,1,2)]+[sd[-1]+k*day for k in (1,2,3)] if P.get(d)]
        miss=('under 3 in fell' if mx<C.MIN_IN else f'{mx:.1f} in within 3 reports but no clear day that counts')+(f'; clear days in the stay {len(cl)}')+(f'; a prize just outside the stay ({near[0]})' if near else '')
    return dict(decided=str(i),count=f"{r['k']} of {r['tot']}" if r else None,L=r['L'] if r else None,fly=str(E.fly(t)),stay=f'{sd[0]}..{sd[-1]}',days=t['nights'],aimed=str(t['X']),out=t['out'],prize_days=[str(d) for d in E.prize_days(t)],
        valley_in=st[0][0],valley_missing=st[0][1],hetch_in=st[1][0],median_version_in=round(ms[len(ms)//2],1),camera=E.camera(t),camera_days=[E.lab(d) for d in sd],
        park_closed_days=sum(E.closed(d) for d in sd),park_open_prize=E.reach(t) if sd[0]>=D(2010,11,1) else None,in_first=t['inf'],merged=t['merged'],winter=t['wy'],why_missed=miss)
O['strong_trips']=[facts(t) for t in strong]; O['possible_trips']=[facts(t) for t in poss]
for t in O['strong_trips']: print({k:t[k] for k in ('decided','count','L','stay','out','prize_days','valley_in','hetch_in','median_version_in','camera','why_missed')})
print('-- possible'); 
for t in O['possible_trips']: print({k:t[k] for k in ('decided','count','stay','out','valley_in','hetch_in','why_missed')})
# base rates
el=[]; 
for i in run.inits:
    r=E.best_ok(N,i)
    if r: el.append((i,r['L'],r['share']))
O['eligible_mornings']=len(el); O['base']={}
for nm,lo,hi in (('0-2 of 10 (a forecast wet spell, no call)',0,.3),('3-5 of 10',.3,.6),('under 6 of 10 (no call)',0,.6),('6-8 of 10',.6,.9),('9-10 of 10',.9,1.1)):
    ms=[x for x in el if lo<=x[2]+1e-9<hi]; g=[E.hypo(*x) for x in ms]; g=[t for t in g if t]; tr=E.once(ms)
    O['base'][nm]=dict(mornings=len(ms),graded=len(g),morning_prizes=sum(t['out']=='prize' for t in g),**E.tally(tr),ci90=E.wilson(sum(t['out']=='prize' for t in tr),len(tr))); print(nm,O['base'][nm])
rnd=collections.defaultdict(lambda:[0,0])
for i in run.inits:
    for L in (3,4,5,6):
        t=E.hypo(i,L)
        if t: rnd[L][0]+=1; rnd[L][1]+=t['out']=='prize'
O['random_start']={L:dict(n=v[0],prize=v[1],rate=round(v[1]/v[0],3)) for L,v in rnd.items()}; print('random start',O['random_start'])
# reliability
hit,_=E.table(N); BANDS=[('9-10 of 10',.9,1.1),('6-8 of 10',.6,.9),('3-5 of 10',.3,.6),('1-2 of 10',.05,.3),('0 of 10',0,.05)]
pts=[]
for i in run.inits:
    for L in range(3,9):
        c=E.cell(N,i,L); o=ab.outcome(i+L*day,2)
        if c and o is not None: pts.append((i,L,i+L*day,c['share'],o=='prize',c['ok']))
O['reliability']={'mornings':{}, 'storms':{}, 'by_lead':{}}
for nm,lo,hi in BANDS:
    x=[p for p in pts if lo<=p[3]+1e-9<hi]; O['reliability']['mornings'][nm]=dict(n=len(x),prize=sum(p[4] for p in x),rate=round(sum(p[4] for p in x)/len(x),3),mean_count=round(sum(p[3] for p in x)/len(x),3))
    for g,(l0,l1) in (('3-4',(3,4)),('5-6',(5,6)),('7-8',(7,8))):
        y=[p for p in x if l0<=p[1]<=l1]; O['reliability']['by_lead'].setdefault(nm,{})[g]=dict(n=len(y),prize=sum(p[4] for p in y))
O['reliability']['all']=dict(n=len(pts),prize=sum(p[4] for p in pts)); 
# storms: chains of target days (count 3 of 10 or more on some morning) within 2 days
def storms(pts,floor=.3):
    X=sorted({p[2] for p in pts if p[3]+1e-9>=floor}); G=[]
    for x in X:
        if G and (x-G[-1][-1]).days<=2: G[-1].append(x)
        else: G.append([x])
    out=[]
    for g in G:
        q=[p for p in pts if p[2] in set(g)]; mx=max(p[3] for p in q); nm=[b for b in BANDS if b[1]<=mx+1e-9<b[2]][0]
        inb=[p for p in q if nm[1]<=p[3]+1e-9<nm[2]]; f=min(inb,key=lambda p:(p[0],-p[3]))
        out.append(dict(band=nm[0],days=[str(g[0]),str(g[-1])],any=any(p[4] for p in inb),first=f[4],first_morning=str(f[0]),first_target=str(f[2]),n=len(inb)))
    return out
ST=storms(pts); O['storm_list']=ST
for nm,_,_ in BANDS[:3]:
    x=[s for s in ST if s['band']==nm]; O['reliability']['storms'][nm]=dict(storms=len(x),any_prize=sum(s['any'] for s in x),first_call_prize=sum(s['first'] for s in x))
# the same with each band on its own (a storm counts in every band it passed through)
O['reliability']['storms_each_band']={}
for nm,lo,hi in BANDS[:3]:
    x=[p for p in pts if lo<=p[3]+1e-9<hi]; X=sorted({p[2] for p in x}); G=[]
    for d in X:
        if G and (d-G[-1][-1]).days<=2: G[-1].append(d)
        else: G.append([d])
    k=f=0
    for g in G:
        q=[p for p in x if p[2] in set(g)]; k+=any(p[4] for p in q); f+=min(q,key=lambda p:(p[0],-p[3]))[4]
    O['reliability']['storms_each_band'][nm]=dict(storms=len(G),any_prize=k,first_call_prize=f)
for k,v in O['reliability'].items(): print(k,v)
# strong counts by timing
O['strong_count_timing']=dict(mornings_with_9=len({p[0] for p in pts if p[3]+1e-9>=.9}),fly_mornings=len({p[0] for p in pts if p[3]+1e-9>=.9 and p[5]})); print(O['strong_count_timing'])
# winters that cannot be graded: forecast side only
pre=[]
hold=run.inits
for i in sorted(run.M):
    if i<E.FIRST:
        sh=[]
        for L in range(3,9):
            r=ab.share(run,i,L,AR.rule(.9,(3,8)))
            w={n:AR.wetshare(run,i,n) for n in range(9)}; sf=E.fstart_t(w,L); sf=L if sf is None else sf
            if r and r[0]+1e-9>=.6 and sf==2 and w[1]<.5: sh.append((r[0],L))
        if sh: pre.append((str(i),)+max(sh))
O['ungradable_1996_1999']=dict(start_days=sum(i<E.FIRST for i in run.M),fly_mornings=pre); print('1996-99',O['ungradable_1996_1999'])
E.dump(O,'results_main.json')
