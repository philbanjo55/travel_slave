"""trip-free: the 6/12/18 UTC departure of 850 hPa temperature from the straight line between two 00 UTC values, water-weighted; and what a 24-hourly temperature costs"""
import numpy as np,pickle
import s1_explore_lib as X
from s1_explore_lib import C,R,W,G,E
odd=lambda i:C.wyear(i)%2==1
def off(F,sel,lim=276.15):
    o={6:[],12:[],18:[]}
    for i,(P,T) in F.items():
        if not sel(i): continue
        for n in range(1,9):
            a,b=T[:,4*n],T[:,4*n+4]
            for j in (1,2,3):
                lin=a+(b-a)*j/4; d=T[:,4*n+j]-lin; p=P[:,4*n+j]      # water of the 6 h STARTING there (chase pairs p ending at h with T at h: see below)
                p=P[:,4*n+j-1]                                      # the project's pairing: water of the 6 h ending at h, T at h
                k=~np.isnan(d)&(p>0.5)&(lin<lim+2)
                o[6*j]+=list(zip(d[k],p[k]))
    return {h:(round(float(np.average([x[0] for x in v],weights=[x[1] for x in v])),2) if v else None,len(v)) for h,v in o.items()}
for nm,F in (('R5',R),('WB2 European',W),('GEFS11',G)):
    print(nm,'all winters',off(F,lambda i:True),'| odd',off(F,odd),'| even',off(F,lambda i:not odd(i)))
# snow per report with full temperatures against snow with 24-hourly temperatures (line, line + offsets)
def snow(P,T):
    rt=np.vectorize(C.ratio)(np.nan_to_num(T,nan=300)-273.15); return np.stack([sum(P[:,4*n+j-1]/25.4*rt[:,4*n+j] for j in range(4)) for n in range(1,10)],1)
def line(T,o):
    U=T.copy()
    for n in range(0,10):
        for j in (1,2,3): U[:,4*n+j]=T[:,4*n]+(T[:,4*n+4]-T[:,4*n])*j/4+o[j-1]
    return U
o=off(R,odd); oo=[o[6][0],o[12][0],o[18][0]]
a=[];b=[];c=[]
for i in R:
    if odd(i): continue
    P,T=R[i]; P=np.nan_to_num(P); a.append(snow(P,T)); b.append(snow(P,line(T,[0,0,0]))); c.append(snow(P,line(T,oo)))
a,b,c=map(np.concatenate,(a,b,c))
print('R5 even winters, snow a report (in, unscaled): full',a.mean().round(3),'line only',b.mean().round(3),'corr',np.corrcoef(a.ravel(),b.ravel())[0,1].round(3),'| line+offsets',c.mean().round(3),'corr',np.corrcoef(a.ravel(),c.ravel())[0,1].round(3))
s3=lambda x:x[:,2:]+x[:,1:-1]+x[:,:-2]
for t in (5,): print('3-report total*0.74>=5: full',(s3(a)*.74>=t).mean().round(4),'line',(s3(b)*.74>=t).mean().round(4),'line+off',(s3(c)*.74>=t).mean().round(4),'agree both',((s3(a)*.74>=t)&(s3(c)*.74>=t)).mean().round(4))
