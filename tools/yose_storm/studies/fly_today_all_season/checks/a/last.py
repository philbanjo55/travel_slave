from sim import *
def st(groups,kind,gr,a=(11,1),b=(3,31)):
    o=[]
    for sets,lo,hi in groups:
        last=None
        for i in sorted({i for s in sets for i in A[s] if lo<=i.year+(i.month>6)<=hi}):
            if not onseason(i,*a) or i>D(i.year+(i.month>6),*b) or shut(i,full) or i.month==4: continue
            al=[x for x in cands(sets,i) if x[0]==kind]; cc=[x for x in al if x[1]==gr]
            if not cc or (gr=='P' and len(cc)<len(al)): continue
            x=min(cc,key=lambda x:(-x[2],x[3])); g=grade(i,x[3],kind!='late')
            if g is None or (last and i<last): continue
            o.append((i,x,g)); last=g['last']
    return o
H=[(['ecr','reforecast'],2000,2016),(['gefs11','gefs','ecmwf'],2017,2026)]
for nm,G in (('head',H),('head old',H[:1]),('big',H[1:]),('ecr',[(['ecr'],2000,2020)]),('r5',[(['reforecast'],2000,2020)])):
    for k,g in(('late','S'),('on','P')):
        for a,b in(((11,1),(3,31)),((1,5),(2,28)),((1,5),(2,14))):
            z=st(G,k,g,a,b); print(nm,k,g,a,b,len(z),'paper',sum(bool(t[2]['prize']) for t in z),'open',sum(bool(wins(t[2],full)) for t in z),'missing fly-day report',sum(C.snow(t[0]+day) is None for t in z),'snow in days before',sum(not t[2]['inf'] for t in z))
            if nm=='head' and k=='late' and b==(2,14): print([str(t[0]) for t in z])
import random
a=total('head','P0');b=total('head','P1');ys=list(a);d=[b[y][0]-a[y][0] for y in ys];random.seed(1)
q=sorted(sum(random.choices(d,k=27)) for _ in range(5000));print('boot',q[250],q[4750],'share>0',sum(x>0 for x in q)/5000)
for i,x,g in st(H,'late','S'): print(f((i,x,g)), 'open' if wins(g,full) else 'LOSS','shutdays',[str(d)[5:] for d in g['days'] if shut(d,full)])
