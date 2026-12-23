import os, datetime as dt, statistics
from mylib import *
def two(T,d):
    a,b=T.snow(d),T.snow(d-ONE)
    if a is None and b is None: return None
    if a is None or b is None:
        v=a if a is not None else b
        return v if v>=2.99 else None
    return a+b
for src in ('gefs','ecmwf','gefs11','reforecast'):
    FC=read_fc(os.path.join(SRC,src), [f for f in sorted(glob.glob(os.path.join(SRC,src,'*.csv.gz'))) if 'summary' not in f])
    if src=='ecmwf':
        for i,mem in FC.items():
            if i<dt.date(2024,2,29):
                for P,Tm in mem.values():
                    for h in P: P[h]/=0.89
    for label,T in (('Hetch stands in',Truth(skip_valley=BAD)),('unknown',Truth(skip_valley=BAD,skip_hetch=BAD))):
        END=T.end(); out=[]
        for lead in (2,3,4):
            rows=[]
            for i in sorted(FC):
                if i.month not in (11,12,1,2,3) or i+9*ONE>END: continue
                o=two(T,i+lead*ONE)
                if o is None: continue
                v=sorted((day_snow(P,Tm,lead) or 0)+(day_snow(P,Tm,lead-1) or 0) for P,Tm in FC[i].values())
                rows.append((o,v[len(v)//2]))
            s=[]
            for thr in (2.99,4.99,7.99):
                obs=sum(o>=thr for o,m in rows); meds=sorted((m for o,m in rows),reverse=True)
                s.append('%g in: %d obs -> scale %.3f-%.3f'%(round(thr),obs,thr/meds[obs-1],thr/meds[obs]))
            # total-amount ratio on days either side has 3 in+
            so=sum(o for o,m in rows); sm=sum(m for o,m in rows)
            out.append('lead %d: '%lead+' ; '.join(s)+' ; totals obs/fc %.3f'%(so/sm))
        print(src,label); [print('   ',x) for x in out]
