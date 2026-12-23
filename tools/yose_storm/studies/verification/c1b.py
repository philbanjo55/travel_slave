from c1 import *
import statistics as st
day=dt.timedelta(1)
days=sorted(V)
print('valley record', days[0], days[-1], 'n days', len(days)); print('hetch', min(H), max(H), len(H))
# coverage by winter month from 2019
cov=collections.Counter(); 
for d in days:
    if d.year>=2020: cov[(d.year,d.month)]+=1
print('valley days with any row per month 2020+:', sorted(cov.items()))
# S_FLAG history
sf=collections.Counter()
for d in days:
    for k,f in VF[d].items(): sf[(d.year,f[2])]+=1
print('source flags by year (2018+):', sorted((k,v) for k,v in sf.items() if k[0]>=2018))
# distribution of differences
dmin=[(V[d]['TMIN']-H[d]['TMIN'])/10 for d in days if 'TMIN' in V[d] and 'TMIN' in H.get(d,{})]
dmax=[(V[d]['TMAX']-H[d]['TMAX'])/10 for d in days if 'TMAX' in V[d] and 'TMAX' in H.get(d,{})]
dera=[V[d]['TMAX']/10-float(ERA[d]['tmax_c']) for d in days if 'TMAX' in V[d] and d in ERA and ERA[d]['tmax_c']]
def q(x): 
    x=sorted(x); n=len(x); return [round(x[int(p*(n-1))],1) for p in (0,0.001,0.01,0.05,0.5,0.95,0.99,0.999,1)]
print('VAL-HET tmin quantiles (min,.1%,1%,5%,50,95,99,99.9,max):',len(dmin),q(dmin))
print('VAL-HET tmax:',len(dmax),q(dmax))
print('VAL tmax - ERA tmax:',len(dera),q(dera))
print('valley TMIN all-time lowest 15:', sorted((V[d]['TMIN']/10,str(d)) for d in days if 'TMIN' in V[d])[:15])
print('valley SNWD top by month?')
# flag days
flags=[]
for d in days:
    v=V[d]; h=H.get(d,{}); e=ERA.get(d); why=[]
    if 'TMIN' in v and 'TMIN' in h and (v['TMIN']-h['TMIN'])/10<=-9: why.append('tmin %.1f vs het %.1f'%(v['TMIN']/10,h['TMIN']/10))
    if 'TMAX' in v and e and e['tmax_c'] and v['TMAX']/10-float(e['tmax_c'])<=-9: why.append('tmax %.1f vs era %.1f'%(v['TMAX']/10,float(e['tmax_c'])))
    if 'TMAX' in v and 'TMAX' in h and (v['TMAX']-h['TMAX'])/10<=-10: why.append('tmax %.1f vs het %.1f'%(v['TMAX']/10,h['TMAX']/10))
    if v.get('SNOW',0)>=76 and e and e['tmax_c'] and float(e['tmax_c'])>=8 and h.get('SNOW',0)==0: why.append('snow %.1f in, era tmax %s, het snow 0'%(v['SNOW']/25.4,e['tmax_c']))
    if v.get('SNWD',0)>=254 and 'SNWD' in h and h['SNWD']<=25 and 'SNWD' in H.get(d-day,{}) : why.append('snwd %.0f in vs het %.0f'%(v['SNWD']/25.4,h['SNWD']/25.4))
    if why: flags.append((d,why))
print(len(flags),'flagged days')
# group into stretches
grp=[]
for d,w in flags:
    if grp and (d-grp[-1][-1][0]).days<=3: grp[-1].append((d,w))
    else: grp.append([(d,w)])
for g in grp:
    print(g[0][0],'..',g[-1][0],len(g),'days;', '; '.join(g[0][1])[:110], '||', '; '.join(g[-1][1])[:80] if len(g)>1 else '')
