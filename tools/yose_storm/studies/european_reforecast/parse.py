"""parse the 7 set files (read only) into pickles: DATA[cell][(set,init)] = (P[10,40], T[10,11])"""
import gzip,sys,pickle,os,datetime as dt,numpy as np
from concurrent.futures import ProcessPoolExecutor
SRC='/tmp/claude-0/s/812067163339/scratchpad/ecr_data/tools/yose_storm/ecrefc/out'
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'cache'); os.makedirs(OUT,exist_ok=True)
def one(y):
    D={}
    with gzip.open(f'{SRC}/set{y}.csv.gz','rt') as f:
        h=f.readline().strip(); assert h=='set,init,cell,member,kind,hour,value',h
        for r in f:
            s,i,c,m,k,hr,v=r.rstrip('\n').split(',')
            a=D.get((c,s,i))
            if a is None: a=D[(c,s,i)]=(np.full((10,40),np.nan),np.full((10,11),np.nan))
            hr=int(hr)
            if k=='p': a[0][int(m)-1,hr//6-1]=float(v)
            else: a[1][int(m)-1,hr//24]=float(v)
    pickle.dump(D,open(f'{OUT}/ecr_{y}.pkl','wb'),4)
    bad=sum(np.isnan(p).any() or np.isnan(t).any() for p,t in D.values())
    return y,len(D),bad
if __name__=='__main__':
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one,range(2016,2023)): print(r)
