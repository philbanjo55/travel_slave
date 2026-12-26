from lib import *
import pickle,random
S9,ps,S6,nc,md,lo=pickle.load(open('trips.pkl','rb')); run=E.make(E.fc(),SC)
idx=collections.defaultdict(lambda:collections.defaultdict(list))
for i in run.inits:
    for L in range(3,9):
        t=E.hypo(i,L)
        if t: idx[C.wyear(i)][(i.month,L)].append(t['out']=='prize')
W=sorted(idx); rng=random.Random(3)
def go(tr,w):
    a=[t['out']=='prize' for y in w for t in tr if t['wy']==y]; 
    pool=collections.defaultdict(lambda:[0,0])
    for y in w:
        for k,v in idx[y].items(): pool[k][0]+=sum(v); pool[k][1]+=len(v)
    b=[pool[(t['i'].month,t['L'])] for y in w for t in tr if t['wy']==y]; b=[x[0]/x[1] for x in b if x[1]]
    return np.mean(a)-np.mean(b)
for nm,tr in (('no call',nc),('0-2',lo),('3-5',md)):
    d=[go(tr,[rng.choice(W) for _ in W]) for _ in range(1500)]; print(nm,'minus matched random',round(go(tr,W),3),np.round(np.quantile(d,(.05,.95)),3))
print('no-call share==0',sum(t['share']<.05 for t in lo),len(lo), 'prize',sum(t['out']=='prize' for t in lo if t['share']<.05))
print('prize given 1-2 of 10',sum(t['out']=='prize' for t in lo if t['share']>=.05),sum(t['share']>=.05 for t in lo))
