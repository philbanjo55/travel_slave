# plain history, no forecast: every trip-length window 20 Dec - 12 Jan in the 10 winters of airport / camera sky record
from odds import *; import trip
truth=trip.truth; r=[]
hs=[range(13,17)]+[range(8,17)]*6+[range(8,15)]
for s in range(2016,2026):
    q=[]
    for j in range(17):
        a=dt.date(s,12,20)+dt.timedelta(j); v=[truth((a+dt.timedelta(i)).isoformat()) for i in range(8)]
        if any(x is None for x in v): continue
        q.append(sum(run(x,h,2) for x,h in zip(v,hs)))
    if q: r.append((s,len(q),np.mean(q),min(q),max(q))); print(s,'windows',len(q),'mean good days',round(np.mean(q),1),'min',min(q),'max',max(q), 'exact dates', next((sum(run(truth((dt.date(s,12,28)+dt.timedelta(i)).isoformat()),h,2) for i,h in enumerate(hs)) for _ in [0] if all(truth((dt.date(s,12,28)+dt.timedelta(i)).isoformat()) is not None for i in range(8))),None))
