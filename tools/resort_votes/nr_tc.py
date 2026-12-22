# TetonCam regrade: what each arm's visits would have seen, by TetonCam alone (per place, best hour of the stay)
import sys,json,os,subprocess,collections,datetime as dt,statistics as st
os.chdir('/tmp/claude-0/s/812067163339/scratchpad/nor');sys.path.insert(0,'.')
from odds import truth,pt
q=lambda s:json.loads(subprocess.run(['../q2.sh',s],capture_output=True,text=True).stdout)
A,B=sys.argv[1:3]
tier={x['stop_id']:x['tier'] for x in q("select stop_id,tier from solver_stop_inputs where trip_id='5e247891-d800-4d07-b5e0-8ad748ae2754'")}
cl={x['s'] for x in q("select stop_id s from solver_stop_settings where not coalesce(needs_peaks,true)")}
def load(n): return q(f"select r.start_date s, d.replay_date dt, d.visits v from replay_run_days d join replay_runs r on r.id=d.run_id where r.config->>'name'='{n}' and r.status='done'")
def grade(rows,key):
    W=collections.defaultdict(lambda:collections.defaultdict(set));days=collections.defaultdict(dict)
    for r in rows:
        W[r['s']]
        days[(r['s'],r['dt'])]=[(v['name'],v['start'][:16]) for v in r['v'] or []]
        for v in r['v'] or []:
            t=tier.get(v['stop_id']); a,b=(dt.datetime.fromisoformat(v[k].replace('Z','+00:00')) for k in ('start','end'))
            h=a.replace(minute=0,second=0); out=False
            while h<=b:
                x=truth.get(h)
                if x and x[key]==0: out=True
                h+=dt.timedelta(hours=1)
            if out and v['stop_id'] not in cl: W[r['s']][t].add(v['name'])
    return W,days
ra,rb=load(A),load(B)
for key in ('tcf','old','now'):
    wa,da=grade(ra,key);wb,db=grade(rb,key);wk=sorted(set(wa)&set(wb))
    print(key,'weeks',len(wk),end=' | ')
    for nm,ts in (('GOD',('GOD',)),('S',('S',)),('GOD+S',('GOD','S')),('all',('GOD','S','A','B','C'))):
        a=[sum(len(wa[w][t]) for t in ts) for w in wk]; b=[sum(len(wb[w][t]) for t in ts) for w in wk]; d=[y-x for x,y in zip(a,b)]
        print(f"{nm} {st.mean(a):.2f}->{st.mean(b):.2f} ({st.mean(d):+.2f} +/- {st.stdev(d)/len(d)**.5:.2f}, {sum(x>0 for x in d)} better {sum(x<0 for x in d)} worse)",end=' | ')
    print()
k=set(da)&set(db); print('nights with a different plan',sum(da[x]!=db[x] for x in k),'of',len(k))
