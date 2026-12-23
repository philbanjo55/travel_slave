import datetime as dt
from c1 import V,H,ERA,VF,HF
day=dt.timedelta(days=1)
def e(d,k):
    r=ERA.get(d); return float(r[k]) if r and r[k]!='' else None
print('Hetch days SNOW>=3 in where ERA 2-day precip <5 mm or valley reports 0 snow with temps, or ratio>25')
for d in sorted(H):
    if d<dt.date(1999,10,1): continue
    h=H[d]
    if h.get('SNOW',0)>=76 and not HF[d]['SNOW'][1]:
        ep=(e(d-day,'era_precip_mm') or 0)+(e(d,'era_precip_mm') or 0); v=V.get(d,{})
        tags=[]
        if ep<5: tags.append('ERA<5mm')
        if 'PRCP' in h and h['PRCP']/10*25<h['SNOW']: tags.append('ratio>25')
        vs=max(v.get('SNOW',-1),V.get(d-day,{}).get('SNOW',-1),V.get(d+day,{}).get('SNOW',-1))
        if vs==0: tags.append('valley 0 snow d-1..d+1')
        if 'TMIN' in h and h['TMIN']>20: tags.append('HET tmin>2C')
        if tags: print(d,'het snow %.1f prcp %.2f tmax %s tmin %s | val snow %s prcp %s tmin %s | ERA %.1f tmax %s'%(h['SNOW']/25.4,h.get('PRCP',-254)/254,h.get('TMAX'),h.get('TMIN'),v.get('SNOW'),v.get('PRCP'),v.get('TMIN'),ep,e(d,'tmax_c')),tags)
