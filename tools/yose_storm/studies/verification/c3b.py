from mylib import *
import statistics as st, json, random
N='/tmp/claude-0/s/812067163339/scratchpad/imp_snow/'
VAL=station('USC00049855'); HET=station('USC00043939')
def truth(d):
    v=snow1(VAL,d); src=VAL
    if v is None: v=snow1(HET,d); src=HET
    if v is None: return None
    w=src.get(d,{}).get('PRCP'); tm=VAL.get(d,{}).get('TMIN', HET.get(d,{}).get('TMIN'))
    return v, (None if w is None else w/10.0), (None if tm is None else tm/10)
sample=json.load(open(N+'sample.json')); days=set(D.fromisoformat(x) for x in sample['days'])
for src in ('gefs','ecmwf'):
    F=load_fc(src); cases=[]
    for init in sample[src]:
        i=pd(init); fn=N+'new/%s_%s.csv'%(src,init)
        if not os.path.exists(fn) or i not in F: continue
        new=collections.defaultdict(dict)
        for r in csv.DictReader(open(fn)): new[(int(r['member']),r['field'])][int(r['hour'])]=float(r['value'])
        mems=sorted({m for m,f in new})
        keys=sorted(F[i], key=lambda k: (0 if k in ('0','c00','gec00','cf') else 1, k))
        for n in (1,2):
            d=i+n*day
            if d not in days: continue
            if n==2 and (i+day) not in days and False: pass
            t=truth(d)
            if t is None: continue
            hs=[n*24+k for k in (0,6,12,18)]
            # stored: all members, t850 water-weighted and curve ratio
            W=TW=SN=0.0
            for P,T in F[i].values():
                if any(P.get(h) is None or t_at(T,h) is None for h in hs): continue
                for h in hs:
                    W+=P[h]; TW+=P[h]*(t_at(T,h)-273.15); SN+=P[h]*ratio(t_at(T,h)-273.15)
            if W<=0: continue
            row=dict(d=d,n=n,snow=t[0],water=t[1],t850=TW/W,ratio=SN/W)
            # new fields: simple mean over fetched members and the 4 hours (not water-weighted: member ids differ between files)
            for f in ('t700','t2m','z0c','csnow','r700','z700'):
                v=[new[(m,f)][h] for m in mems for h in hs if h in new.get((m,f),{})]
                row[f]=sum(v)/len(v) if v else None
            cases.append(row)
    # one case per verification day: prefer n=1
    best={}
    for c in sorted(cases,key=lambda c:c['n']): best.setdefault(c['d'],c)
    for name,cs in (('day 1 only',[c for c in best.values() if c['n']==1]),('days 1+2 (as the study: every run-day x report day)',cases)):
        sn=[c for c in cs if c['snow']>=1]; rn=[c for c in cs if c['snow']<0.1]
        print(src,name,len(cs),'cases; snow>=1in',len(sn),'rain',len(rn))
        use=sn+rn; y=[True]*len(sn)+[False]*len(rn)
        for f,sign in (('ratio',1),('t850',-1),('t700',-1),('t2m',-1),('z0c',-1),('csnow',1),('r700',1)):
            xs=[c[f] for c in use]
            if any(x is None for x in xs): 
                ok=[k for k,x in enumerate(xs) if x is not None]
                if len(ok)<10: print('   %-6s not in files'%f); continue
                a=auc([sign*xs[k] for k in ok],[y[k] for k in ok]); a0=auc([use[k]['ratio'] for k in ok],[y[k] for k in ok]); print('   %-6s AUC %.3f (n %d; 850 ratio on the same cases %.3f)'%(f,a,len(ok),a0)); continue
            a=auc([sign*x for x in xs],y)
            # bootstrap difference vs ratio
            rng=random.Random(1); diffs=[]
            for _ in range(1000):
                idx=[rng.randrange(len(use)) for _ in use]
                yy=[y[k] for k in idx]
                if all(yy) or not any(yy): continue
                diffs.append(auc([sign*xs[k] for k in idx],yy)-auc([use[k]['ratio'] for k in idx],yy))
            diffs.sort()
            print('   %-6s AUC %.3f   minus 850 ratio: 90%% range %+.3f to %+.3f'%(f,a,diffs[int(.05*len(diffs))],diffs[int(.95*len(diffs))]))
