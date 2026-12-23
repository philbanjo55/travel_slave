import json, csv, collections
from mylib import *
SN='/tmp/claude-0/s/812067163339/scratchpad/imp_snow/'
tr=Truth(True)
S=json.load(open(SN+'sample.json')); W={D.fromisoformat(x) for x in S['days']}
def newf(src,i):
    out=collections.defaultdict(lambda: collections.defaultdict(dict))   # member -> field -> hour -> value
    for r in csv.DictReader(open(SN+'new/%s_%s.csv'%(src,i.strftime('%Y%m%d')))):
        out[r['member']][r['field']][int(r['hour'])]=float(r['value'])
    return out
def auc(pos,neg):   # P(pos > neg)
    n=0.0
    for a in pos:
        for b in neg: n+= 1.0 if a>b else (0.5 if a==b else 0.0)
    return n/(len(pos)*len(neg))
for src in ('gefs','ecmwf'):
    F=forecasts(src); cases=[]
    for istr in S[src]:
        i=pd(istr)
        try: N=newf(src,i)
        except FileNotFoundError: continue
        for n in (1,2):
            d=i+n*day
            if d not in W or (n==2 and (i+day) not in W and False): continue
            if n==2 and (d-day) in {pd(x) for x in S[src]}: pass
            s=tr.snow(d)
            if s is None: continue
            hrs=(24*n,24*n+6,24*n+12,24*n+18)
            acc=collections.defaultdict(list)
            for m,(P,T) in F[i].items():
                if m not in N: continue
                p=[P.get(h) for h in hrs]; t=[tk(T,h) for h in hrs]
                if None in p or None in t or sum(p)<=0: continue
                w=sum(p)
                acc['ratio850'].append(sum(pp*slr(tt-273.15) for pp,tt in zip(p,t))/w)
                acc['t850'].append(-sum(pp*(tt-273.15) for pp,tt in zip(p,t))/w)
                for f in ('t700','t2m','z0c'):
                    v=[N[m][f].get(h) for h in hrs] if f in N[m] else [None]
                    if None in v: continue
                    acc[f].append(-sum(pp*vv for pp,vv in zip(p,v))/w)
            if not acc['ratio850']: continue
            cases.append((d,n,s,{k:sum(v)/len(v) for k,v in acc.items() if v},len(acc['ratio850'])))
    # as the study: day 1 always, day 2 only when it is also a candidate (and not itself a day-1 case of another run? keep all)
    snow=[c for c in cases if c[2]>=1.0]; rain=[c for c in cases if c[2]<0.1]
    print(f'{src}: {len(cases)} cases (versions per case {min(c[4] for c in cases)}-{max(c[4] for c in cases)}); snow 1in+ {len(snow)}, rain {len(rain)}')
    for k in ('ratio850','t850','t700','t2m','z0c'):
        a=[c[3][k] for c in snow if k in c[3]]; b=[c[3][k] for c in rain if k in c[3]]
        if a and b: print(f'   {k:9} AUC snow vs rain {auc(a,b):.3f}  (n {len(a)}/{len(b)})')
    d1=[c for c in cases if c[1]==1]; snow=[c for c in d1 if c[2]>=1.0]; rain=[c for c in d1 if c[2]<0.1]
    print('   day 1 only:', ' '.join('%s %.3f'%(k,auc([c[3][k] for c in snow if k in c[3]],[c[3][k] for c in rain if k in c[3]])) for k in ('ratio850','t850','t700','t2m','z0c') if any(k in c[3] for c in snow)))
