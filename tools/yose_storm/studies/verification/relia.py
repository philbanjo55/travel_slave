from mylib import *
tr=Truth(True)
def sum3(d):
    v=[tr.snow(d-k*day) for k in range(3)]
    return None if None in v else sum(v)
for src,scales in (('gefs',(0.725,0.663)),('ecmwf',(0.907,0.857,0.791))):
    F=forecasts(src)
    base=[(i,n,sum3(i+n*day)) for i in sorted(F) if usable(i,tr.end) for n in range(3,9)]
    base=[b for b in base if b[2] is not None]
    pre={}
    for i,n,o in base:
        v=[]
        for P,T in F[i].values():
            x=[daysnow(P,T,k) for k in (n-2,n-1,n)]
            if None in x: continue
            v.append(sum(x))
        pre[(i,n)]=v
    tot5=sum(o>=5 for i,n,o in base)
    for sc in scales:
        for sh in (0.6,0.9):
            c=[(i,n,o) for i,n,o in base if len(pre[(i,n)])>=0.8*len(F[i]) and sum(x*sc>=4.99 for x in pre[(i,n)])/len(pre[(i,n)])>=sh]
            if c: print(f'{src} scale {sc}, {int(sh*10)} in 10 say 5 in+ (three reports ending 3-8 days ahead): {len(c)} case-days; station 5 in+ {sum(o>=5 for _,_,o in c)/len(c):.0%}, 3 in+ {sum(o>=2.99 for _,_,o in c)/len(c):.0%}, under 1 in {sum(o<1 for _,_,o in c)/len(c):.0%}; catches {sum(o>=5 for _,_,o in c)} of {tot5} station 5 in+ case-days')
