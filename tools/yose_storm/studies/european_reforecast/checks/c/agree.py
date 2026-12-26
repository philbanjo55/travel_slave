from lib import *
import sys
run=E.make(E.fc(),SC); [E.stored(s) for s in ('reforecast','gefs11','gefs')]
NE,NR='ecr','reforecast'
ms=sorted(set(AR.RUNS[NE].inits)&set(AR.RUNS[NR].inits)); ms=[i for i in ms if i<=D(2019,3,31)]
def cells(be,br,near=None,same=False,excl=False):
    out=collections.defaultdict(list); dl=collections.Counter()
    for i in ms:
        e,r=E.best_ok(NE,i),E.best_ok(NR,i)
        eo=e is not None and e['share']+1e-9>=be; ro=r is not None and r['share']+1e-9>=br
        if not(eo or ro): continue
        ld=r if ro else e; c='both' if eo and ro else 'A only' if ro else 'E only'
        if c=='both': dl[r['L']-e['L']]+=1
        out[c].append((i,ld['L'],ld['share']))
    return out,dl
f=lambda tr:f"{sum(t['out']=='prize' for t in tr)}/{len(tr)}"
for be,br in ((.9,1),(.8,.8),(.6,.6)):
    o,dl=cells(be,br); T={c:E.once(v) for c,v in o.items()}
    print(be,br,{c:f(t) for c,t in T.items()},'both: American target minus European',dict(dl))
    al=sorted([(t['i'],c,t) for c,tt in T.items() for t in tt],key=lambda x:(x[0],x[1])); G=[]
    for i,c,t in al:
        if G and E.stay_days(t)[0]<=max(E.stay_days(u)[-1] for _,u in G[-1]): G[-1].append((c,t))
        else: G.append([(c,t)])
    mixed=[g for g in G if len({c for c,_ in g})>1]
    print('  trips',len(al),'separate storms',len(G),'storms that sit in 2+ cells',len(mixed)); 
    for g in mixed: print('    ',[(c,str(t['i']),t['out']) for c,t in g])
    # by storm: did both forecasts fire at the bar on any workable morning of the storm
    res=collections.defaultdict(list)
    for g in G:
        cs={c for c,_ in g}; k='both' if 'both' in cs or {'A only','E only'}<=cs else cs.pop(); res[k].append(g[0][1]['out']=='prize')
    print('  by storm, first trip graded',{k:f'{sum(v)}/{len(v)}' for k,v in res.items()})
# good storms caught: strong rule on the American big sets themselves
fr=ab.TR['fresh']
def eps(a,b):
    pdd=[d for d in sorted(P) if P[d] and a<=d<=b and d.month in (11,12,1,2,3,4)]; ep=[]
    for d in pdd:
        if ep and (d-ep[-1][-1]).days<=2: ep[-1].append(d)
        else: ep.append([d])
    return [e for e in ep if any((fr[d] or 0)>=4.99 for d in e)]
for s in ('gefs11','gefs'):
    I=AR.RUNS[s].inits; ep=eps(I[0]+3*day,I[-1]+8*day); ep=[e for e in ep if sum((e[0]-k*day) in set(I) for k in range(3,9))>=4]
    for sh in (.9,.6):
        st=[set(E.stay_days(t)) for t in E.sim(s,sh)[0]]; print(s,I[0],I[-1],'good storms',len(ep),'caught at',sh,sum(any(set(e)&x for x in st) for e in ep))
I=set(AR.RUNS[NE].inits); ep=eps(D(1999,11,4),D(2022,4,8))
for sh in (.9,.6):
    tr=E.sim(NE,sh)[0]; print('E',len(ep),sh,sum(any(set(e)&set(E.stay_days(t)) for t in tr) for e in ep),'all prize storms any size')
for sh in (1.,): 
    tr=E.sim(NR,.9)[0]; ee=eps(D(1999,11,4),D(2019,4,8)); print('R5 5 of 5',len(ee),sum(any(set(e)&set(E.stay_days(t)) for t in tr) for e in ee))
ok=[e for e in ep if sum((e[0]-k*day) in I for k in range(3,9))==6]; print('E storms with all 6 mornings present',len(ok),sum(any(set(e)&set(E.stay_days(t)) for t in E.sim(NE,.9)[0]) for e in ok))
# temperature once a day on the American 5: what it does morning by morning
sys.argv=['x']
F=C.load_fc(NR)
for i,mem in F.items():
    for Pp,T in mem.values():
        for h in range(6,241,6):
            if h%24:
                a,b=T.get(h-h%24),T.get(h-h%24+24)
                if a is None or b is None: T.pop(h,None)
                else: T[h]=a+(b-a)*(h%24)/24+E.OFF_R5[(h%24)//6-1]
for sc in (.74,.857):
    E.make(F,sc,'r24',5); AR.RUNS['r24'].inits=list(AR.RUNS[NR].inits)
    for sh in (.9,.6):
        a=E.sim(NR,sh)[0]; b=E.sim('r24',sh)[0]; A={str(t['i']) for t in a}; Bb={str(t['i']) for t in b}
        print('T once a day, scale',sc,'bar',sh,'full',f(a),'coarse',f(b),'same morning',len(A&Bb),'killed',f([t for t in a if str(t['i']) not in Bb]),'created',f([t for t in b if str(t['i']) not in A]))
