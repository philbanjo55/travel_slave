"""not in the pre-registration: other prize readings of the same trips, the valley station alone, the 0.25-degree European set on the same mornings, winters resampled"""
import ecrlib as E, json, random, collections, os, numpy as np
from ecrlib import C, ab, AR, day, D, P
SC=json.load(open('results_scale.json'))['main']; O={}; N='ecr'; E.make(E.fc(),SC['odd'][0]); S9=E.sim(N,.9)[0]; S6=E.sim(N,.6)[0]; ps=[t for t in S6 if t['share']+1e-9<.9]
b=E.once([(i,r['L'],r['share']) for i in AR.RUNS[N].inits for r in [E.best_ok(N,i)] if r and r['share']+1e-9<.6])
def rd(tr,nm): return [sum(any(ab.TR[nm].get(d) for d in E.stay_days(t)) for t in tr),len(tr)]
def val(d): # strict prize with the valley station alone
    return None
O['readings']={k:{nm:rd(tr,nm) for nm in ('strict','loose','floor')} for k,tr in (('strong',S9),('possible',ps),('no call',b))}
def valley_known(t): return all(C.snow1(C.VAL,d) is not None for d in E.stay_days(t))
O['prizes_resting_on_hetch']={k:sum(1 for t in tr if t['out']=='prize' and all(C.snow1(C.VAL,d) is None and C.snow1(C.VAL,d-day) is None for d in E.prize_days(t))) for k,tr in (('strong',S9),('possible',ps))}
print(O)
# winters resampled: prize share of each group and the difference
rng=random.Random(7); ws=sorted({C.wyear(i) for i in AR.RUNS[N].inits}); by=lambda tr:{w:[t for t in tr if t['wy']==w] for w in ws}; A,B,Z=by(S9),by(ps),by(b); r=collections.defaultdict(list)
for _ in range(5000):
    pick=[rng.choice(ws) for _ in ws]; f=lambda G:[t['out']=='prize' for w in pick for t in G[w]]; a,p,z=f(A),f(B),f(Z)
    if a and p and z: r['strong'].append(np.mean(a)); r['possible'].append(np.mean(p)); r['no call'].append(np.mean(z)); r['strong - possible'].append(np.mean(a)-np.mean(p)); r['strong - no call'].append(np.mean(a)-np.mean(z))
O['resample']={k:[round(float(x),2) for x in (np.mean(v),*np.quantile(v,(.05,.95)))]+[round(float(np.mean(np.array(v)>0)),3)] for k,v in r.items()}; print(O['resample'])
# WB2 50 versions, 0.25 degree, same mornings
F=C.load_fc(E.PROJ+'/wb2/out')
for i,mem in C.load_fc(E.PROJ+'/studies/european_2016/tfill').items():
    for k,(p,t) in mem.items():
        if i in F and k in F[i]: F[i][k][1].update(t)
E.make(F,.907,'wb2',50); v=[]
for i in sorted(set(AR.RUNS[N].inits)&set(AR.RUNS['wb2'].inits)):
    for L in range(3,9):
        x,y=E.cell(N,i,L),E.cell('wb2',i,L); o=ab.outcome(i+L*day,2)
        if x and y and o is not None: v.append((str(i),L,x['share'],y['share'],o=='prize'))
a=np.array([x[2:] for x in v],float); hi=[x for x in v if x[2]>=.899]; hw=[x for x in v if x[3]>=.899]
O['wb2']=dict(mornings=len({x[0] for x in v}),points=len(v),corr=round(float(np.corrcoef(a[:,0],a[:,1])[0,1]),3),mean_reforecast=round(float(a[:,0].mean()),4),mean_wb2=round(float(a[:,1].mean()),4),brier=[round(float(np.mean((a[:,j]-a[:,2])**2)),4) for j in (0,1)],reforecast_9=dict(n=len(hi),wb2_mean=round(float(np.mean([x[3] for x in hi])),2),wb2_9=sum(x[3]>=.899 for x in hi)),wb2_9=dict(n=len(hw),reforecast_mean=round(float(np.mean([x[2] for x in hw])),2),reforecast_9=sum(x[2]>=.899 for x in hw)))
print(O['wb2']); E.dump(O,'results_extra.json')
