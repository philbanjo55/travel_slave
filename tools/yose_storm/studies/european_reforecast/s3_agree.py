"""questions 4 and 5: the European reforecast against the 5-version American one on the same mornings; which good storms were caught"""
import ecrlib as E, collections, json
from ecrlib import C, ab, AR, day, D, P
SC=json.load(open('results_scale.json'))['main']; O={}
E.make(E.fc(),SC['odd'][0]); [E.stored(s) for s in ('reforecast','gefs11','gefs')]
NE,NR='ecr','reforecast'; ie=set(AR.RUNS[NE].inits); ir=set(AR.RUNS[NR].inits)
def cells(ms,be,br):
    out=collections.defaultdict(list); lst=collections.defaultdict(list); bad=0
    for i in ms:
        e,r=E.best_ok(NE,i),E.best_ok(NR,i)
        if e is None and r is None: continue
        eo=e is not None and e['share']+1e-9>=be; ro=r is not None and r['share']+1e-9>=br
        lead=r if ro else e if eo else max([x for x in (r,e) if x],key=lambda x:x['share'])
        c='both' if eo and ro else 'American only' if ro else 'European only' if eo else 'neither'
        t=E.hypo(i,lead['L'],lead['share'])
        if t is None: bad+=1; continue
        out[c].append((i,lead['L'],lead['share'],t['out']))
        re_,rr=[max((x['share'] for x in (E.cell(n,i,l) for l in range(max(3,lead['L']-1),min(8,lead['L']+1)+1)) if x),default=None) for n in (NE,NR)]
        lst[c].append(dict(morning=str(i),target=str(i+lead['L']*day),out=t['out'],european_near=re_,american_near=rr))
    res={}
    for c in ('both','American only','European only','neither'):
        x=out[c]; tr=E.once([y[:3] for y in x]); res[c]=dict(mornings=len(x),morning_prizes=sum(y[3]=='prize' for y in x),**E.tally(tr),ci90=E.wilson(sum(t['out']=='prize' for t in tr),len(tr)))
        if c!='neither': res[c]['list']=lst[c]
    res['ungraded']=bad; return res
O['cells']={}
for per,end in (('Nov 1999 - Mar 2016',D(2016,3,31)),('Nov 1999 - Mar 2019',D(2019,3,31))):
    ms=sorted(i for i in ie&ir if i<=end); O['cells'][per]=dict(mornings=len(ms))
    for nm,be,br in (('9 of 10 / 5 of 5',.9,1.),('8 of 10 / 4 of 5',.8,.8),('6 of 10 / 3 of 5',.6,.6)):
        O['cells'][per][nm]=cells(ms,be,br); print(per,nm,{k:(v if not isinstance(v,dict) else (v['mornings'],v['morning_prizes'],'trips',v['trips'],v['prize'],'nothing',v['nothing'])) for k,v in O['cells'][per][nm].items()})
for c in ('both','American only','European only'):
    for x in O['cells']['Nov 1999 - Mar 2019']['9 of 10 / 5 of 5'][c].get('list',[]): print(c,x)
# whole-count agreement: same morning, same target
import numpy as np
v=[(E.cell(NE,i,L),E.cell(NR,i,L),ab.outcome(i+L*day,2)) for i in sorted(ie&ir) for L in range(3,9)]
v=[(a['share'],b['share'],o=='prize') for a,b,o in v if a and b and o is not None]; a=np.array(v,float); O['count_corr']=dict(n=len(a),corr=round(float(np.corrcoef(a[:,0],a[:,1])[0,1]),3)); print(O['count_corr'])
g={}
for eb,(l,h) in {'9-10':(.9,1.1),'6-8':(.6,.9),'3-5':(.3,.6),'0-2':(0,.3)}.items():
    for rb,(l2,h2) in {'5':(1,1.1),'3-4':(.6,1),'1-2':(.2,.6),'0':(0,.2)}.items():
        m=(a[:,0]+1e-9>=l)&(a[:,0]+1e-9<h)&(a[:,1]+1e-9>=l2)&(a[:,1]+1e-9<h2); g[f'E {eb} of 10 | A {rb} of 5']=(int(m.sum()),int(a[m,2].sum()))
O['count_grid']=g; print(g)
# Brier on the same points
O['brier']={k:round(float(np.mean((a[:,j]-a[:,2])**2)),4) for k,j in (('European',0),('American 5',1))}; O['brier']['mean of the two']=round(float(np.mean((a[:,:2].mean(1)-a[:,2])**2)),4); O['brier']['base rate always']=round(float(a[:,2].mean()*(1-a[:,2].mean())),4); print(O['brier'])
# the 8 American strong calls through the European reforecast
am=[]
for s in E.BIG:
    for t in E.sim(s,.9)[0]: 
        i=t['i']; c=E.best_ok(s,i); e=E.cell(NE,i,c['L']); eb=E.best_any(NE,i)
        am.append(dict(decided=str(i),american=f"{c['k']} of {c['tot']}",target=str(i+c['L']*day),out=t['out'],european_same_target=None if e is None else f"{e['k']} of 10",european_timing_ok=None if e is None else e['ok'],european_best_any_target=None if eb is None else f"{eb['k']} of 10 (+{eb['L']} d)"))
