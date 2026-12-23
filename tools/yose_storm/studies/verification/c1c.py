from c1 import *
day=dt.timedelta(1)
days=sorted(V)
def era(d,k): 
    e=ERA.get(d); return float(e[k]) if e and e[k] else None
sig={}
for d in days:
    v=V[d]; h=H.get(d,{}); s=[]
    if 'TMIN' in v and 'TMIN' in h and (v['TMIN']-h['TMIN'])/10<=-9: s.append('tminH')
    if 'TMAX' in v and 'TMAX' in h and (v['TMAX']-h['TMAX'])/10<=-8: s.append('tmaxH')
    if 'TMAX' in v and era(d,'tmax_c') is not None and v['TMAX']/10-era(d,'tmax_c')<=-8: s.append('tmaxE')
    if v.get('SNOW',0)>=51:
        hp=[H.get(d+k*day,{}).get('PRCP') for k in (-1,0,1)]; ep=[era(d+k*day,'era_precip_mm') for k in (-1,0)]
        if all(x is not None and x<25 for x in hp) and all(x is not None and x<2.5 for x in ep): s.append('snow-no-precip')
        # snow with warm: valley snow >=2in but ERA tmax (d-1,d) both>=9 and hetch tmin>=1
    if v.get('SNOW',0)>=76 and h.get('SNOW',0)==0 and 'TMIN' in h and h['TMIN']>=-10 and 'SNWD' in v and 'TMIN' in v and v['TMIN']<=-80: s.append('cold-snow')
    sig[d]=s
print('== days with >=2 signatures')
for d in days:
    if len(sig[d])>=2: print(d, sig[d], {k:V[d][k] for k in sorted(V[d])}, 'HET', {k:H.get(d,{}).get(k) for k in ('TMAX','TMIN','PRCP','SNOW','SNWD')}, 'ERA', ERA[d]['tmax_c'], ERA[d]['era_precip_mm'])
print('== 10-day windows with >=4 days carrying any signature')
seen=None
for d in days:
    w=[x for x in (d+k*day for k in range(10)) if sig.get(x)]
    if len(w)>=4 and (seen is None or d>seen):
        print(d,'..',w[-1],len(w),[ (str(x)[5:],sig[x]) for x in w]); seen=w[-1]
print('== valley snow >=2 in on a day with no precip at Hetch (d-1..d+1 <2.5mm) and ERA (d-1,d <2.5mm)')
for d in days:
    if 'snow-no-precip' in sig[d]: print(d, V[d], 'HET', [H.get(d+k*day,{}).get('PRCP') for k in (-1,0,1)], 'ERA p', [era(d+k*day,'era_precip_mm') for k in (-1,0)], 'tmax', era(d,'tmax_c'))
