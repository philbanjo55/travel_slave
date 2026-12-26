"""trip-free look at the new forecasts against R5, the 0.25-degree European set and the station (no trip outcome is read)"""
import sys,os,pickle,numpy as np,datetime as dt
S=os.path.dirname(os.path.abspath(__file__)); os.environ['ARRIVE_CACHE']=S+'/cache/arrive'; sys.dont_write_bytecode=True
sys.path.insert(0,S+'/proj/tools/yose_storm'); sys.argv=['x','x']
import chase as C
day=C.day
def arr(F,nm):
    out={}
    for i,mem in F.items():
        P=np.full((len(mem),40),np.nan);T=np.full((len(mem),41),np.nan)
        for k,(p,t) in enumerate(mem.values()):
            for h,v in p.items():
                if 6<=h<=240: P[k,h//6-1]=v
            for h in range(0,241,6):
                v=C.t_at(t,h)
                if v is not None: T[k,h//6]=v
        out[i]=(P,T)
    return out
f=S+'/cache/arrs.pkl'
if not os.path.exists(f):
    R=arr(C.load_fc('reforecast'),'r'); W=C.load_fc(S+'/proj/tools/yose_storm/wb2/out')
    for i,mem in C.load_fc(S+'/proj/tools/yose_storm/studies/european_2016/tfill').items():
        for k,(p,t) in mem.items():
            if i in W and k in W[i]: W[i][k][1].update(t)
    W=arr(W,'w'); G=arr(C.load_fc('gefs11'),'g'); pickle.dump((R,W,G),open(f,'wb'),4)
R,W,G=pickle.load(open(f,'rb'))
D={}
for y in range(2016,2023): D.update(pickle.load(open(S+f'/cache/ecr_{y}.pkl','rb')))
E={c:{} for c in 'abc'}
for (c,s,i) in sorted(D): E[c][C.pd(i)]=D[(c,s,i)]      # sorted by set: the newest set wins
odd=lambda i:C.wyear(i)%2==1
def cmp(X,nm,sel):
    ii=[i for i in E['a'] if i in X and sel(i)]
    print(f'--- vs {nm}: {len(ii)} same inits')
    for c in 'abc':
        dall=[];dwet=[];dw2=[]
        for n in range(1,10):
            a=np.array([E[c][i][1][:,n].mean()-np.nanmean(X[i][1][:,4*n]) for i in ii])
            # wet = both ensembles' mean water of the two 6-h steps around that hour is over 1 mm
            w=np.array([(E[c][i][0][:,4*n-1:4*n+1].sum(1).mean()>1) and (np.nansum(X[i][0][:,4*n-1:4*n+1],1).mean()>1) for i in ii])
            t=np.array([np.nanmean(X[i][1][:,4*n])-273.15 for i in ii])
            cold=w&(t<3)
            dall.append(np.nanmean(a)); dwet.append(np.nanmean(a[w])); dw2.append((np.nanmean(a[cold]),np.nanstd(a[cold]),int(cold.sum())))
        print(c,'T diff all',np.round(dall,2),'\n   wet',np.round(dwet,2),'\n   wet & cold(<3C)',' '.join(f'{x:.2f}({s:.1f},{n})' for x,s,n in dw2))
    for th,k,nm2 in ((.3,3,'10AM-4PM>0.3'),(1.0,3,'10AM-4PM>1'),(2.0,2,'4-10AM>2')):
        # local afternoon of day n = step ending 24n+24
        for c in 'abc':
            a=np.mean([(E[c][i][0].reshape(10,10,4)[:,1:9,k]>th).mean() for i in ii]); print(f'   {nm2} {c}: {a:.3f}',end='')
        b=np.nanmean([(X[i][0].reshape(-1,10,4)[:,1:9,k]>th).mean() for i in ii]); print(f'   {nm}: {b:.3f}')
    print('   mean mm/day', {c:round(float(np.mean([E[c][i][0][:,4:36].sum(1).mean()/8 for i in ii])),2) for c in 'abc'}, nm, round(float(np.nanmean([np.nansum(X[i][0][:,4:36],1).mean()/8 for i in ii])),2))
cmp(R,'R5',lambda i:True); cmp(W,'WB2 European 0.25',lambda i:True); cmp(G,'GEFS11',lambda i:True)
# 6-hourly offsets from the straight line between 00 UTC values
for X,nm in ((R,'R5'),):
    for lab,sel in (('all',False),('wet&cold',True)):
        o={6:[],12:[],18:[]}
        for i,(P,T) in X.items():
            for n in range(1,9):
                a,b=T[:,4*n],T[:,4*n+4]
                for j in (1,2,3):
                    lin=a+(b-a)*j/4; d=T[:,4*n+j]-lin
                    if sel: d=d[(P[:,4*n+j-1]+P[:,4*n+j]>2)&(T[:,4*n+j]<276.15)]
                    o[6*j]+=list(d[~np.isnan(d)])
        print(nm,lab,'T(h) minus line',{k:(round(float(np.mean(v)),2),round(float(np.std(v)),2),len(v)) for k,v in o.items()})
# station: 24 h water of report day 1 and 2 vs station PRCP
def st(i,n):
    x=C.VAL.get(i+n*day) or C.HET.get(i+n*day); return None if not x or 'PRCP' not in x else x['PRCP']/10
for n in (1,2):
    for c in 'abc':
        r=[(E[c][i][0][:,4*n-1:4*n+3].sum(1).mean(),st(i,n)) for i in E[c] if i.year>=1999 and i>=C.D(1999,11,1) and odd(i)]
        r=np.array([x for x in r if x[1] is not None]); print('odd winters report day',n,c,'corr',round(np.corrcoef(r.T)[0,1],3),'mean fc',r[:,0].mean().round(2),'station',r[:,1].mean().round(2),len(r))
    r=np.array([(np.nansum(R[i][0][:,4*n-1:4*n+3],1).mean(),st(i,n)) for i in R if odd(i) and st(i,n) is not None]); print('   R5 corr',round(np.corrcoef(r.T)[0,1],3),r.mean(0).round(2))
