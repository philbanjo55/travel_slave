import sys, os, datetime as dt, json
sys.dont_write_bytecode=True
T='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v3/cache'
sys.path.insert(0,T); sys.argv=['x','x']
import chase as C
D=dt.date; day=C.day
for d in [D(2024,1,2)+k*day for k in range(13)]: C.VAL.pop(d,None)
import ab, arrive as A
def show(srcs,label):
    A._T.clear()
    for name,r in (('B',A.B),('strong38',(0.9,(3,8),'last',5.0,0.5))):
        tr=sorted(A.trips(srcs,*r[:5]) if False else A.trips(srcs,r[0],r[1],r[2],r[3],r[4]),key=lambda t:t['i'])
        print(f"{label} {name}: {len(tr)} trips, {sum(t['out']=='prize' for t in tr)} prizes |", ' '.join(f"{str(t['i'])[2:]}:{t['share']:.0%}:{'P' if t['out']=='prize' else t['out'][:4]}" for t in tr))
for gs in (0.60,0.663,0.725,0.80,0.85,0.92,1.0):
    A.RUNS['gefs'],A.PM0['gefs']=A.load('gefs',gs)
    show(('gefs',),'gefs only scale %.3f'%gs)
for es in (0.70,0.791,0.813,0.907,1.0,1.1):
    A.RUNS['ecmwf'],A.PM0['ecmwf']=A.load('ecmwf',es)
    show(('ecmwf',),'ecmwf scale %.3f'%es)
