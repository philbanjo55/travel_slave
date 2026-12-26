from v import *
import statistics
def rest(T,w,i):   # decline on morning i, plan now from the next morning
    t=pick([x for x in T if x['i']>i],w,*P0); return t,(t['win'] if t else mar[w][1])
def onprev(ss,i,n=3):
    r=[]
    for k in range(1,n+1):
        for s in ss:
            if i-k*day in AR.RUNS[s].M and i-k*day in AR.RUNS[s].inits:
                b=E.best_ok(s,i-k*day)
                if b and b['share']>=.6-1e-9: r.append(f"-{k}d {b['share']:.2f} {s} L{b['L']}")
    return r
for nm,e in (('base',1.205),('even',1.411)):
    setscale(e,1); old,big=head(); H=old+[t for t in big if t['w']>=2017]
    print('#####',nm); 
    for lab_,sel in (('strong',SL),('possible',PL)):
        L=lst(H,sel,(1,5),(2,14)); a=b=n=0; a2=b2=0;fr=[]
        for t in L:
            w=t['w']; pre=pick([x for x in H if x['i']<t['i'] or (x['i']==t['i'] and not x['late'])],w,*P0); r,rw=rest(H,w,t['i']); 
            ss=['ecr','reforecast'] if w<2017 else ['gefs11','gefs','ecmwf']
            print(lab_,f(t),'| already flown under plan:',str(pre['i'])+(' win' if pre['win'] else ' miss') if pre else 'no','| decline->',(f(r) if r else 'March '+('win' if rw else 'miss')),'| onsite nights',t['n'],'| ontime calls before',onprev(ss,t['i']))
            a2+=t['win'];b2+=rw
            if not pre: n+=1;a+=t['win'];b+=rw
        print(f'  {lab_}: all {len(L)}: fly {a2}, decline {b2} | still waiting {n}: fly {a} {E.wilson(a,n)}, decline {b} {E.wilson(b,n)}')
    # broad: no trip yet by date d, plan from there
    for md in ((1,5),(1,15),(1,25),(2,5),(2,14)):
        n=k=f0=0
        for w in range(2000,2027):
            if pick([x for x in H if x['i']<dt(w,md)],w,*P0): continue
            t,x=rest(H,w,dt(w,md)-day); n+=1;k+=x
        print('   plan-now win chance when nothing flown by',md,f'{k}/{n}',E.wilson(k,n))
    L=lst(H,SL); print('  strong late all season',sum(t['win'] for t in L),len(L),E.wilson(sum(t['win'] for t in L),len(L)),'nights',statistics.mean(t['n'] for t in L), 'valley report missing on flying day',sum(C.snow1(C.VAL,t['i']+day) is None for t in L),'before 2010 (no closure list)',sum(t['i']<D(2010,1,1) for t in L),'since',sum(t['win'] for t in L if t['i']>=D(2010,1,1)),sum(t['i']>=D(2010,1,1) for t in L),'2017+',sum(t['win'] for t in L if t['w']>=2017),sum(t['w']>=2017 for t in L), 'had on-time call 1-2 mornings before',sum(bool(onprev(['ecr','reforecast'] if t['w']<2017 else ['gefs11','gefs','ecmwf'],t['i'],2)) for t in L))
    for A in ('strong late','possible on time'):
        LL=lst(H,SL if A[0]=='s' else PO)
    # base rate: random stay same length, same season, wins?
    import random; rng=random.Random(1); ds=[t for t in L]; hit=tot=0
    for t in ds:
        for w in range(2000,2027):
            for sh in range(-7,8,2):
                try: s0=D(w-1 if t['i'].month>=9 else w,t['i'].month,min(t['i'].day,28))+sh*day
                except: continue
                v=[P.get(s0+k*day) for k in range(1,t['L']+2)]
                if all(x is None for x in v): continue
                tot+=1; hit+= any(x and not cl(s0+(k+1)*day) for k,x in enumerate(v))
    print('  same length stay on a random date wins',round(hit/tot,2))
    print('  March 3-7 wins',sum(mar[w][1] for w in range(2000,2027)),'/27', '| 5-7 random')
