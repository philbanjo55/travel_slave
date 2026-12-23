import sys, os, datetime as dt, random, statistics
from mylib import *
def fit(FC, T, inits, lo=0.2, hi=2.5):
    rows=[]
    for i in inits:
        s=T.storm(i+2*ONE)
        if s is None: continue
        vals=[]
        for P,Tm in FC[i].values():
            a=day_snow(P,Tm,2); b=day_snow(P,Tm,1)
            vals.append((a or 0)+(b or 0))
        vals.sort(); rows.append((s, vals[len(vals)//2] if vals else 0.0, i))
    obs=sum(r[0] for r in rows)
    meds=sorted((r[1] for r in rows), reverse=True)
    # scale s gives count = #(med*s >= 2.99). largest s with count<=obs: just below 2.99/meds[obs] ; smallest s with count>=obs: 2.99/meds[obs-1]
    s_hi=2.99/meds[obs] if meds[obs]>0 else float('inf'); s_lo=2.99/meds[obs-1]
    return s_lo, s_hi, obs, len(rows), rows
def winter(d): return d.year+(d.month>=7)
if __name__=='__main__':
    res={}
    for src in ('gefs','ecmwf','reforecast','gefs11'):
        FC=read_fc(os.path.join(SRC,src), [f for f in sorted(glob.glob(os.path.join(SRC,src,'*.csv.gz'))) if 'summary' not in f])
        if src=='ecmwf':
            for i,mem in FC.items():
                if i<dt.date(2024,2,29):
                    for P,Tm in mem.values():
                        for h in P: P[h]/=0.89
        for label,T in (('stored',Truth()),('valley Jan2-14 2024 dropped (Hetch stands in)',Truth(skip_valley=BAD)),('both unknown',Truth(skip_valley=BAD,skip_hetch=BAD))):
            end=T.end()
            inits=sorted(i for i in FC if i.month in (11,12,1,2,3) and i+9*ONE<=end)
            s_lo,s_hi,obs,n,rows=fit(FC,T,inits)
            # bootstrap by winter
            ws=sorted({winter(i) for i in inits}); rng=random.Random(3); bs=[]
            byw={w:[r for r in rows if winter(r[2])==w] for w in ws}
            for _ in range(2000):
                pick=[rng.choice(ws) for _ in ws]; rr=[r for w in pick for r in byw[w]]
                o=sum(r[0] for r in rr); m=sorted((r[1] for r in rr),reverse=True)
                if o==0 or o>=len(m) or m[o]<=0: continue
                bs.append(2.99/m[o])
            bs.sort()
            print(f'{src:10} {label:46} scale (top of plateau) {s_hi:.3f}  plateau {s_lo:.3f}-{s_hi:.3f}  storms {obs} of {n}  winters {len(ws)}  bootstrap 5-50-95%: {bs[int(.05*len(bs))]:.3f} {bs[len(bs)//2]:.3f} {bs[int(.95*len(bs))]:.3f}')
