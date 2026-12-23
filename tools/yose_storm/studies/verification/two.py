from mylib import *
F=forecasts('gefs')
def share(i,L,scale,need=5.0,trip=2):
    k=tot=0
    for P,T in F[i].values():
        ok=True; hit=False
        for j in range(L,L+trip):
            a=daysnow(P,T,j); b=daysnow(P,T,j-1) if j>1 else 0.0; c=daysnow(P,T,j-2) if j>2 else 0.0
            am=P.get(24*j+18); pm=P.get(24*j+24)
            if None in (a,b,c,am,pm): ok=False; break
            a,b,c=a*scale,b*scale,c*scale
            if am<=2.0 and pm<=0.3 and a+b>=0.1 and a+b+c>=need: hit=True
        if ok: tot+=1; k+=hit
    return k,tot
for i in (D(2021,1,22),D(2023,3,2),D(2023,2,19),D(2023,3,26),D(2024,2,27),D(2025,3,10),D(2026,2,13),D(2021,12,10)):
    for sc in (0.725,0.663):
        best=max(((share(i,L,sc) if L<=8 else share(i,L,sc,trip=1)),L) for L in range(3,9))
        print(i,'scale',sc,'best: %d of %d versions, first clear day %d days ahead'%(best[0][0],best[0][1],best[1]), [share(i,L,sc)[0] for L in range(3,9)])
