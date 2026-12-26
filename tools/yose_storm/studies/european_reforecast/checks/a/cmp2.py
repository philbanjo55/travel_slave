exec(open('cmp.py').read().split("for nm,sh,key")[0])
W=json.load(open('strong2.json')); all6=json.load(open('all62.json'))
th6={t['decided'] for k in('strong_trips','possible_trips') for t in J[k]}; me={t['i'] for t in all6}
print('blind .6 dates not theirs',sorted(me-th6),'theirs not blind',sorted(th6-me))
bb={t['i'] for t in all6 if t['best']<9}; tp={t['decided'] for t in J['possible_trips']}
print('blind band by best',len(bb),'minus theirs',bb-tp,'theirs minus',tp-bb)
pz={t['decided']:t['out']=='prize' for k in('strong_trips','possible_trips') for t in J[k]}
print('prize disagreements',[(t['i'],t['prize'],pz.get(t['i'])) for t in all6 if t['i'] in pz and bool(t['prize'])!=pz[t['i']]])
# ungraded
for i in sorted(A):
    a=A[i]; Ls=[L for L in range(3,9) if elig(a,L)]
    if not Ls: continue
    L=max(Ls,key=lambda L:(a['cnt'][L],-L))
    if a['cnt'][L]>5: continue
    def out(d0,n):
        v=[P(d0+k*day) for k in range(n)]
        return 1 if any(x for x in v if x) else None if None in v else 0
    o=out(i+2*day,L); o2=out(i+L*day,2)
    if o is not None and o2 is None: print('dropped only by aimed-days test',i,'L',L,'cnt',a['cnt'][L],'stay prize',o,[ (str(i+k*day),P(i+k*day)) for k in range(2,L+2)])
# in first (floor)
C=chase
def f(d): return C.snow(d+day) or 0.0
def wet(d): e=C.ERA.get(d); return (C.snow(d+day) or 0)>=.1 or (e is not None and e[3]>1.0)
for key in('strong_trips','possible_trips'):
    k=0
    for t in J[key]:
        a=dt.date.fromisoformat(t['decided'])+day; ok=f(a)<1; n=1
        while ok and n<10 and wet(a-n*day):
            ok=f(a-n*day)<1; n+=1
        k+=ok
        if ok!=t['in_first']: print('in_first differs',t['decided'],ok)
        if key=='strong_trips' and not ok: print('  not first',t['decided'],[(str(a-m*day),round(f(a-m*day),1),wet(a-m*day)) for m in range(3)])
    print(key,'in first',k,len(J[key]))
D0=sorted(A)
for n in(3,4,5,6):
    v=[]
    for i in D0:
        x=[P(i+(k+2)*day) for k in range(n)]; v.append(1 if any(y for y in x if y) else None if None in x else 0)
    g=[x for x in v if x is not None]; print('random',n,len(g),round(sum(g)/len(g),3))
