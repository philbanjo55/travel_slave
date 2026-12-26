from lib import *
import pickle
R,W,G=pickle.load(open(E.S+'/cache/arrs.pkl','rb'))
raw=E.raw(); X={}
for (c,s,i) in sorted(raw):
    if c=='a': X[C.pd(i)]=raw[(c,s,i)]
ii=[i for i in X if i in R]
print('n',len(ii))
# step offset of water: corr of 6h ens-mean step series reforecast step k vs R5 step k+lag (first 12 steps)
p=np.array([X[i][0].mean(0) for i in ii]); r=np.array([np.nanmean(R[i][0],0) for i in ii])
for lag in (-2,-1,0,1,2):
    c=[np.corrcoef(p[:,k],r[:,k+lag])[0,1] for k in range(2,12)]
    print('water step lag',lag,np.round(np.mean(c),3))
print('share of runs with step-1 water exactly 0 in all members',np.mean([(X[i][0][:,0]==0).all() for i in ii]),'step2',np.mean([(X[i][0][:,1]==0).all() for i in ii]))
t=np.array([X[i][1].mean(0) for i in ii]); rt=np.array([np.nanmean(R[i][1],0) for i in ii])
print('T ens spread by idx',np.round(np.mean([X[i][1].std(0) for i in ii],0),2))
print('R5 has hour0 T?',np.isfinite(rt[:,0]).mean())
for lag in (-4,-2,-1,0,1,2,4):
    c=[]
    for k in range(1,4):
        a,b=t[:,k],rt[:,4*k+lag]; m=np.isfinite(b); c.append(np.corrcoef(a[m],b[m])[0,1])
    print('T lag h',lag*6,np.round(c,3))
# station day alignment
def st(S,d):
    x=S.get(d); return None if not x or 'PRCP' not in x else x['PRCP']/10
for nm,F in (('ecr',{i:X[i] for i in X if i>=E.FIRST}),('R5',R)):
  for sh in (-1,0,1):
    v=[(np.nansum(F[i][0][:,3:7],1).mean(),st(C.VAL,i+(1+sh)*day)) for i in F]; v=np.array([z for z in v if z[1] is not None])
    print(nm,'report day1 vs station shift',sh,np.round(np.corrcoef(v.T)[0,1],3),len(v))
for nm,d0,d1 in (('Jan 2008',D(2008,1,2),D(2008,1,9)),('Mar 2011',D(2011,3,17),D(2011,3,27)),('Feb 2019',D(2019,1,31),D(2019,2,12)),('Feb 2011',D(2011,2,23),D(2011,2,28)),('Jan 2008b',D(2008,1,31),D(2008,2,5)),('Dec 2008',D(2008,12,19),D(2008,12,28)),('Feb 2006',D(2006,2,25),D(2006,3,6)),('Feb2000',D(2000,2,19),D(2000,2,29))):
    print(nm); d=d0
    while d<=d1:
        i=d-day; f=round(float(X[i][0][:,3:7].sum(1).mean()),1) if i in X else None
        print('  ',d,'fc day1 mm',f,'| valley PRCP',st(C.VAL,d),'snow',C.snow1(C.VAL,d) and round(C.snow1(C.VAL,d),1),'| HH',st(C.HET,d),C.snow1(C.HET,d) and round(C.snow1(C.HET,d),1),'| era',C.ERA.get(d) and tuple(round(z,1) for z in C.ERA[d]),'cam',C.CAM.get(d),'prize',P.get(d),'closed',E.closed(d)); d+=day
