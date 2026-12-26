exec(open('cmp.py').read().split("for nm,sh,key")[0])
def out(d0,n):
    v=[P(d0+k*day) for k in range(n)]
    return 1 if any(x for x in v if x) else None if None in v else 0
def full(i,L):
    g=out(i+2*day,L)
    if g is None or out(i+L*day,2) is None: return None
    if g: return 1,L
    for e in range(1,4):
        z=out(i+2*day,L+e)
        if z is None: break
        if z: return 1,L+e
    return 0,L+3
rr={}; dd={}
for L in range(3,9):
    v=[x for x in (full(i,L) for i in A) if x]; rr[L]=sum(x[0] for x in v)/len(v); dd[L]=sum(x[1] for x in v)/len(v)
print('random, by L: rate',{k:round(x,3) for k,x in rr.items()},'days',{k:round(x,1) for k,x in dd.items()})
c=[]
for i in sorted(A):
    a=A[i]; Ls=[L for L in range(3,9) if elig(a,L)]
    if Ls:
        L=max(Ls,key=lambda L:(a['cnt'][L],-L)); c.append((i,L,a['cnt'][L]))
for nm,lo,hi in(('0-5',0,5),('3-5',3,5),('0-2',0,2),('6-10',6,10)):
    T=[];busy=None
    for i,L,k in c:
        if not lo<=k<=hi: continue
        g=full(i,L)
        if g is None or (busy and i+day<=busy): continue
        T.append((i,L,g)); busy=i+(g[1]+1)*day
    n=len(T); mo=collections.Counter(t[1] for t in T)
    print(nm,n,'prizes',sum(t[2][0] for t in T),'days',round(sum(t[2][1] for t in T)/n,1),'aimed days',dict(sorted(mo.items())),'random rate at same lengths',round(sum(rr[t[1]] for t in T)/n,3))
for i,L,k in c:
    if k<=5 and full(i,L) is None and grade(i,L)[0]==1: print('dropped, prize in extension or window:',i,L,k,grade(i,L)[1],[(str(i+q*day),P(i+q*day)) for q in range(2,L+5)])
# storm any prize variants
pts=[(i,L,i+L*day,A[i]['cnt'][L],out(i+L*day,2)) for i in A for L in range(3,9)]; pts=[p for p in pts if p[4] is not None]
X=sorted({p[2] for p in pts if p[3]>=3}); G=[]
for x in X:
    if G and (x-G[-1][-1]).days<=2: G[-1].append(x)
    else: G.append([x])
r=collections.defaultdict(lambda:[0]*5)
for g in G:
    q=[p for p in pts if p[2] in g]; m=max(p[3] for p in q); b,lo,hi=('9-10',9,10) if m>=9 else('6-8',6,8) if m>=6 else('3-5',3,5)
    inb=[p for p in q if lo<=p[3]<=hi]; s=r[b]
    s[0]+=1; s[1]+=any(p[4] for p in inb); s[2]+=any(p[4] for p in q if p[3]>=3); s[3]+=any(P(d) for d in g); f=min(inb,key=lambda p:(p[0],-p[3])); s[4]+=f[4]
print('storms: n, any prize (in-band readings only = theirs), any prize (all target days, that day or next), any prize (target days only), first call',dict(r))
print(all(P(d) is not None for d in [dt.date(2011,3,18)+k*day for k in range(9)]),[(str(d),chase.clear(d),chase.snow(d)) for d in [dt.date(2011,3,18)+k*day for k in range(11)]])
print('ungraded cells in possible/strong trips',[str(t['i']) for t in sim2(.6) if t['prize'] is None] if 'sim2' in globals() else '')
