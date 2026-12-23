import sys, os
os.environ['ARRIVE_CACHE']='/tmp/claude-0/s/812067163339/scratchpad/v2/arrcache'
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm')
mode=sys.argv[1]
_a=sys.argv[:]; sys.argv=['x','x']
import chase as C
if mode=='drop':
    for d in list(C.VAL):
        if C.D(2024,1,2)<=d<=C.D(2024,1,14): del C.VAL[d]
import ab, arrive as A
day=C.day
for sc in (0.907,0.857,0.791):
    A.RUNS['ecmwf'],A.PM0['ecmwf']=A.load('ecmwf',sc)
    for name,r in (('B 6in10',A.B),('strong 9in10',(0.9,(3,8),'last',5.0,0.5))):
        tr=A.trips(('ecmwf',),r[0],r[1],r[2],r[3],r[4])
        print(f'{mode} ecmwf scale {sc} {name}: {len(tr)} trips, {sum(t["out"]=="prize" for t in tr)} prizes |', '; '.join(f'{t["i"]} {t["share"]:.2f} clear {t["X"]} {t["out"]}' for t in sorted(tr,key=lambda t:t['i'])))
    old=ab.sim(A.RUNS['ecmwf'],dict(ab.BASE,win=(2,7)))
    print(f'   old GO rule (9 in 10, 2-7 days, arrive last day): {len(old)} trips, {sum(o=="prize" for _,_,o,_ in old)} prizes |', '; '.join(f'{i} first day {X} {o}' for X,L,o,i in old))
