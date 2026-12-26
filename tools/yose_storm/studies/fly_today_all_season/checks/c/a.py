from lib import *
import collections
for s in ('ecr','reforecast','gefs11','gefs','ecmwf'):
    ii=AR.RUNS[s].inits; c=collections.Counter(C.wyear(i) for i in ii); print(s,ii[0],ii[-1],dict(c)); g=collections.Counter((b-a).days for a,b in zip(ii,ii[1:]));print('  gaps',g.most_common(5), 'weekdays',collections.Counter(i.weekday() for i in ii))
print('dropped (None):')
for s in ('ecr','reforecast','gefs11','gefs','ecmwf'):
    for i in AR.RUNS[s].inits:
        b=E.best_ok(s,i); q=E.best([r for r in E.rows(s,i) if r['sf']==1])
        for r,l in((b,0),(q,1)):
            if r and r['share']+1e-9>=.6 and trip(i,r['L'],r['share'],0 if l else 1,l,s) is None: print('  ',s,i,'LATE' if l else 'on',r['share'],r['L'],AR.grade(i,r['L'],0 if l else 1)[:2], [ (str(i+k*day)[5:],P.get(i+k*day)) for k in range(1,r['L']+2)])
