from st import *
import statistics as S
def v(S_,d,k,sc):
    x=S_.get(d,{}).get(k)
    if x is None or x[2] or x[1]=='P': return None
    return x[0]/sc
def e(d,k):
    r=ERA.get(d); return float(r[k]) if r and r[k]!='' else None
# sliding 9-day windows over the whole record: median val-HET tmin, median val-HET tmax, median val-ERA tmax (>=5 pairs)
d=D(1999,10,1); out=[]
while d<=D(2026,11,30):
    a=[];b=[];c=[];sn=[];hs=[]
    for k in range(9):
        x=d+k*day
        vt,ht=v(VAL,x,'TMIN',10),v(HET,x,'TMIN',10)
        vx,hx,ex=v(VAL,x,'TMAX',10),v(HET,x,'TMAX',10),e(x,'tmax_c')
        if vt is not None and ht is not None: a.append(vt-ht)
        if vx is not None and hx is not None: b.append(vx-hx)
        if vx is not None and ex is not None: c.append(vx-ex)
    out.append((d, S.median(a) if len(a)>=5 else None, S.median(b) if len(b)>=5 else None, S.median(c) if len(c)>=5 else None))
    d+=day
for name,idx in (('tmin val-HET',1),('tmax val-HET',2),('tmax val-ERA',3)):
    xs=[o[idx] for o in out if o[idx] is not None]
    xs2=sorted(xs)
    print(name,'9-day median: n',len(xs),'p0.5%% %.1f p50 %.1f p99.5%% %.1f'%(xs2[int(.005*len(xs2))],xs2[len(xs2)//2],xs2[int(.995*len(xs2))]))
    # distinct episodes with the most extreme low windows
    cand=sorted([o for o in out if o[idx] is not None], key=lambda o:o[idx])
    seen=[]
    for o in cand:
        if all(abs((o[0]-s).days)>20 for s in seen):
            seen.append(o[0]); print('   low ',o[0],'%.1f'%o[idx], ' (tmin-het %s, tmax-het %s, tmax-era %s)'%tuple('%.1f'%x if x is not None else '.' for x in o[1:]))
        if len(seen)>=8: break
