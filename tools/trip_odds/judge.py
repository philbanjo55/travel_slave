import json,collections
from odds import run,H
import numpy as np
C=json.load(open('cams.json')); K=json.load(open('kjac.json')); K={} if isinstance(K,dict) else {(x['d'],x['h']):1-x['x'] for x in K}
hi={'JHMR-SUMMIT','JHMR-RENDEZVOUS','TETONIA'}; day=collections.defaultdict(lambda:{'hi':{},'val':{}}); per=collections.defaultdict(list)
for x in C:
    if x['d']<'2026-12-01' or x['d']>'2026-12-25': continue
    c=x['c']
    for k,v in c.items(): per[k].append(v)
    a=[v for k,v in c.items() if k in hi]; k=K.get((x['d'],x['h'])); a+= [k] if k is not None else []
    b=[v for k,v in c.items() if k not in hi and 'CODY' not in k and 'TETONLIFT' not in k]
    if len(a)>=2: day[x['d']]['hi'][x['h']]=int(sum(a)*2>len(a))
    if len(b)>=2: day[x['d']]['val'][x['h']]=int(sum(b)*2>len(b))
for n in('hi','val'):
    r=[];hr=[]
    for d,q in sorted(day.items()):
        v=[q[n].get(h,0) for h in H]; r.append(run(v,H,2)); hr+=list(q[n].values())
    print(n,'days',len(r),'2h+',sum(r),round(np.mean(r),2),'hours out',round(np.mean(hr),2),[d[8:] for d,z in zip(sorted(day),r) if z])
print({k:(len(v),round(np.mean(v),2)) for k,v in sorted(per.items())})
