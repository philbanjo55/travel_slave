"""question 6: sensitivities. One line a setting; nothing is picked. (half of the settings a process, 4 processes)"""
import ecrlib as E, json, collections, sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from ecrlib import C, ab, AR, day, D, P
SC=json.load(open('results_scale.json')); s0=SC['main']['odd'][0]; se=SC['main']['even'][0]
def dry_match():
    """the dry-test amounts of cell a that are passed as often as R5 passes 2.0 / 0.3 mm (odd winters, days 1-8, same start days)"""
    F=E.fc(); R=C.load_fc('reforecast'); a={2:[],3:[]}; b={2:[],3:[]}
    for i in F:
        if i in R and C.wyear(i)%2:
            for k,h in ((2,18),(3,24)):
                a[k]+=[p.get(24*n+h) for p,t in F[i].values() for n in range(1,9)]; b[k]+=[x for x in (p.get(24*n+h) for p,t in R[i].values() for n in range(1,9)) if x is not None]
    return [round(float(np.quantile(a[k],np.mean(np.array(b[k])<=v))),3) for k,v in ((2,2.0),(3,0.3))]
def read(nm,bar9=.9,bar6=.6,sel=None):
    N='ecr'; t9=[t for t in E.sim(N,bar9)[0] if sel is None or sel(t)]; t6=[t for t in E.sim(N,bar6)[0] if sel is None or sel(t)]; ps=[t for t in t6 if t['share']+1e-9<bar9]
    run=AR.RUNS[N]; el=[(i,r['L'],r['share']) for i in run.inits for r in [E.best_ok(N,i)] if r and r['share']+1e-9<bar6]; b=E.once(el)
    pts=[(i,i+L*day,c['share'],ab.outcome(i+L*day,2)) for i in run.inits for L in range(3,9) for c in [E.cell(N,i,L)] if c and c['share']+1e-9>=bar9]
    pts=[p for p in pts if p[3] is not None]; G=[]
    for x in sorted({p[1] for p in pts}):
        if G and (x-G[-1][-1]).days<=2: G[-1].append(x)
        else: G.append([x])
    st=sum(any(p[3]=='prize' for p in pts if p[1] in g) for g in G)
    T=E.tally; d=dict(name=nm,strong=T(t9),possible=T(ps),six_up=T(t6),nocall=T(b),rel9_mornings=[len(pts),sum(p[3]=='prize' for p in pts)],rel9_storms=[len(G),st],strong_list=[(str(t['i']),t['out']) for t in t9])
    return d
def job(a):
    nm,fcargs,scale,kw=a; dry=kw.pop('dry',None); save=dict(ab.BASE)
    if dry: ab.BASE.update(dry_am=dry[0],dry_pm=dry[1])
    E.make(E.fc(**fcargs),scale); r=read(nm,**kw); r['scale']=scale; ab.BASE.clear(); ab.BASE.update(save); return r
if __name__=='__main__':
    dm=dry_match(); print('dry amounts matched to R5:',dm)
    J=[('MAIN (cell a, odd-winter scale)',{},s0,{}),('scale x 0.85',{},s0*.85,{}),('scale x 1.15',{},s0*1.15,{}),('scale fitted on even winters',{},se,{}),('scale fitted on all winters',{},SC['main']['all'][0],{})]
    for k,v in (('cell c',dict(cell='c')),('cells a+c',dict(cell='ac')),('cells a+b+c',dict(cell='abc')),('cell b',dict(cell='b')),('T +1 C',dict(shift=1.)),('T -1 C',dict(shift=-1.)),('no offsets',dict(off=E.OFF_0)),('WB2 offsets',dict(off=E.OFF_WB2)),('pooled versions',dict(versions='all')),('oldest version',dict(versions='oldest'))):
        J.append((k+', scale refitted (odd)',v,SC[k]['odd'][0],{}))
        if k in ('T +1 C','T -1 C','pooled versions'): J.append((k+', main scale kept',v,s0,{}))
    J+=[('dry-test amounts matched to R5 (%.2f / %.2f mm)'%tuple(dm),{},s0,dict(dry=dm)),('strong bar 8 of 10',{},s0,dict(bar9=.8)),('strong bar 10 of 10',{},s0,dict(bar9=1.0))]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(job,J))
    # crossed: each half of the winters on the scale fitted on the other half
    a=[]; 
    parts=[]
    for sc,odd in ((se,1),(s0,0)):
        E.make(E.fc(),sc); parts.append((E.sim('ecr',.9)[0],E.sim('ecr',.6)[0],odd))
    t9=[t for x,_,o in parts for t in x if t['wy']%2==o]; t6=[t for _,x,o in parts for t in x if t['wy']%2==o]
    R.append(dict(name='crossed: each half on the other half\'s scale',strong=E.tally(t9),possible=E.tally([t for t in t6 if t['share']+1e-9<.9]),six_up=E.tally(t6),nocall=None,rel9_mornings=None,rel9_storms=None,strong_list=[(str(t['i']),t['out']) for t in t9],scale=None))
    f=lambda x:'-' if x is None else f"{x['prize']}/{x['trips']} (nothing {x['nothing']})"
    for r in R: print(f"{r['name']:52} scale {r['scale'] or 0:.3f} strong {f(r['strong'])} possible {f(r['possible'])} no call {f(r['nocall'])} 9+ storms {r['rel9_storms']}")
    E.dump(dict(dry_matched=dm,rows=R),'results_sens.json')
