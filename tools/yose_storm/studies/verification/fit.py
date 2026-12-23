import sys, random, statistics
from mylib import *
def med2(F):
    """per init: median over versions of unscaled (report1 + report2) snow"""
    out={}
    for i,mem in F.items():
        v=[]
        for P,T in mem.values():
            a=daysnow(P,T,1) or 0.0; b=daysnow(P,T,2) or 0.0
            v.append(a+b)
        v.sort(); out[i]=v[len(v)//2]
    return out
def fit(M,tr,inits,need=2.99):
    ii=[i for i in inits if tr.storm(i+2*day) is not None]
    obs=sum(tr.storm(i+2*day) for i in ii) if need==2.99 else sum((tr.two(i+2*day) or 0)>=need for i in ii)
    vals=sorted((M[i] for i in ii), reverse=True)
    # count(scale)=#{M*scale>=need}; the fit = boundary between count<=obs and count>obs = need / (obs+1)-th largest median
    if obs>=len(vals): return None,obs,len(ii)
    return (need/vals[obs] if vals[obs]>0 else None), obs, len(ii)
if __name__=='__main__':
    for src in ('reforecast','gefs11','gefs','ecmwf'):
        F=forecasts(src); M=med2(F)
        for drop in (False,True):
            tr=Truth(drop); inits=sorted(i for i in F if usable(i,tr.end))
            s,obs,n=fit(M,tr,inits)
            # neighbours: the scale if obs were one more / one fewer
            ii=[i for i in inits if tr.storm(i+2*day) is not None]
            vals=sorted((M[i] for i in ii), reverse=True)
            print(f'{src:10} bad rows {"dropped" if drop else "kept   "}: scale {s:.3f}  ({obs} storm days of {n}; start days {len(inits)})   scale if obs-2..obs+2:', ' '.join('%.3f'%(2.99/vals[obs+k]) for k in (-2,-1,0,1,2)))
