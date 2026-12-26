"""trip-free: the snow scale of every configuration, fitted by chase.fit_scale (frequency of 3 in+ two days ahead), odd / even / all winters"""
import ecrlib as E, json
CF={'main':{}, 'cell c':dict(cell='c'),'cell b':dict(cell='b'),'cells a+c':dict(cell='ac'),'cells a+b+c':dict(cell='abc'),'T +1 C':dict(shift=1.0),'T -1 C':dict(shift=-1.0),
    'no offsets':dict(off=E.OFF_0),'WB2 offsets':dict(off=E.OFF_WB2),'pooled versions':dict(versions='all'),'oldest version':dict(versions='oldest')}
out={}
for k,v in CF.items():
    F=E.fc(**v); out[k]={h or 'all':E.fit(F,h) for h in ('odd','even',None)}; print(k,out[k],flush=True)
F=E.C.load_fc('reforecast'); out['R5 (project 0.740)']={h or 'all':E.fit(F,h) for h in ('odd','even',None)}; print('R5',out['R5 (project 0.740)'])
E.dump(out,'results_scale.json')
