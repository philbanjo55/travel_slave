# own reading of a morning, vectorised, from the parsed raw arrays only (no chase/ab forecast code)
from lib import *
raw=E.raw(); X={}
for (c,s,i) in sorted(raw):
    if c=='a': X[C.pd(i)]=raw[(c,s,i)]
kt=np.array([-2,-1,0,1,2,3,4,5.]); kr=np.array([7,5.5,5.3,3.7,1.5,1,.67,0])
def read(p,t,scale,off=E.OFF_R5):
    T=np.zeros((p.shape[0],41)); T[:,::4]=t-273.15
    for j in (1,2,3): T[:,j::4]=(t[:,:-1]*(1-j/4)+t[:,1:]*j/4)-273.15+off[j-1]
    s6=p/25.4*np.interp(T[:,1:],kt,kr)*scale           # water of step ending h x ratio at h
    sn=np.stack([s6[:,4*n-1:4*n+3].sum(1) for n in range(1,10)],1) # report day n=1..9
    am=np.stack([p[:,4*n+2] for n in range(0,10)],1); pm=np.stack([p[:,4*n+3] for n in range(0,10)],1)
    S=lambda n: sn[:,n-1] if n>=1 else 0
    hit={j:(am[:,j]<=2)&(pm[:,j]<=.3)&(S(j)+S(j-1)>=.1)&(S(j)+S(j-1)+S(j-2)>=5) for j in range(1,10)}
    w=[np.mean((sn[:,n]>=.1)|(pm[:,n]>1)) for n in range(0,9)]
    out=[]
    for L in range(3,9):
        k=(hit[L]|hit[L+1]).sum(); e=next((n for n in (L-1,L-2,L) if w[n]+1e-9>=.5),None); st=L if e is None else e
        if e is not None:
            while st>0 and w[st-1]+1e-9>=.5: st-=1
        out.append((L,int(k),st==2 and w[1]+1e-9<.5))
    return out
if __name__=='__main__':
    run=E.make(E.fc(),SC); bad=0; st=[]
    for i in run.inits:
        r=read(*X[i],SC)
        for L,k,ok in r:
            c=E.cell('ecr',i,L); bad+= c is None or c['k']!=k or c['ok']!=ok
            if ok and k>=9: st.append((str(i),L,k))
    print('cells differing from the study',bad,'of',len(run.inits)*6); print(st)
    pts=[(k,P.get(i+L*day),P.get(i+(L+1)*day)) for i in run.inits for L,k,ok in read(*X[i],SC)]
    for lo,hi in ((9,10),(6,8),(3,5),(1,2),(0,0)):
        v=[(a,b) for k,a,b in pts if lo<=k<=hi]; g=[bool(a or b) for a,b in v if a or b or (a is not None and b is not None)]; print(lo,hi,sum(g),len(g),round(np.mean(g),3))