O['american_strong']=am; [print(x) for x in am]
O['american_big']={'strong':E.tally([t for s in E.BIG for t in E.sim(s,.9)[0]]),'six':E.tally([t for s in E.BIG for t in E.sim(s,.6)[0]])}
O['big_by_set']={s:{'strong':E.tally(E.sim(s,.9)[0]),'six':E.tally(E.sim(s,.6)[0])} for s in E.BIG}
O['r5']={'5 of 5':E.tally(E.sim(NR,.9)[0]),'4+ of 5':E.tally(E.sim(NR,.8)[0]),'3+ of 5':E.tally(E.sim(NR,.6)[0])}; print(O['american_big'],O['r5'])
# strong calls of all three sets: separate storms
al=[(n,t) for n,ss in (('E',(NE,)),('R5',(NR,)),('big',E.BIG)) for s in ss for t in E.sim(s,.9)[0]]
G=[]
for n,t in sorted(al,key=lambda x:x[1]['i']):
    if G and E.fly(t)<=max(E.stay_days(u)[-1] for _,u in G[-1]): G[-1].append((n,t))
    else: G.append([(n,t)])
O['all_strong_storms']=[dict(first=str(g[0][1]['i']),sets=[n for n,_ in g],outs=[t['out'] for _,t in g]) for g in G]; print(len(G),'separate storms with a strong call in any set',O['all_strong_storms'])
# ------------------------------------------------ question 5
fr=ab.TR['fresh']; pd=[d for d in sorted(P) if P[d] and D(1999,11,4)<=d<=D(2022,4,8) and d.month in (11,12,1,2,3,4)]
ep=[]
for d in pd:
    if ep and (d-ep[-1][-1]).days<=2: ep[-1].append(d)
    else: ep.append([d])
ep=[e for e in ep if any((fr[d] or 0)>=4.99 for d in e)]
def stays(name,sh): return [set(E.stay_days(t)) for t in E.sim(name,sh)[0]]
S9,S6=stays(NE,.9),stays(NE,.6); R8,R6=stays(NR,.8),stays(NR,.6); R9=stays(NR,.9)
def why(name,e,bar,ST):
    if any(set(e)&s for s in ST): return 'caught'
    x=e[0]; w=x-day
    while not AR.wet_t(w) and (x-w).days<5: w-=day
    st=w
    while AR.wet_t(st-day) and (x-st).days<20: st-=day
    dec=st-2*day; L=(x-dec).days; I=AR.RUNS[name].M
    if dec.month not in (11,12,1,2,3): return 'before 1 November or after March'
    if dec not in I: return 'no run on the last workable morning'
    if L>8: return 'wet spell too long: the clear day was over 8 days after the last dry day to fly'
    near=[(i,c) for i in (x-k*day for k in range(9,2,-1)) if i in I and i>=E.FIRST for LL in range(3,9) if any(abs((i+LL*day-d).days)<=1 for d in e) for c in [E.cell(name,i,LL)] if c]
    mx=max((c['share'] for _,c in near),default=0)
    if mx+1e-9<.3: return 'count never reached 3 in 10'
    if mx+1e-9<bar: return 'count reached 3 in 10 but not the bar'
    hot=[c for _,c in near if c['share']+1e-9>=bar]
    if any(c['ok'] for c in hot): return 'called on a workable morning, but tied to another trip or stay'
    if any(c['sf']>2 for c in hot): return 'at the bar with the snow 3+ days off, not on the last workable morning'
    return 'at the bar only when too late (snow today or tomorrow in the forecast)'
rowsS=[]
for e in ep:
    rowsS.append(dict(days=[str(d) for d in e],inches=round(max(fr[d] or 0 for d in e),1),winter=C.wyear(e[0]),e9=why(NE,e,.9,S9),e6=why(NE,e,.6,S6),r8=why(NR,e,.8,R8) if e[0]<=D(2019,4,8) else None,r6=why(NR,e,.6,R6) if e[0]<=D(2019,4,8) else None))
O['good_storms']=dict(n=len(rowsS),list=rowsS); 
O['good_storms']['why']={k:dict(collections.Counter(r[k] for r in rowsS if r[k]).most_common()) for k in ('e9','e6','r8','r6')}
O['good_storms']['why_same']={k:dict(collections.Counter(r[k] for r in rowsS if r['r6'] and r['e6']!='no run on the last workable morning').most_common()) for k in ('e9','e6','r8','r6')}
q=[r for r in rowsS if r['r6'] and r['e6']!='no run on the last workable morning']
O['good_storms']['overlap_6']=dict(n=len(q),both=sum(r['e6']=='caught' and r['r6']=='caught' for r in q),e_only=sum(r['e6']=='caught' and r['r6']!='caught' for r in q),r_only=sum(r['e6']!='caught' and r['r6']=='caught' for r in q),neither=sum(r['e6']!='caught' and r['r6']!='caught' for r in q))
for k,v in O['good_storms'].items():
    if k!='list': print(k,v)
E.dump(O,'results_agree.json')
