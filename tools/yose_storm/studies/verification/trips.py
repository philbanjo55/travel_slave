import sys, os
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v2/arrcache'
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm')
mode=sys.argv[1]            # keep | drop
gs=float(sys.argv[2])       # gefs scale
_a=sys.argv[:]; sys.argv=['x','x']
import chase as C
if mode=='drop':
    for d in list(C.VAL):
        if C.D(2024,1,2)<=d<=C.D(2024,1,14): del C.VAL[d]
import ab, arrive as A
sys.argv=_a
day=C.day
for s in ('reforecast','gefs','gefs11'):
    sc=None if s!='gefs' else gs
    A.RUNS[s],A.PM0[s]=A.load(s, sc if s=='gefs' else None)
out={}
for name,r in (('B 6in10 3-8',A.B),('strong 9in10 3-8',(0.9,(3,8),'last',5.0,0.5)),('A0 9in10 2-7',A.A0),('7in10',(0.7,(3,8),'last',5.0,0.5)),('5in10',(0.5,(3,8),'last',5.0,0.5))):
    for g,srcs in A.GROUPS:
        tr=A.trips(srcs,r[0],r[1],r[2],r[3],r[4])
        print(f'{mode} gefs={gs} {name:16} {g:3}: {len(tr)} trips, {sum(t["out"]=="prize" for t in tr)} prizes, nothing {sum(t["out"]=="nothing" for t in tr)}')
        if g=='big' and name[0] in 'Bs':
            for t in sorted(tr,key=lambda t:t['i']): print(f'      {t["src"]:6} decided {t["i"]} share {t["share"]:.2f} fly {t["i"]+t["A"]*day} clear {t["X"]} {t["out"]}')
