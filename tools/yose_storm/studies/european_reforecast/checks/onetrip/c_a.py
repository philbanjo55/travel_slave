import sys,json,pickle,os
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/ecr_study')
import ecrlib as E
from ecrlib import C,ab,AR,day,D,P
import collections
SC=json.load(open(E.S+'/results_scale.json'))['main']
E.make(E.fc(),SC['odd'][0]); [E.stored(s) for s in ('reforecast','gefs11','gefs')]
sets={'EU':['ecr'],'R5':['reforecast'],'BIG':['gefs11','gefs']}
out={}
for g,ss in sets.items():
    T=[]
    ws=collections.Counter()
    for s in ss:
        for i in AR.RUNS[s].inits: ws[C.wyear(i)]+=1
        for bar,nm in((.9,'S'),(.6,'P')):
            for t in E.sim(s,bar)[0]:
                T.append(dict(sim=nm,i=str(t['i']),X=str(t['X']),share=t['share'],out=t['out'],n=t['nights'],w=t['wy'],inf=t['inf'],merged=t['merged'],reach=E.reach(t),cam=E.camera(t),src=s,stay=[str(E.stay_days(t)[0]),str(E.stay_days(t)[-1])]))
    # every single-morning candidate (no busy logic): best ok cell
    M=[]
    for s in ss:
        for i in AR.RUNS[s].inits:
            b=E.best_ok(s,i)
            if b and b['share']+1e-9>=.3:
                t=E.hypo(i,b['L'],b['share'])
                if t: M.append(dict(i=str(i),L=b['L'],share=round(b['share'],3),out=t['out'],n=t['nights'],w=t['wy'],reach=E.reach(t),cam=E.camera(t),src=s,stay=[str(E.stay_days(t)[0]),str(E.stay_days(t)[-1])]))
    out[g]=dict(T=T,M=M,ws=dict(ws))
# random / March
wsall=range(2000,2027); mar={}
for w in wsall:
    mar[w]=ab.outcome(D(w,3,3),5)
rnd=collections.defaultdict(lambda:[0,0])
for w in wsall:
    d=D(w-1,11,1)
    while d<=D(w,4,10):
        o=ab.outcome(d,5)
        if o: rnd[d.month][0]+=1; rnd[d.month][1]+=o=='prize'
        d+=day
out['mar']=mar; out['rnd']=dict(rnd)
json.dump(out,open('o.json','w'),default=str)
print({g:(len(out[g]['M']),out[g]['ws']) for g in sets}); print(mar); print({m:(v,round(v[1]/v[0],2)) for m,v in rnd.items()})
