import odds; from odds import *
def truth(d):
    t=TR.get(d)
    if not t or sum(h in t for h in H)<5: return None
    v=[t[h][0] if h in t else None for h in H]; n=len(v)
    for i in range(n):
        if v[i] is None:
            L=next((v[j] for j in range(i-1,-1,-1) if v[j] is not None),None); R=next((t[h][0] for h in range(9+i,17) if h in t),None)
            v[i]=R if L is None else L if R is None else min(L,R)
    return np.array(v,float)
ALL=sorted(d for d in TR if d[5:7] in('12','01') and d>='2024-12-01' and d<'2026-12-26' and truth(d) is not None)
NOV=sorted(d for d in TR if d[5:7]=='11' and d>='2024-11-01' and truth(d) is not None)
def cell(c): return np.array([c[:3].mean(),c[3:6].mean(),c[6:].mean()])
MU=70.
def analogs(c,k,pool,sh=1.0,bw=16.):
    x=MU+sh*(cell(c)-MU); kk=min(k,7); w=[];T=[]
    for d in pool:
        for q,f in((kk,1.),(kk-1,.5),(kk+1,.5)):
            p=pred(d,q) if 1<=q<=7 else None
            if p is None: continue
            z=((cell(p)-x)**2).mean(); w.append(f*np.exp(-z/(2*bw*bw))); T.append(truth(d))
    return np.array(w),np.array(T)
def P(c,k,pool,fn,sh=1.0):
    w,T=analogs(c,k,pool,sh); w=w+1e-9; return float((w*np.array([fn(t) for t in T])).sum()/w.sum()), float(w.sum()**2/(w**2).sum())
g2=lambda t:run(t,H,2); g4=lambda t:run(t,H,4)
if __name__=='__main__':
    print('days',len(ALL),{s:(sum(season(d)==s for d in ALL),round(np.mean([g2(truth(d)) for d in ALL if season(d)==s]),2)) for s in(2024,2025,2026)})
    # check: leave one season out
    for k in(2,3,4,5,6,7):
        r=[]
        for d in ALL:
            c=pred(d,k)
            if c is None: continue
            pool=[e for e in ALL if season(e)!=season(d)]
            r.append((P(c,k,pool,g2)[0],g2(truth(d)),season(d)))
        a=np.array(r); base=a[:,1].mean(); s=' '.join(f'{lo:.1f}-{hi:.1f}: {len(q)}d said {q[:,0].mean():.2f} got {q[:,1].mean():.2f}' for lo,hi in((0,.2),(.2,.4),(.4,.6),(.6,.8),(.8,1.01)) for q in [a[(a[:,0]>=lo)&(a[:,0]<hi)]] if len(q))
        d6=a[a[:,2]==2026]
        print('lead',k,'Brier',round(((a[:,0]-a[:,1])**2).mean(),3),'vs',round(base*(1-base),3),'|',s,'| this Dec said',round(d6[:,0].mean(),2),'got',round(d6[:,1].mean(),2))
    print()
    SH={8:.75,9:.6}
    for d,k,hs in TRIP:
        c=pred(d,k); fn2=lambda t:run(t,hs,2); fn4=lambda t:run(t,hs,4)
        a,n=P(c,k,ALL,fn2,SH.get(k,1)); b,_=P(c,k,ALL,fn4,SH.get(k,1)); past=[e for e in ALL if season(e)<2026]; now=[e for e in ALL if season(e)==2026]
        print(d,'lead',k,'cloud',cell(c).round(),'2h+',round(a,2),'4h+',round(b,2),'eff n',round(n),'| past winters only',round(P(c,k,past,fn2,SH.get(k,1))[0],2),'| this Dec only',round(P(c,k,now,fn2,SH.get(k,1))[0],2))
