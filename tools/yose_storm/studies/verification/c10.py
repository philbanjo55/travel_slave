from mylib import *
VALr=station('USC00049855',drop_bad=False); VAL=station('USC00049855'); HET=station('USC00043939')
CLOS=[('2011-03-20','2011-03-24','de facto, snow'),('2019-02-05','2019-02-06','de facto, snow + trees'),('2021-01-19','2021-01-31','formal, wind then snow'),('2023-02-25','2023-03-17','formal, snow'),('2024-03-01','2024-03-03','formal, pre-emptive'),('2026-02-19','2026-02-20','formal, snow')]
CLOS=[(D.fromisoformat(a),D.fromisoformat(b),c) for a,b,c in CLOS]
def run(name,S_,standin,raw=False,thr=24.0,since=D(2010,7,1)):
    def sn(d):
        if raw:
            x=S_.get(d,{}); v=x.get('SNOW'); v=None if v is None else v/25.4
        else: v=snow1(S_,d)
        if v is None and standin: v=snow1(HET,d)
        return v
    d=since; end=max(S_); flags=[]
    while d<=end:
        v=[sn(d-k*day) for k in range(3)]
        s=sum(x or 0 for x in v)
        if s>=thr: flags.append((d,s,sum(x is None for x in v)))
        d+=day
    ev=[]
    for f in flags:
        if ev and (f[0]-ev[-1][-1][0]).days<=5: ev[-1].append(f)
        else: ev.append([f])
    print('==',name,'| 3-day new snow >=',thr,'in since',since,':',len(ev),'events')
    hit=set()
    for e in ev:
        a,b=e[0][0]-2*day,e[-1][0]; mx=max(x[1] for x in e)
        tag='FALSE ALARM'
        for ca,cb,cn in CLOS:
            if a-3*day<=cb and ca<=b+7*day: tag='closure %s (%s)'%(ca,cn); hit.add(ca)   # closure began within a week after / overlapping
        print('   %s .. %s  max 3-day %.1f in  -> %s'%(a,b,mx,tag))
    print('   closures not flagged:',[str(ca) for ca,cb,cn in CLOS if ca not in hit])
    # the 3-day max around each closure
    for ca,cb,cn in CLOS:
        best=0; bd=None
        d=ca-6*day
        while d<=cb+2*day:
            s=sum((sn(d-k*day) or 0) for k in range(3))
            if s>best: best=s; bd=d
            d+=day
        print('   closure %s: largest 3-day new snow from 6 days before to its end: %.1f in (ending %s)'%(ca,best,bd))
run('valley station (bad Jan 2024 rows dropped), Hetch Hetchy NOT standing in',VAL,False)
run('valley, Hetch Hetchy standing in on missing days',VAL,True)
run('valley raw SNOW column incl. bad rows, no filters',VALr,False,raw=True)
run('valley, 20 in',VAL,True,thr=20.0)
run('valley, 30 in',VAL,True,thr=30.0)
