import sys, os, datetime as dt, json
sys.dont_write_bytecode=True
T='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v3/cache'
os.makedirs(os.environ['ARRIVE_CACHE'],exist_ok=True)
sys.path.insert(0,T); sys.argv=['x','x']
import chase as C
D=dt.date; day=C.day
BAD=[D(2024,1,2)+k*day for k in range(13)]
drop=sys.argv_drop=(os.environ.get('DROP')=='1')
if drop:
    for d in BAD: C.VAL.pop(d,None)
import ab, arrive as A
def run(gs, es=None, label=''):
    A.RUNS.clear(); A.PM0.clear(); A._T.clear()
    for s,sc in (('gefs',gs),('gefs11',1.348)):
        A.RUNS[s],A.PM0[s]=A.load(s,sc)
    out={}
    for name,r in (('B',A.B),('strong38',(0.9,(3,8),'last',5.0,0.5)),('A0',A.A0)):
        tr=sorted(A.get('big',A.BIG,r),key=lambda t:t['i'])
        out[name]=[(str(t['i']),t['src'],round(t['share'],3),str(t['X']),t['out']) for t in tr]
        print(f"{label} gefs scale {gs} drop={drop} {name}: {len(tr)} trips, {sum(t['out']=='prize' for t in tr)} prizes")
        for t in tr: print('    ',t['i'],t['src'],f"{t['share']:.0%}",'fly',t['i']+t['A']*day,'clear',t['X'],t['out'])
    return out
res={}
for gs in (0.725,0.663,0.695,0.643):
    res[gs]=run(gs)
json.dump({str(k):v for k,v in res.items()},open('c2trips_drop%d.json'%drop,'w'),indent=1)
