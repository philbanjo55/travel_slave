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
