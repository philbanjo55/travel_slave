from mylib import *
import statistics as st
VAL=station('USC00049855'); HET=station('USC00043939')
def truth(d):
    v=snow1(VAL,d); src=VAL
    if v is None: v=snow1(HET,d); src=HET
    if v is None: return None
    w=src.get(d,{}).get('PRCP')
    return v, (None if w is None else w/254.0)   # snow in, water in (same station)
for src in ('reforecast','gefs'):
    F=load_fc(src)
    bins=[(-99,-2),(-2,0),(0,1.5),(1.5,3),(3,99)]
    acc={b:dict(n=0,ss=0.0,sw=0.0,cs=0.0,fs=0.0,rain=0,sn1=0) for b in bins}
    for i in sorted(F):
        if i.month not in (11,12,1,2,3): continue
        for n in (1,2,3):
            d=i+n*day; t=truth(d)
            if t is None or t[1] is None: continue
            per=[]
            for P,T in F[i].values():
                hs=[n*24+k for k in (0,6,12,18)]
                if any(P.get(h) is None or t_at(T,h) is None for h in hs): continue
                w=sum(P[h] for h in hs)
                tw=sum(P[h]*(t_at(T,h)-273.15) for h in hs)/w if w>0 else None
                sn=sum(P[h]/25.4*ratio(t_at(T,h)-273.15) for h in hs)
                per.append((w,tw,sn))
            if len(per)<3: continue
            wm=st.median(p[0] for p in per)
            if wm<6.35: continue          # forecast median >= 0.25 in water
            tws=[p[1] for p in per if p[1] is not None]
            tmed=st.median(tws)
            cur=sum(p[2] for p in per)/max(1e-9,sum(p[0] for p in per)/25.4)    # curve ratio in per in (pooled over versions)
            for b in bins:
                if b[0]<=tmed<b[1]:
                    a=acc[b]; a['n']+=1; a['ss']+=t[0]; a['sw']+=t[1]; a['cs']+=cur*t[1]; a['fs']+=st.median(p[2] for p in per); a['rain']+=t[0]==0; a['sn1']+=t[0]>=1
    print(src,'days 1-3 ahead, forecast median water >= 0.25 in')
    print('  T850 bin | days | rain / snow>=1in | station snow per in of water | curve snow per in of water | curve/station | forecast median snow (unscaled) total / station total')
    for b in bins:
        a=acc[b]
        if a['n']: print('  %5s..%-4s | %4d | %3d / %3d | %5.2f | %5.2f | %4.2f | %4.2f'%(b[0],b[1],a['n'],a['rain'],a['sn1'],a['ss']/a['sw'],a['cs']/a['sw'],a['cs']/a['ss'] if a['ss'] else float('nan'),a['fs']/a['ss'] if a['ss'] else float('nan')))
