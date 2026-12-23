import sys, os, datetime as dt, json
sys.dont_write_bytecode=True
T='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v3/cache'
sys.path.insert(0,T); sys.argv=['x','x']
import chase as C
D=dt.date; day=C.day
BAD=[D(2024,1,2)+k*day for k in range(13)]
import ab, arrive as A
rng=[D(2023,12,28)+k*day for k in range(25)]
def snap():
    tr=ab._truth()
    return {d:(tr['loose'][d],tr['strict'][d],tr['floor'][d],tr['clear'][d],None if tr['fresh'][d] is None else round(tr['fresh'][d],1)) for d in rng}, tr
b,tr0=snap()
runs={s:A.load(s,None)[0] for s in ('gefs','ecmwf')}
def sims(tag):
    for s,run in runs.items():
        for nm,R in (('GO 3-6 base',ab.BASE),('GO 2-7',dict(ab.BASE,win=(2,7))),('6in10 2-7',dict(ab.BASE,win=(2,7),share=0.6))):
            t=ab.sim(run,R); 
            print(tag,s,nm,len(t),'trips',sum(o=='prize' for _,_,o,_ in t),'prizes; Jan 2024 trips:',[(str(X),o) for X,L,o,i in t if D(2023,12,28)<=X<=D(2024,1,20)])
sims('as stored')
for d in BAD: C.VAL.pop(d,None)
a,tr1=snap(); ab.TR=tr1
print('date        loose strict floor clear fresh  (as stored -> rows dropped)')
for d in rng:
    if a[d]!=b[d]: print(d,b[d],'->',a[d])
sims('rows dropped')
