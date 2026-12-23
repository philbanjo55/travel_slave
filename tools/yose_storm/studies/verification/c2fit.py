import sys, os, pickle, datetime as dt
sys.dont_write_bytecode=True
T='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
sys.path.insert(0,T); sys.argv=['x','x']
import chase as C
D=dt.date; day=C.day
BAD=[D(2024,1,2)+k*day for k in range(13)]
res={}
Bs={}
for src in ('gefs','ecmwf','reforecast','gefs11'):
    f='build_%s.pkl'%src
    F=C.load_fc(src); B=C.build(F); Bs[src]=B
    allin=sorted(i for i in B if C.usable(i))
    train=[i for i in allin if C.wyear(i)%2==1]
    res[src]=dict(all=C.fit_scale(B,allin), train=C.fit_scale(B,train), n=len(allin))
    print(src,'as stored: all',res[src]['all'],'train',res[src]['train'],'inits',len(allin), allin[0], allin[-1], flush=True)
# which storm truths change
before={d:C.storm(d) for d in (D(2023,12,20)+k*day for k in range(45))}
saved={d:C.VAL.pop(d) for d in BAD if d in C.VAL}
print('dropped valley days:',sorted(map(str,saved)))
after={d:C.storm(d) for d in before}
print('storm() truth changes:',[(str(d),before[d],after[d]) for d in before if before[d]!=after[d]])
print('snow() after drop:',[(str(d)[5:],C.snow(d)) for d in BAD])
for src,B in Bs.items():
    allin=sorted(i for i in B if C.usable(i)); train=[i for i in allin if C.wyear(i)%2==1]
    print(src,'rows dropped: all',C.fit_scale(B,allin),'train',C.fit_scale(B,train), flush=True)
# with truth unknown (None) for those days instead of Hetch standing in
TR0=C.TRUTH
import types
orig=C.snow
C.snow=lambda d: None if d in BAD else orig(d)
for src,B in Bs.items():
    allin=sorted(i for i in B if C.usable(i))
    print(src,'rows dropped, days unknown (no stand-in): all',C.fit_scale(B,allin), flush=True)
C.snow=orig
