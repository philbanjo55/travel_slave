from lib import *
import random
run=E.make(E.fc(),SC); N='ecr'
S9=E.sim(N,.9)[0]; S6=E.sim(N,.6)[0]; ps=[t for t in S6 if t['share']+1e-9<.9]
hv=lambda tr,f:f"{sum(map(f,tr))}/{len(tr)}"
def ext(t): return t['nights']-(t['L']-t['A']+1)
def noext(t):  # prize without the extra days
    return any(P.get(t['i']+(t['A']+1+k)*day) for k in range(t['L']-t['A']+1))
def aim(t): return any(P.get(t['X']+k*day) for k in (0,1))
def aim3(t): return any(P.get(t['X']+k*day) for k in (-1,0,1))
el=[(i,r['L'],r['share']) for i in run.inits for r in [E.best_ok(N,i)] if r]
nc=E.once([x for x in el if x[2]+1e-9<.6]); lo=E.once([x for x in el if x[2]+1e-9<.3]); md=E.once([x for x in el if .3<=x[2]+1e-9<.6])
for nm,tr in (('strong',S9),('possible',ps),('six+',S6),('no call',nc),('3-5',md),('0-2',lo)):
    print(f"{nm:9} prize {hv(tr,lambda t:t['out']=='prize')} | no extra days {hv(tr,noext)} | on aimed day/+1 {hv(tr,aim)} | -1..+1 {hv(tr,aim3)} | valley-only-ish floor {hv(tr,lambda t:any(ab.TR['floor'].get(d) for d in E.stay_days(t)))} | in first {hv(tr,lambda t:t['inf'])} | prize&in {hv(tr,lambda t:t['inf'] and t['out']=='prize')} | L mean {np.mean([t['L'] for t in tr]):.1f}")
print('strong rows');
for t in S9: print(t['i'],'X',t['X'],'L',t['L'],'share',t['share'],'merged',t['merged'],'out',t['out'],'noext',noext(t),'aim',aim(t),'prize',[str(d) for d in E.prize_days(t)],'winter',t['wy'],'inf',t['inf'],'inb',t['inb'])
print('possible');
for t in ps: print(t['i'],'X',t['X'],'L',t['L'],'share',t['share'],'m',t['merged'],'out',t['out'],'noext',noext(t),'aim',aim(t),[str(d) for d in E.prize_days(t)],'inf',t['inf'],'w',t['wy'])
print('winters strong',collections.Counter(t['wy'] for t in S9),'possible',collections.Counter(t['wy'] for t in ps))
# exact ranges
from math import comb
def cp(k,n,a=.05):
    def tail(p): return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))
    def low(p): return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(0,k+1))
    g=np.linspace(0,1,10001); return next((p for p in g if tail(p)>=a),0), next((p for p in g[::-1] if low(p)>=a),1)
for k,n in ((7,8),(19,24),(26,32),(38,170),(15,28),(13,14),(20,26),(17,21)): print(k,n,'exact 90%',np.round(cp(k,n),2),'95%',np.round(cp(k,n,.025),2))
# fairness of base: match trip length & calendar month, sampled non-overlapping
def bym(tr,f=lambda t:t['out']=='prize'):
    return {m:hv([t for t in tr if t['i'].month==m],f) for m in (11,12,1,2,3)}
print('month: strong',bym(S9),'six+',bym(S6),'nocall',bym(nc))
H={}
for i in run.inits:
    for L in range(3,9):
        t=E.hypo(i,L)
        if t: H[i,L]=t
for L in range(3,9):
    v=[t for (i,l),t in H.items() if l==L]; print('random L',L,len(v),round(np.mean([t['out']=='prize' for t in v]),3),'days',round(np.mean([t['nights'] for t in v]),1),'noext',round(np.mean([noext(t) for t in v]),3))
rng=random.Random(1)
idx=collections.defaultdict(list)
for (i,l),t in H.items(): idx[(i.month,l)].append(t)
def matched(tr,key=lambda t:t['out']=='prize'):
    return np.mean([np.mean([key(u) for u in idx[(t['i'].month,t['L'])]]) for t in tr if (t['i'].month,t['L']) in idx])
for nm,tr in (('no call',nc),('0-2',lo),('3-5',md),('six+',[t for t in S6 if t['L']<=8]),('strong',[t for t in S9 if t['L']<=8])): print(nm,'actual',np.round(np.mean([t['out']=='prize' for t in tr]),3),'random same month & length',np.round(matched(tr),3),'| noext',np.round(np.mean([noext(t) for t in tr]),3),np.round(matched(tr,noext),3))
# random start restricted to days dry in fact tomorrow etc / quiet mornings: no 6+ count at any timing
quiet=[i for i in run.inits if (b:=E.best_any(N,i)) and b['share']+1e-9<.3 and not (E.best_ok(N,i))]
v=[H[i,L]['out']=='prize' for i in quiet for L in (3,4,5,6) if (i,L) in H]; print('quiet mornings no eligible spell & count<3',len(quiet),np.round(np.mean(v),3))
call6={i for i in run.inits if (b:=E.best_ok(N,i)) and b['share']+1e-9>=.6}
v=[H[i,L]['out']=='prize' for i in run.inits if i not in call6 for L in (3,4,5,6) if (i,L) in H]; print('random excluding 6+ call mornings',np.round(np.mean(v),3))
# morning cluster bootstrap by winter of no call minus random
W=sorted({t['wy'] for t in nc}); d=[]
rw=collections.defaultdict(list); [rw[t['wy']].append((t['out']=='prize')) for t in nc]
ex=collections.defaultdict(list); [ex[C.wyear(i+L*day)].append(H[i,L]['out']=='prize') for (i,L) in H if L in (3,4,5,6)]
for _ in range(4000):
    w=[rng.choice(W) for _ in W]; a=[x for y in w for x in rw[y]]; b=[x for y in w for x in ex[y]]; d.append((np.mean(a),np.mean(b),np.mean(a)-np.mean(b)))
print('winter boot nocall, random, diff 90%',np.round(np.quantile(d,(.05,.95),axis=0),3))
# overlap of no-call trips with called trips
S=set(d for t in S6 for d in E.stay_days(t)); print('no-call trips overlapping a 6+ trip stay',sum(bool(set(E.stay_days(t))&S) for t in nc),'prizes among',sum(bool(set(E.prize_days(t))&S) for t in nc))
nc2=[t for t in nc if not set(E.stay_days(t))&S]; print('no-call not overlapping',hv(nc2,lambda t:t['out']=='prize'))
import pickle; pickle.dump((S9,ps,S6,nc,md,lo),open('trips.pkl','wb'))
