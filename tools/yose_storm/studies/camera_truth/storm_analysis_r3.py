import csv,collections,datetime as dt,json
D=dt.date.fromisoformat
R={r['date']:r for r in csv.DictReader(open('merged_all_r3.csv'))}
SD=list(csv.DictReader(open('storm_days.csv'))); ST=list(csv.DictReader(open('storms.csv')))
byst=collections.defaultdict(list)
for r in SD: byst[r['storm']].append(r['date'])
T=list(csv.DictReader(open('trips.csv')))
def covered(day, rules):
    return any(t['rule'] in rules and D(t['first_day'])<=D(day)<=D(t['last_day']) for t in T)
rows=[]
for s in ST:
    ds=sorted(byst.get(s['storm'],[]))
    lab=[(d,R[d]['prize'],R[d]['usable']) for d in ds if d in R]
    ys=[d for d,p,u in lab if p=='yes']; ns=[d for d,p,u in lab if p=='near']
    seen=[d for d,p,u in lab if u in('yes','late')]
    tot=max(float(s['valley_in'] or 0), float(s['hetch_in'] or 0))
    rows.append(dict(sid=s['storm'],winter=int(s['winter']),first=s['first_snow_report'],last=s['last_snow_report'],n=len(ds),seen=len(seen),yes=ys,near=ns,tot=tot,valley=float(s['valley_in'] or 0),
        a0=any(covered(d,{'A0_live'}) for d in ys), b=any(covered(d,{'B'}) for d in ys), r5=any(covered(d,{'A0_R5','B_R5'}) for d in ys), r5s=any(covered(d,{'A0_R5'}) for d in ys)))
have=[r for r in rows if r['seen']>0]; wy=[r for r in have if r['yes']]
print('storms',len(rows),'| with a usable valley morning',len(have),'| with a camera-yes morning',len(wy),'| near only',sum(1 for r in have if not r['yes'] and r['near']),'| neither',sum(1 for r in have if not r['yes'] and not r['near']))
def size(t): return 'a 1-3 in' if t<3 else 'b 3-6 in' if t<6 else 'c 6-12 in' if t<12 else 'd 12 in+'
c=collections.defaultdict(lambda:[0,0])
for r in have: c[size(r['tot'])][0]+=1; c[size(r['tot'])][1]+=bool(r['yes'])
print('by size (larger station total):',{k:f"{v[1]} of {v[0]}" for k,v in sorted(c.items())})
c=collections.defaultdict(lambda:[0,0])
for r in have: c[size(r['valley'])][0]+=1; c[size(r['valley'])][1]+=bool(r['yes'])
print('by valley-station total:',{k:f"{v[1]} of {v[0]}" for k,v in sorted(c.items())})
cw=collections.defaultdict(lambda:[0,0])
for r in have: cw[r['winter']][0]+=1; cw[r['winter']][1]+=bool(r['yes'])
print('per winter shot-storms / storms seen:',' '.join(f"{k}:{v[1]}/{v[0]}" for k,v in sorted(cw.items())))
print('mean shot-storms a winter:',round(sum(v[1] for v in cw.values())/len(cw),1))
era=[r for r in wy if 2017<=r['winter']<=2026]
print('winters 2017-2026: shot-storms',len(era),'| inside a strong-rule stay',sum(r['a0'] for r in era),'| inside a 6-in-10 stay',sum(r['b'] for r in era))
for r in era: print('   ',r['sid'],r['first'],'to',r['last'],f"{r['tot']:.0f} in",'yes:',','.join(d[5:] for d in r['yes']),'| strong' if r['a0'] else ('| 6-in-10' if r['b'] else '| NOT flown'))
era2=[r for r in wy if 2009<=r['winter']<=2019]
print('winters 2009-2019: shot-storms',len(era2),'| inside any R5 stay',sum(r['r5'] for r in era2),'| inside a 5-of-5 stay',sum(r['r5s'] for r in era2))
ym=[d for d,r in R.items() if r['prize']=='yes']
print('camera-yes mornings in all 730 days:',len(ym),'| unanimous:',sum(1 for d in ym if R[d]['yes_votes']=='3'))
# trips, all rules
for rule in ('A0_live','B','A0_R5','B_R5'):
    k=[0,0,0]
    for t in T:
        if t['rule']!=rule: continue
        a,b=D(t['first_day']),D(t['last_day']); ds=[(a+dt.timedelta(i)).isoformat() for i in range((b-a).days+1)]
        ps=[R[d]['prize'] for d in ds if d in R]
        k[0]+=1; k[1]+='yes' in ps; k[2]+=t['outcome']=='prize'
    print(rule,'trips',k[0],'with a camera-yes morning',k[1],'| test said prize',k[2])
json.dump(rows,open('storm_table_r3.json','w'))
