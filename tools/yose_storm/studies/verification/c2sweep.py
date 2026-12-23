import sys, os, datetime as dt
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v1/cache_sweep'
os.makedirs(os.environ['ARRIVE_CACHE'],exist_ok=True)
SRC='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0,SRC); sys.argv=['x','x']
import chase as C
bad=[dt.date(2024,1,2)+k*C.day for k in range(13)]
for d in bad: C.VAL.pop(d,None)
import ab, arrive as A
day=C.day
STRONG=(0.9,(3,8),'last',5.0,0.5)
def go(src,s):
    A.RUNS[src],A.PM0[src]=A.load(src,s)
    out=[]
    for name,r in (('B',A.B),('strong',STRONG),('A0',A.A0)):
        tr=A.trips((src,),*r)
        out.append((name,len(tr),sum(t['out']=='prize' for t in tr),[(str(t['i']),round(t['share'],2),t['out']) for t in sorted(tr,key=lambda t:t['i'])]))
    return out
print('GEFS scale sweep (truth: valley Jan 2024 rows dropped): B trips/prizes, strong trips/prizes, A0')
for s in (0.60,0.63,0.65,0.663,0.68,0.695,0.71,0.725,0.74,0.76,0.80):
    o=go('gefs',s); print(' %.3f'%s,' | '.join('%s %d/%d'%(n,a,b) for n,a,b,_ in o), '| strong calls:',[x[0] for x in o[1][3]])
print('ECMWF')
for s in (0.70,0.75,0.791,0.813,0.85,0.907,0.95):
    o=go('ecmwf',s); print(' %.3f'%s,' | '.join('%s %d/%d'%(n,a,b) for n,a,b,_ in o)); 
    for n,a,b,l in o: print('      ',n,l)
