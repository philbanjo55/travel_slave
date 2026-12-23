from mylib import *
tr=Truth(True)
d=D(1999,11,1); both=[]; 
while d<=tr.end:
    if d.month in (11,12,1,2,3):
        v,h=tr.one(tr.V,d),tr.one(tr.H,d)
        if v is not None and h is not None: both.append((d,v,h))
    d+=day
for lo,hi,nm in ((2000,2010,'2000-2010'),(2011,2020,'2011-2020'),(2021,2026,'2021-2026')):
    b=[x for x in both if lo<=wyear(x[0])<=hi]
    print(nm,'winter days with both stations:',len(b),'| valley total %.0f in, Hetch Hetchy %.0f in'%(sum(x[1] for x in b),sum(x[2] for x in b)),'| days 3 in+: valley',sum(x[1]>=2.99 for x in b),'HH',sum(x[2]>=2.99 for x in b),'| days 1 in+: valley',sum(x[1]>=1 for x in b),'HH',sum(x[2]>=1 for x in b))
# how much of the GEFS-era truth is Hetch Hetchy standing in
for w in range(2021,2027):
    n=nv=nh=sv=sh=0; d=D(w-1,11,1)
    while d<=D(w,3,31):
        v=tr.one(tr.V,d); h=tr.one(tr.H,d)
        if v is not None: nv+=1; sv+=v>=2.99
        elif h is not None: nh+=1; sh+=h>=2.99
        n+=1; d+=day
    print(f'winter {w}: valley gives the truth on {nv} days ({sv} with 3 in+), Hetch Hetchy stands in on {nh} ({sh} with 3 in+), neither {n-nv-nh}')
