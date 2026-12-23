import sys, os
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v2/arrcache'
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm')
_a=sys.argv[:]; sys.argv=['x','x']
import chase as C
for d in list(C.VAL):
    if C.D(2024,1,2)<=d<=C.D(2024,1,14): del C.VAL[d]
import ab, arrive as A
for s in ('reforecast','gefs11'): A.RUNS[s],A.PM0[s]=A.load(s,None)
for gs in (0.58,0.60,0.62,0.64,0.663,0.68,0.70,0.725,0.75,0.78,0.81,0.85):
    A.RUNS['gefs'],A.PM0['gefs']=A.load('gefs',gs)
    row=[]
    for r in (A.B,(0.9,(3,8),'last',5.0,0.5)):
        tr=[t for t in A.trips(('gefs',),r[0],r[1],r[2],r[3],r[4])]
        row.append((len(tr),sum(t['out']=='prize' for t in tr)))
    print(f'gefs scale {gs}: GEFS-only B {row[0][0]} trips {row[0][1]} prizes | strong {row[1][0]} trips {row[1][1]} prizes')
