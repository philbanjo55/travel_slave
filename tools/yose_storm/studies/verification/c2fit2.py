import sys, os, pickle, datetime as dt, random
sys.dont_write_bytecode=True
T='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0,T); sys.argv=['x','x']
import chase as C
D=dt.date; day=C.day
BAD=[D(2024,1,2)+k*day for k in range(13)]
for d in BAD: C.VAL.pop(d,None)
def data(B,inits,lead=2,need=C.MIN_IN):
    rows=[]
    for i in inits:
        s=C.s48(i+lead*day)
        if s is None: continue
        vals=sorted((m.snow.get(lead,0)+m.snow.get(lead-1,0)) for m in B[i].values())
        if not vals: continue
        rows.append((i, s>=need, vals[len(vals)//2]))
    return rows
def fit(rows,need=C.MIN_IN):
    obs=sum(t for _,t,_ in rows)
    med=sorted((m for _,_,m in rows),reverse=True)
    # count(scale) = #med*scale>=need ; largest scale with count<=obs : scale < need/med[obs] ; smallest with count>=obs: need/med[obs-1]
    lo=need/med[obs-1]; hi=need/med[obs] if obs<len(med) else float('inf')
    return obs,len(rows),round(lo,3),round(hi,3)
for src in ('gefs','ecmwf'):
    B=C.build(C.load_fc(src)); allin=sorted(i for i in B if C.usable(i))
    for tr in ('both','valley','hetch'):
        C.TRUTH=tr
        r=data(B,allin)
        print(src,'truth',tr,'lead2 3in: obs,n,scale interval where count==obs:',fit(r))
        for sel,name in ((1,'odd winters'),(0,'even winters')):
            rr=[x for x in r if C.wyear(x[0])%2==sel]; print('    ',name,fit(rr))
        if tr=='both':
            ws=sorted({C.wyear(x[0]) for x in r}); rng=random.Random(3); fs=[]
            for _ in range(2000):
                pick=[rng.choice(ws) for _ in ws]; rr=[x for w in pick for x in r if C.wyear(x[0])==w]
                o=fit(rr); fs.append(o[3] if o[3]<9 else o[2])
            fs.sort(); print('    winter bootstrap of the fitted scale (upper edge, as fit_scale): 5%% %.3f  25%% %.3f  50%% %.3f  75%% %.3f  95%% %.3f'%tuple(fs[int(p*len(fs))] for p in (.05,.25,.5,.75,.95)))
            for w in ws:
                rr=[x for x in r if C.wyear(x[0])!=w]; print('    leave out winter',w,fit(rr), 'storms that winter',sum(t for i,t,_ in r if C.wyear(i)==w))
            for lead in (1,2,3,4,5):
                for need in (C.MIN_IN,4.99):
                    print('    lead',lead,'need',need,fit(data(B,allin,lead,need),need))
    C.TRUTH='both'
