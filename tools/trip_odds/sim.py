import json,collections,sys
import odds; from odds import *; import trip
C=json.load(open(D+'cams.json')); hv=collections.defaultdict(dict)
for x in C:
    b=[v for k,v in x['c'].items() if k not in('JHMR-SUMMIT','JHMR-RENDEZVOUS','TETONIA','JHMR-CODYBOWL','JHMR-TETONLIFT')]
    if len(b)>=2: hv[x['d']][x['h']]=int(sum(b)*2>len(b))
for d in list(TR):                       # this December: what you see from the valley floor
    if d>='2026-12-01':
        TR[d]={h:(v,9) for h,v in hv.get(d,{}).items()}
        if len(TR[d])<5: del TR[d]
truth=trip.truth; ALL=sorted(d for d in TR if d[5:7] in('12','01') and d>='2024-12-01' and d<'2026-12-26' and truth(d) is not None)
g2=lambda t:run(t,H,2); PC={}
def an(d,k,pool,sh):
    w,T=trip.analogs(pred(d,k),k,pool,sh); return (w+1e-9)/(w+1e-9).sum(),T
# lag-1 link between neighbouring days' surprises
res={}
for d in ALL:
    c=pred(d,4)
    if c is None: continue
    p=trip.P(c,4,[e for e in ALL if season(e)!=season(d)],g2)[0]; res[d]=((g2(truth(d))-p)/np.sqrt(p*(1-p)+.02),p,season(d),g2(truth(d)))
pr=[(res[d][0],res[(day(d)+dt.timedelta(1)).isoformat()][0]) for d in res if (day(d)+dt.timedelta(1)).isoformat() in res]
rho=np.corrcoef(np.array(pr).T)[0,1]; print('days',len(ALL),'link between days',round(rho,2),'this Dec 2h+ days',sum(res[d][3] for d in res if res[d][2]==2026),'said',round(sum(res[d][1] for d in res if res[d][2]==2026),1),'of',sum(res[d][2]==2026 for d in res))
from math import erf
Phi=np.vectorize(lambda z:.5*(1+erf(z/2**.5)))
SH={8:.75,9:.6}; N=20000; rng=np.random.default_rng(7)
def simulate(pool,tilt=0.,rho=max(0,rho)):
    out=np.zeros((N,len(TRIP),9)); z=rng.standard_normal(N)
    for i,(d,k,hs) in enumerate(TRIP):
        w,T=an(d,k,pool,SH.get(k,1)); s=T[:,[h-8 for h in hs]].sum(1)
        if tilt: w=w*np.exp(-tilt*(np.array([run(t,hs,2) for t in T]))); w/=w.sum()
        o=np.lexsort((rng.random(len(s)),s)); cw=np.cumsum(w[o])
        if i: z=rho*z+np.sqrt(1-rho**2)*rng.standard_normal(N)
        out[:,i]=T[o[np.minimum(np.searchsorted(cw,Phi(z)),len(o)-1)]]
    return out
def report(name,out):
    g=np.array([[run(out[n,i],hs,2) for i,(d,k,hs) in enumerate(TRIP)] for n in range(N)]); b=np.array([[run(out[n,i],hs,4) for i,(d,k,hs) in enumerate(TRIP)] for n in range(N)])
    c=g.sum(1); print('\n'+name); print(' each day 2h+',dict(zip([t[0][5:] for t in TRIP],g.mean(0).round(2)))); print(' each day 4h+',b.mean(0).round(2))
    print(' good days: 0',round((c==0).mean(),3),'1',round((c==1).mean(),3),'2',round((c==2).mean(),3),'3',round((c==3).mean(),3),'4+',round((c>=4).mean(),3),'mean',round(c.mean(),2),'| any 4h+ day',round((b.sum(1)>0).mean(),2))
    tu=out[:,1]; print(' Tue sunrise 8-9 out',round(((tu[:,0]==1)&(tu[:,1]==1)).mean(),2),'Tue 10&11 out',round(((tu[:,2]==1)&(tu[:,3]==1)).mean(),2),'Tue 8-11 all out',round((tu[:,:4].sum(1)==4).mean(),2),'Tue any 2h+',round(g[:,1].mean(),2),'| if Tue fails: another good day',round((c[g[:,1]==0]>0).mean(),2),'mean later',round(c[g[:,1]==0].mean(),2))
past=[e for e in ALL if season(e)<2026]
if __name__=='__main__':
    report('LIKE A NORMAL WINTER (two past winters)',simulate(past)); report('ALL DAYS, this December included',simulate(ALL))
    # like this December: tilt so its days would have come out as they did
    lo,hi=0,4
    d6=[d for d in res if res[d][2]==2026]; got=sum(res[d][3] for d in d6)
    for _ in range(30):
        m=(lo+hi)/2; e=sum(1/(1+np.exp(-(np.log(res[d][1]/(1-res[d][1]))-m))) for d in d6); lo,hi=(m,hi) if e>got else (lo,m)
    print('\ntilt for this December',round(m,2)); report('LIKE THIS DECEMBER',simulate(past,m))
