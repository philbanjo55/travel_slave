import sys, csv, gzip, glob, collections, datetime as dt
D=dt.date; day=dt.timedelta(days=1)
F=collections.defaultdict(dict)
for f in sorted(glob.glob('tools/yose_storm/reforecast/*.csv.gz')):
    for r in csv.DictReader(gzip.open(f,'rt')):
        if r['member']!='c00' or int(r['hour'])>48: continue
        d=F[r['init']].setdefault(int(r['hour']),[None,None,None]); 
        if r['kind']=='p': d[0]=float(r['near']); d[2]=float(r['mean4'])
        else: d[1]=float(r['near'])-273.15
S={}
for r in csv.reader(open('../ysnow/y.csv')):
    if r[0]=='ID' or not('19991001'<=r[1]<='20200430'): continue
    S.setdefault(D(int(r[1][:4]),int(r[1][4:6]),int(r[1][6:])),{})[r[2]]=int(r[3])
rows=[]
for init,m in F.items():
    I=D(int(init[:4]),int(init[4:6]),int(init[6:])); X=I+day
    x=S.get(X)
    if not x or 'PRCP' not in x or 'SNOW' not in x: continue
    hs=[24,30,36,42]
    if any(h not in m or None in m[h] for h in hs): continue
    p=sum(m[h][0] for h in hs); p4=sum(m[h][2] for h in hs)
    tw=sum(m[h][0]*m[h][1] for h in hs)/p if p>0 else sum(m[h][1] for h in hs)/4
    tmin=min(m[h][1] for h in hs)
    rows.append((p,p4,tw,tmin,x['PRCP']/10,x['SNOW'],x.get('TMAX'),x.get('TMIN')))
print(len(rows))
wet=[r for r in rows if r[4]>=5]
print('wet station days',len(wet),'with snow >= 0.5 in',sum(r[5]>=13 for r in wet))
for lo,hi in ((-20,-6),(-6,-4),(-4,-3),(-3,-2),(-2,-1),(-1,0),(0,1),(1,2),(2,3),(3,4),(4,6),(6,20)):
    b=[r for r in wet if lo<=r[2]<hi]
    if b: print(f'T850 {lo:>3}..{hi:<3} n {len(b):3d}  snow day {sum(r[5]>=13 for r in b)/len(b):.2f}  mean snow in per in water {sum(r[5] for r in b)/max(1,sum(r[4] for r in b)):.2f}  3in+ {sum(r[5]>=76 for r in b)}')
# precip bias
import statistics as st
b=[r for r in rows if r[4]>=5 or r[0]>=5]
print('fc near mean',st.mean(r[0] for r in b),'mean4',st.mean(r[1] for r in b),'station',st.mean(r[4] for r in b))
# correlation
def corr(a,b):
    ma,mb=st.mean(a),st.mean(b); return sum((x-ma)*(y-mb) for x,y in zip(a,b))/((sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))**.5)
print('corr near',corr([r[0] for r in rows],[r[4] for r in rows]),'mean4',corr([r[1] for r in rows],[r[4] for r in rows]))
