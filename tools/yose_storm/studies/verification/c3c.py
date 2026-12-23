import sys, os, datetime as dt, math
sys.dont_write_bytecode=True
T='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v3/cache_curve'
os.makedirs(os.environ['ARRIVE_CACHE'],exist_ok=True)
sys.path.insert(0,T); sys.argv=['x','x']
import chase as C
D=dt.date; day=C.day
for d in [D(2024,1,2)+k*day for k in range(13)]: C.VAL.pop(d,None)
C.ratio=lambda t: 12.22/(1+math.exp(max(-50,min(50,(t+1.23)/1.30))))     # the study's pooled logistic curve
import ab, arrive as A
sc={}
F={}
for s in ('gefs','gefs11','reforecast'):
    F[s]=C.load_fc(s); B=C.build(F[s]); allin=sorted(i for i in B if C.usable(i)); sc[s]=C.fit_scale(B,allin)[0]
print('scales refitted with the new curve:',sc)
orig=C.load_fc; C.load_fc=lambda s: F[s]
for s in F: A.RUNS[s],A.PM0[s]=A.load(s,sc[s])
for g,srcs in A.GROUPS:
    for name,r in (('B',A.B),('strong 3-8',(0.9,(3,8),'last',5.0,0.5))):
        tr=sorted(A.trips(srcs,r[0],r[1],r[2],r[3],r[4]),key=lambda t:t['i'])
        print(g,name,len(tr),'trips',sum(t['out']=='prize' for t in tr),'prizes', '' if g=='R5' else ' '.join(f"{str(t['i'])[2:]}:{t['share']:.0%}:{'P' if t['out']=='prize' else t['out'][:4]}" for t in tr))
