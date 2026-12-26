import sys, pickle, datetime as dt, json, collections, numpy as np
S='/tmp/claude-0/s/812067163339/scratchpad/bl_wt/tools/yose_storm'
sys.path.insert(0,S); import chase
day=dt.timedelta(days=1); MIN=2.99; EPS=1e-9
RAW=pickle.load(open('raw.pkl','rb'))
def pdate(k): return dt.date(k//10000,k//100%100,k%100)
XP=np.array([a for a,_ in chase.RATIO],float); YP=np.array([b for _,b in chase.RATIO],float)
OFF={0:0.0,6:-0.87,12:-0.76,18:0.06}
def runs(cell='a',off=OFF,tshift=0.0,newest=True,am=2.0,pm=0.3):
    best={}
    for (c,s,i) in RAW:
        if c==cell and (i not in best or s>best[i]): best[i]=s
    R={}
    for i,s in best.items():
        d=pdate(i)
        if d<dt.date(1999,11,1) or not chase.usable(d): continue
        P,T=RAW[(cell,s,i)]
        P=np.round(P.astype(float),2); T=np.round(T.astype(float),1)
        h=np.arange(6,241,6)                      # P[:,k] ends at h[k]
        t=np.array([np.interp(h,np.arange(0,241,24),T[m]) for m in range(10)])+np.array([off[x%24] for x in h])+tshift-273.15
        w=P/25.4*np.interp(t,XP,YP)
        ix=lambda H:H//6-1
        sn=np.zeros((10,11)); dry=np.zeros((10,11),bool); aft=np.zeros((10,11))
        for n in range(1,10):
            sn[:,n]=w[:,ix(24*n):ix(24*n)+4].sum(1)
            dry[:,n]=(P[:,ix(24*n+18)]<=am+EPS)&(P[:,ix(24*n+24)]<=pm+EPS)
        for n in range(0,10): aft[:,n]=P[:,ix(24*n+24)]
        R[d]=dict(sn=sn,dry=dry,aft=aft)
    return R
def fit(R,odd=True):
    I=[i for i in R if (chase.wyear(i)%2==1)==odd and chase.storm(i+2*day) is not None]
    obs=sum(chase.storm(i+2*day) for i in I)
    med=np.array([np.sort(R[i]['sn'][:,1]+R[i]['sn'][:,2])[5] for i in I])
    lo,hi=.2,2.5
    for _ in range(40):
        m=(lo+hi)/2
        if (med*m>=MIN).sum()>obs: hi=m
        else: lo=m
    return round((lo+hi)/2,3),obs,len(I)
def analyse(R,scale,need=5.0):
    """per start day: cnt[L] versions out of 10 calling 5in+ then dry on day L or L+1; wet[n] share"""
    A={}
    for i,r in R.items():
        sn,dry,aft=r['sn']*scale,r['dry'],r['aft']
        hit=np.zeros((10,11),bool)
        for j in range(1,10):
            a=sn[:,j]; b=sn[:,j-1]; c=sn[:,j-2] if j>1 else 0*a
            hit[:,j]=dry[:,j]&(a+b>=0.1)&(a+b+c>=need)
        cnt={L:int((hit[:,L]|hit[:,L+1]).sum()) for L in range(1,9)}
        wet=[float(((sn[:,n+1]>=0.1)|(aft[:,n]>1.0)).mean()) if n<=8 else None for n in range(0,9)]
        start={}
        for L in range(3,9):
            w=[n for n in range(0,L) if wet[n]>=0.5-EPS]
            if not w: start[L]=None; continue
            n=w[-1]
            while n-1>=0 and wet[n-1]>=0.5-EPS: n-=1
            start[L]=n
        A[i]=dict(cnt=cnt,wet=wet,start=start)
    return A
P=chase.payoff_strict
def grade(i,L,cap=3):
    """travel i+1; full days i+2..i+L+1, then to 3 more if no prize"""
    v=[P(i+k*day) for k in range(2,L+2)]
    for k in range(2,L+2):
        if P(i+k*day): return 1,i+k*day,i+(L+1)*day
    for e in range(1,cap+1):
        if P(i+(L+1+e)*day): return 1,i+(L+1+e)*day,i+(L+1+e)*day
    unk=[1 for k in range(2,L+2+cap) if P(i+k*day) is None]
    return (None if unk else 0),None,i+(L+1+cap)*day
def sim(A,share,lo=0,hold='stay',pick='first'):
    """walk the mornings; go when some target L 3-8 has cnt>=share*10, start day 2"""
    T=[]; free=None
    for i in sorted(A):
        if free and i<free: continue
        a=A[i]; Ls=[L for L in range(3,9) if a['cnt'][L]>=share*10-EPS and a['start'][L]==2]
        if not Ls: continue
        L=Ls[0] if pick=='first' else max(Ls,key=lambda L:a['cnt'][L])
        g,pd,last=grade(i,L)
        T.append(dict(i=i,L=L,cnt=a['cnt'][L],best=max(a['cnt'][l] for l in Ls),prize=g,pday=pd,last=last))
        free=(i+(L+1)*day) if hold=='aim' else last
    return T
def spells(A,under,hold='stay'):
    T=[]; free=None
    for i in sorted(A):
        if free and i<free: continue
        a=A[i]; Ls=[L for L in range(3,9) if a['start'][L]==2]
        if not Ls: continue
        m=max(a['cnt'][L] for L in Ls)
        if m>=under: continue
        L=[l for l in Ls if a['cnt'][l]==m][0]
        g,pd,last=grade(i,L); T.append(dict(i=i,L=L,cnt=m,prize=g,pday=pd,last=last)); free=last
    return T
def line(T):
    k=[t for t in T if t['prize'] is not None]
    return f"{len(T)} trips, {sum(t['prize'] for t in k)} prizes of {len(k)} graded"
if __name__=='__main__':
    R=runs(); sc,obs,n=fit(R); sc2=fit(R,False)
    print('mornings',len(R),min(R),max(R),'winters',round(len(R)/151,1),'scale odd',sc,obs,n,'even',sc2, 'chase none')
    print('mornings per winter',dict(sorted(collections.Counter(chase.wyear(i) for i in R).items())))
    A=analyse(R,sc); pickle.dump((R,A,sc),open('main2.pkl','wb'))
    for hold in('stay','aim'):
        for pick in('first','best'):
            s=sim(A,.9,hold=hold,pick=pick); p=sim(A,.6,hold=hold,pick=pick)
            print('\n##',hold,pick,'STRONG',line(s)); 
            if (hold,pick)==('stay','first'):
                for t in s: print('  ',t['i'],'L',t['L'],'cnt',t['cnt'],'best',t['best'],'prize',t['prize'],t['pday'],'last',t['last'])
                json.dump([{k:str(v) if isinstance(v,dt.date) else v for k,v in t.items()} for t in s],open('strong2.json','w'))
                json.dump([{k:str(v) if isinstance(v,dt.date) else v for k,v in t.items()} for t in p],open('all62.json','w'))
            b=[t for t in p if t['cnt']<9]; print('all at .6',line(p),'| band 6-8',line(b),'| 9+ in it',line([t for t in p if t['cnt']>=9]),'| band by best<9',line([t for t in p if t['best']<9]))
            if (hold,pick)==('stay','first'):
                for t in p: print('  ',t['i'],'L',t['L'],'cnt',t['cnt'],'best',t['best'],'prize',t['prize'],t['pday'],'last',t['last'])
    for u in(6,3): print('no-call spells under',u,line(spells(A,u)))
    # reliability
    def tgt(i,L):
        v=[P(i+L*day),P(i+(L+1)*day)]
        return 1 if any(x for x in v if x) else (None if None in v else 0)
    B=collections.defaultdict(list); storms=[]
    pts=[]
    for i in sorted(A):
        for L in range(3,9):
            c=A[i]['cnt'][L]; b='9-10' if c>=9 else '6-8' if c>=6 else '3-5' if c>=3 else '1-2' if c else '0'
            g=tgt(i,L); B[b].append((i,L,g)); pts.append((i+L*day,i,L,c,g))
    print('\nreliability, target-mornings (prize on target day or next)')
    for b in('9-10','6-8','3-5','1-2','0'):
        k=[g for _,_,g in B[b] if g is not None]; m={}
        print(f'  {b}: {len(B[b])} cells, graded {len(k)}, prize {sum(k)} = {100*sum(k)/max(1,len(k)):.0f}%; mornings {len({i for i,_,_ in B[b]})}')
    lev={'9-10':9,'6-8':6,'3-5':3}
    X=sorted({x[0] for x in pts if x[3]>=3}); ep=[]
    for x in X:
        if ep and (x-ep[-1][-1]).days<=2: ep[-1].append(x)
        else: ep.append([x])
    res=collections.defaultdict(list)
    for e in ep:
        q=[p for p in pts if p[0] in e and p[3]>=3]; m=max(p[3] for p in q); b='9-10' if m>=9 else '6-8' if m>=6 else '3-5'
        anyp=[P(d) for d in sorted(set(e)|{d+day for d in e})]
        f=min((p for p in q if p[3]>=lev[b]),key=lambda p:(p[1],p[2]))
        res[b].append((e[0],1 if any(x for x in anyp if x) else None if None in anyp else 0,f[4]))
    for b in lev:
        r=res[b]; a=[x[1] for x in r if x[1] is not None]; f=[x[2] for x in r if x[2] is not None]
        print(f'  storms {b}: {len(r)}; any prize in target days {sum(a)} of {len(a)}; first morning in band {sum(f)} of {len(f)}')
