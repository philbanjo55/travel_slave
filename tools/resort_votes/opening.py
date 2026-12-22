from odds import *
import statistics as st
P={2024:fit('now',2024),2025:fit('now',2025),2026:fit('now')}
def days(S,key,lo,hi,mn):
    D=collections.defaultdict(list)
    for h in S:
        l=h-dt.timedelta(hours=7)
        if lo<=l.hour<=hi and truth[h][key] is not None: D[l.date()].append(h)
    return {d:sorted(v) for d,v in D.items() if len(v)>=mn}
def rows(S,key,lo,hi,mn,ld,need):
    o=[]
    for d,hs in sorted(days(S,key,lo,hi,mn).items()):
        sea=d.year if d.month>=7 else d.year-1
        c=[pred(P[sea],h,ld) for h in hs]
        if None in c: continue
        n=sum(1-truth[h][key] for h in hs)
        o.append((d,sea,st.mean(c),max(c),int(n>=need),n))
    return o
lg=lambda p:math.log(min(.98,max(.02,p))/(1-min(.98,max(.02,p))))
def lfit(x,y,l2=.02):
    a=b=0.
    for _ in range(4000):
        ga=gb=0
        for u,v in zip(x,y):
            q=1/(1+math.exp(-(a+b*u)));ga+=q-v;gb+=(q-v)*u
        n=len(x);a-=.3*ga/n;b-=.3*(gb/n+l2*(b-1))
    return a,b
ap=lambda m,u:1/(1+math.exp(-(m[0]+m[1]*u)))
br=lambda p,y:sum((a-b)**2 for a,b in zip(p,y))/len(y)
def bands(p,y):
    r=[]
    for lo,hi in ((0,.2),(.2,.4),(.4,.6),(.6,.8),(.8,1.01)):
        z=[(a,b) for a,b in zip(p,y) if lo<=a<hi]
        r.append(f"{100*sum(a for a,_ in z)/len(z):.0f}%->{sum(b for _,b in z)}/{len(z)}" if z else '-')
    return '  '.join(r)
if __name__=='__main__':
  for nm,lo,hi,mn in (('whole day 9-16',9,16,6),('afternoon 12-16',12,16,4)):
    for need in (1,2):
      for ld in (1,3):
        R=rows(H,'tc',lo,hi,mn,ld,need);y=[r[4] for r in R]
        print(f'\n== {nm}, out >= {need} h, {ld} day(s) ahead: {len(R)} past days, opening on {sum(y)} ({100*sum(y)/len(y):.0f}%)')
        base=[st.mean([q[4] for q in R if q[1]!=r[1]]) for r in R]
        print('  typical-day guess Brier %.3f | T average as is %.3f'%(br(base,y),br([r[2] for r in R],y)))
        for fi,fn in ((2,'mean'),(3,'max')):
            M={s:lfit([lg(r[fi]) for r in R if r[1]!=s],[r[4] for r in R if r[1]!=s]) for s in (2024,2025)}
            p=[ap(M[r[1]],lg(r[fi])) for r in R]
            print(f'  new number from {fn}: Brier %.3f'%br(p,y),bands(p,y))
            mA=lfit([lg(r[fi]) for r in R],y)
            for key in ('tc','noRes'):
                Q=rows(N,key,lo,hi,mn,ld,need)
                if Q:
                    pq=[ap(mA,lg(r[fi])) for r in Q];yq=[r[4] for r in Q]
                    print(f'    this winter ({key}): {len(Q)} days, opened {sum(yq)}, said avg {100*st.mean(pq):.0f}pc, Brier {br(pq,yq):.3f} (typical {br([st.mean(y)]*len(yq),yq):.3f}, T avg {br([r[2] for r in Q],yq):.3f})',bands(pq,yq))
        # low-number days
        z=[r for r in R if r[2]<.4]; print(f'  days T averaged under 40%: {len(z)}, opened {sum(r[4] for r in z)}; under 20%: {sum(r[2]<.2 for r in R)}, opened {sum(r[4] for r in R if r[2]<.2)}')
