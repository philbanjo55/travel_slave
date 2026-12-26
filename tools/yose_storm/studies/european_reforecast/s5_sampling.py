"""question: what 10 versions can and cannot see. (a) the 8 American strong calls through 10 of their versions; (b) the whole American record
replayed with 10 random versions a morning; (c) R5 and the American sets with a 24-hourly temperature"""
import ecrlib as E, json, sys, numpy as np, collections
from math import comb
from concurrent.futures import ProcessPoolExecutor
from ecrlib import C, ab, AR, day, D, P
def hyp(N,K,n,k): return comb(K,k)*comb(N-K,n-k)/comb(N,n)
def arrays(s):
    run=E.stored(s); R=AR.rule(.9,E.WIN); I=run.inits; M=max(len(run.M[i]) for i in I); h=np.full((len(I),M,10),-1,np.int8); w=np.full((len(I),M,9),-1,np.int8)
    for a,i in enumerate(I):
        p0=AR.PM0[s][i]
        for m,v in enumerate(run.M[i]):
            hh=[None]+[ab.hit(v,j,R) for j in range(1,10)]
            for L in range(1,10):
                x=[hh[j] for j in range(L,min(L+1,9)+1)]
                if None not in x: h[a,m,L]=any(x)
            for n in range(9):
                sn=v[0].get(n+1); p=v[2].get(n) if n>=1 else p0[m]
                if sn is not None and p is not None: w[a,m,n]=(sn>=AR.WET_IN or p>1.0)
    return I,h,w
def tab(I,h,w,idx=None):
    hit={};wet={}
    if idx is not None: h=np.take_along_axis(h,idx[:,:,None],1); w=np.take_along_axis(w,idx[:,:,None],1)
    k=(h==1).sum(1);t=(h>=0).sum(1);kw=(w==1).sum(1);tw=(w>=0).sum(1)
    for a,i in enumerate(I):
        hit[i]={L:(int(k[a,L]),int(t[a,L])) if t[a,L] else None for L in range(1,10)}; wet[i]={n:kw[a,n]/tw[a,n] if tw[a,n] else None for n in range(9)}
    return hit,wet
def draw(a):
    s,seeds=a; I,h,w=arrays(s); run=AR.RUNS[s]; full=tab(I,h,w); E.TAB[s]=full; nv=run.nver; ref=[E.sim(s,.9)[0],E.sim(s,.6)[0]]; ch=[E.sim(s,.9,fast=False)[0],E.sim(s,.6,fast=False)[0]]; assert ref==ch
    truth={i:E.best_ok(s,i) for i in I}; out=[]; n=np.array([len(run.M[i]) for i in I])
    for sd in seeds:
        rng=np.random.default_rng(sd); r=rng.random((len(I),h.shape[1])); r[np.arange(h.shape[1])[None,:]>=n[:,None]]=9; idx=np.argsort(r,1)[:,:10]
        run.nver=10; E.TAB[s]=tab(I,h,w,idx); t9=E.sim(s,.9)[0]; t6=E.sim(s,.6)[0]; ps=[t for t in t6 if t['share']+1e-9<.9]
        full9={t['i'] for t in ref[0]}; q=[truth[t['i']] for t in t9]
        out.append(dict(seed=sd,s9=[len(t9),sum(t['out']=='prize' for t in t9)],ps=[len(ps),sum(t['out']=='prize' for t in ps)],same=sum(t['i'] in full9 for t in t9),full_share=[None if x is None else round(x['share'],3) for x in q],out9=[t['out'] for t in t9]))
        run.nver=nv
    return s,out,[(str(t['i']),t['out'],truth[t['i']]['k'],truth[t['i']]['tot']) for t in ref[0]]
def rel(name):
    """per-storm reliability of 9 in 10+, 3-8 days ahead, whatever the timing (as s2_main)"""
    run=AR.RUNS[name]; pts=[(i+L*day,c['share'],ab.outcome(i+L*day,2)) for i in run.inits for L in range(3,9) for c in [E.cell(name,i,L)] if c]; pts=[p for p in pts if p[2] is not None]; o={}
    for nm,lo,hi in (('9+',.9,1.1),('6-8',.6,.9),('3-5',.3,.6)):
        x=[p for p in pts if lo<=p[1]+1e-9<hi]; G=[]
        for d in sorted({p[0] for p in x}):
            if G and (d-G[-1][-1]).days<=2: G[-1].append(d)
            else: G.append([d])
        o[nm]=dict(mornings=len(x),prize=sum(p[2]=='prize' for p in x),storms=len(G),storm_prize=sum(any(p[2]=='prize' for p in x if p[0] in g) for g in G))
    return o
