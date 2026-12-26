exec(open('cmp.py').read().split("for nm,sh,key")[0])
def out(d0,n):
    v=[P(d0+k*day) for k in range(n)]
    return 1 if any(x for x in v if x) else None if None in v else 0
print('mornings where the aimed-days (X,X+1) test drops a stay that did hold a prize:')
for i in sorted(A):
    a=A[i]; Ls=[L for L in range(3,9) if elig(a,L)]
    if not Ls: continue
    L=max(Ls,key=lambda L:(a['cnt'][L],-L))
    o=out(i+2*day,L); o2=out(i+L*day,2)
    if a['cnt'][L]<=5 and o is not None and o2 is None: print(i,L,a['cnt'][L],o,[(str(i+k*day),P(i+k*day)) for k in range(2,L+2)])
# trips of n days with extension up to 3
for n in(3,4,5,6):
    k=m=d=0
    for i in sorted(A):
        g=out(i+2*day,n)
        if g is None or out(i+n*day,2) is None: continue
        m+=1
        if g: k+=1; continue
        for e in range(1,4):
            z=out(i+2*day,n+e)
            if z is None: break
            if z: k+=1; break
    print('random n',n,'+ up to 3',m,k,round(k/m,3))
# storms: any prize with the band's own targets only / day after last target
E2=J['storm_list']; from collections import Counter
s=[x for x in E2 if x['band']=='9-10 of 10' and not x['any']]
for x in s:
    d0,d1=[dt.date.fromisoformat(z) for z in x['days']]
    print(x['days'],x['n'],'first',x['first_morning'],x['first_target'],'prize in all target days+1:',[str(d0+k*day) for k in range((d1-d0).days+2) if P(d0+k*day)])
