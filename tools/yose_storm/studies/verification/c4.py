from mylib import *
import statistics as st
VAL=station('USC00049855'); HET=station('USC00043939')
TRUTH_END=max(d for S_ in (VAL,HET) for d,x in S_.items() if 'SNOW' in x)
def snow(d):
    v=snow1(VAL,d)
    return v if v is not None else snow1(HET,d)
def sum3(d):
    v=[snow(d-k*day) for k in range(3)]
    return None if None in v else sum(v)
def study(src,sc,share_need=0.6):
    F=load_fc(src); rows=[]
    for i in sorted(F):
        if i.month not in (11,12,1,2,3) or i+9*day>TRUTH_END: continue
        for n in range(3,9):
            o=sum3(i+n*day)
            if o is None: continue
            per=[]; miss=0
            for P,T in F[i].values():
                hs=[k*24+h for k in (n-2,n-1,n) for h in (0,6,12,18)]
                if any(P.get(h) is None or t_at(T,h) is None for h in hs): miss+=1; continue
                w=sum(P[h] for h in hs); s=sum(P[h]/25.4*ratio(t_at(T,h)-273.15) for h in hs)*sc
                t=sum(P[h]*(t_at(T,h)-273.15) for h in hs)/w if w>0 else None
                per.append((s,t))
            if not per or miss/(miss+len(per))>0.2: continue
            sh=sum(s>=4.99 for s,t in per)/len(per)
            if sh+1e-9<share_need: continue
            ts=[t for s,t in per if t is not None]
            rows.append(dict(i=i,d=i+n*day,T=st.median(ts),warm=sum(t>1.5 for t in ts)/len(ts),o=o,sh=sh))
    rows.sort(key=lambda r:(r['d'],r['i'])); storms=[]
    for r in rows:
        if storms and (r['d']-storms[-1][-1]['d']).days<=2: storms[-1].append(r)
        else: storms.append([r])
    first=[min(g,key=lambda r:r['i']) for g in storms]
    print(src,'call mornings',len(rows),'storms',len(first))
    for lo,hi,nm in ((-99,0,'under 0 C'),(0,1.5,'0 to 1.5 C'),(1.5,99,'over 1.5 C')):
        b=[r for r in first if lo<=r['T']<hi]; c=[r for r in rows if lo<=r['T']<hi]
        print('   %-11s storms %3d: station 3 in+ %3d, under 1 in %3d | every call morning %4d: 3 in+ %3.0f%%'%(nm,len(b),sum(r['o']>=2.99 for r in b),sum(r['o']<1 for r in b),len(c),100*sum(r['o']>=2.99 for r in c)/max(1,len(c))))
    for lo,hi,nm in ((-0.01,0.2,'warm-version share under 20%'),(0.2,0.5,'20-50%'),(0.5,1.01,'50%+')):
        b=[r for r in first if lo<r['warm']<=hi] if lo>=0 else [r for r in first if r['warm']<=hi]
        print('   %-28s storms %3d: station 3 in+ %3d, under 1 in %3d'%(nm,len(b),sum(r['o']>=2.99 for r in b),sum(r['o']<1 for r in b)))
    y=[r['o']<2.99 for r in first]
    print('   AUC of storm T850 for a bust (under 3 in): %.2f ; of warm share %.2f ; busts %d of %d'%(auc([r['T'] for r in first],y),auc([r['warm'] for r in first],y),sum(y),len(y)))
    return first,rows
f,r=study('reforecast',0.74)
study('gefs11',1.348)
fg,rg=study('gefs',0.725)
for x in rg:
    if D(2023,3,22)<=x['i']<=D(2023,3,28): print('   gefs call',x['i'],'for',x['d'],'share %.2f storm T850 %+.1f warm share %.2f station 3-report snow %.1f'%(x['sh'],x['T'],x['warm'],x['o']))
