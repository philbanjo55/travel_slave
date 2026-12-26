import pickle,collections,datetime as dt,numpy as np
D={}
for y in range(2016,2023): D.update(pickle.load(open(f'cache/ecr_{y}.pkl','rb')))
runs=sorted({(s,i) for c,s,i in D}); by=collections.defaultdict(list)
for s,i in runs: by[i].append(s)
print(len(runs),'runs',len(by),'init days; versions per init',collections.Counter(len(v) for v in by.values()))
def wy(i): return int(i[:4])+(int(i[4:6])>=7)
def ndays(w): return (dt.date(w,3,31)-dt.date(w-1,11,1)).days+1
W=collections.Counter(wy(i) for i in by)
print('init days per winter',{w:f'{W[w]}/{ndays(w)}' for w in sorted(W)})
print('sets per winter',{w:sorted({s[:4] for i in by if wy(i)==w for s in by[i]}) for w in (1997,1999,2005,2010,2016,2019,2022)})
gap=[]
miss=collections.Counter()
a=dt.date(1998,11,1)
while a<dt.date(2016,4,1):
    if a.month in(11,12,1,2,3) and a.strftime('%Y%m%d') not in by: miss[a.strftime('%m%d')]+=1
    a+=dt.timedelta(1)
print('missing calendar days 1998-2016',dict(miss))
# basic climate by cell
for c in 'abc':
    P=np.array([D[c,s,i][0] for s,i in runs]);T=np.array([D[c,s,i][1] for s,i in runs])
    print(c,'mean mm/day by day',np.round(P.reshape(len(runs),10,10,4).sum(3).mean((0,1)),2),'T',np.round(T.mean((0,1))-273.15,2))
