import sys; sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/ex60')
from tl import *
G=collections.defaultdict(dict)
for (s,m,bi),p in F.items(): G[(s,m)][bi]=p
def pr(d,h,k,m,c,new):
    g=G.get((sea(d),N[m]+('' if k==1 else f'@{k}')),{})
    if len(g)==5 or (new and len(g)>=3):
        p=1-(g[b(c)] if b(c) in g else g[min(g,key=lambda x:abs(x-b(c)))])
    else: p=0. if c>70 else 1.
    return min(p,.05) if c>=95 else p
for nm,s in(('winters',(2024,2025)),('Dec26',(2026,))):
    for k in range(1,8):
        H=[(d,h) for (d,h,kk) in W if kk==k and 8<=h<=16 and (d,h) in TR and d[5:7] in('12','01') and sea(d) in s and len(W[(d,h,k)])>=3]
        if not H: continue
        y=np.array([TR[x][0] for x in H]); o=[np.array([np.mean([pr(*x,k,m,c,n) for m,c in W[(*x,k)].items()]) for x in H]) for n in(0,1)]
        ch=np.abs(o[0]-o[1])>1e-6; dd=np.array([x[0] for x in H]); U=np.unique(dd); diff=np.array([(((o[1]-y)**2-(o[0]-y)**2)[dd==u]).mean() for u in U])
        print(nm,'lead',k,'h',len(H),'days',len(U),'brier old %.4f new %.4f'%tuple(((q-y)**2).mean() for q in o),'day diff %.4f +/- %.4f'%(diff.mean(),diff.std()/len(U)**.5),'said old %.2f new %.2f real %.2f'%(o[0].mean(),o[1].mean(),y.mean()),'changed %.2f'%ch.mean())