def coarse(s):
    """temperature cut to 00 UTC values, straight line + offsets; scale refitted on all its winters (as the project's scale was)"""
    F=C.load_fc(s); base=E.stored(s)
    for i,mem in F.items():
        for Pp,T in mem.values():
            v={h:T[h] for h in T if h%24==0}
            for h in range(6,241,6):
                if h%24:
                    a,b=v.get(h-h%24),v.get(h-h%24+24)
                    if a is None or b is None: T.pop(h,None)
                    else: T[h]=a+(b-a)*(h%24)/24+E.OFF_R5[(h%24)//6-1]
    B=C.build(F); sc=C.fit_scale(B,[i for i in sorted(B) if C.usable(i)]); nm=s+'_24h'; E.make(F,sc[0],nm,ab.NVER[s]); AR.RUNS[nm].inits=[i for i in base.inits]
    return dict(scale=sc[0],project_scale=ab.SCALE[s],strong=E.tally(E.sim(nm,.9)[0]),four=E.tally(E.sim(nm,.8)[0]),six=E.tally(E.sim(nm,.6)[0]),strong_list=[(str(t['i']),t['out']) for t in E.sim(nm,.9)[0]],strong_mornings={str(t['i']):(lambda c:None if c is None else f"{c['k']} of {c['tot']} timing {'ok' if c['ok'] else 'no'}")(E.cell(nm,t['i'],(E.best_ok(s,t['i']))['L'])) for t in E.sim(s,.9)[0]})
if __name__=='__main__':
    O={}; ND=200
    with ProcessPoolExecutor(4) as ex:
        fa=ex.submit(draw,('gefs11',list(range(ND)))); fb=ex.submit(draw,('gefs',list(range(ND)))); fc={s:ex.submit(coarse,s) for s in ('reforecast','gefs11','gefs')}
        A,B=fa.result(),fb.result(); O['coarse_T']={s:f.result() for s,f in fc.items()}
    st=A[2]+B[2]; O['strong_through_10']=[dict(decided=d,out=o,full=f'{k} of {n}',p_9_or_10=round(sum(hyp(n,k,10,x) for x in (9,10) if x<=k and 10-x<=n-k),3),p_6_to_8=round(sum(hyp(n,k,10,x) for x in (6,7,8) if x<=k and 10-x<=n-k),3)) for d,o,k,n in st]
    for x in O['strong_through_10']: print(x)
    print('expected number of the 8 seen as strong through 10 versions (count only)',round(sum(x['p_9_or_10'] for x in O['strong_through_10']),2))
    t=[(a['s9'][0]+b['s9'][0],a['s9'][1]+b['s9'][1],a['ps'][0]+b['ps'][0],a['ps'][1]+b['ps'][1],a['same']+b['same']) for a,b in zip(A[1],B[1])]; t=np.array(t); q=lambda v:[round(float(x),1) for x in (v.mean(),*np.quantile(v,(.05,.95)))]
    fs=[x for r in A[1]+B[1] for x in r['full_share']]; ou=[x for r in A[1]+B[1] for x in r['out9']]; nw=sum(x is None for x in fs); fs=[-1 if x is None else x for x in fs]; 
    O['ten_of_big']=dict(draws=ND,strong_trips=q(t[:,0]),strong_prizes=q(t[:,1]),strong_rate=round(t[:,1].sum()/t[:,0].sum(),3),possible_trips=q(t[:,2]),possible_rate=round(t[:,3].sum()/t[:,2].sum(),3),same_as_full=q(t[:,4]),
        full_set_not_workable=round(nw/len(fs),3),share_truly_9=round(float(np.mean([x+1e-9>=.9 for x in fs])),3),rate_when_truly_9=round(float(np.mean([o=='prize' for x,o in zip(fs,ou) if x+1e-9>=.9])),3),rate_when_not=round(float(np.mean([o=='prize' for x,o in zip(fs,ou) if x+1e-9<.9])),3),share_all_prizes=round(float(np.mean(t[:,0]==t[:,1])),3))
    print(O['ten_of_big'])
    for s,v in O['coarse_T'].items(): print(s,v)
    for s in ('reforecast','gefs11','gefs'): E.stored(s)
    E.make(E.fc(),json.load(open('results_scale.json'))['main']['odd'][0]); O['reliability']={s:rel(s) for s in ('ecr','reforecast','gefs11','gefs')}; print(O['reliability'])
    # how sure 10 versions make you: the true share behind 9 of 10
    from random import Random
    O['binomial']={'9 of 10, 90% range (Clopper-Pearson)':[0.606,0.995],'10 of 10':[0.741,1.0]}
    E.dump(O,'results_sampling.json')
