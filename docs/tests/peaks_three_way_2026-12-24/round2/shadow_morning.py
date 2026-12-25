# One morning of the quiet run (#62): reads the stored 14, 15, 16 UTC valley pictures with the new wording through the
# test function peaks-read-test, then runs T's after-sunrise rule inside a transaction that is rolled back.
# Nothing in the app or T changes. Usage: python3 shadow_morning.py 2026-12-25
import sys,json,urllib.request,collections,concurrent.futures as cf,os
U='https://ohshrzlvvxyovcjmdajc.supabase.co'; HERE=os.path.dirname(os.path.abspath(__file__)); T='5e247891-d800-4d07-b5e0-8ad748ae2754'
V=('GT-DORNANS','GT-EGVB','GT-GOLF','GT-KELLY','GT-LOSTCREEK','GT-MOOSE','GT-BERINGIA')
def post(u,d,t=100):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(d).encode(),headers={'content-type':'application/json','user-agent':'curl/8'}),timeout=t))
    except urllib.error.HTTPError as e: return {'err':e.read().decode()[:400]}
q=lambda s,t=60: post('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query',{'query':s},t)
day=sys.argv[1]; dry='--no-read' in sys.argv; f=f'{HERE}/shadow_{day}.json'
r=q(f"select id,camera_code c,captured_at::text h,storage_path p,hills_visible v,label_error e,coalesce(stale,false) stale from webcam_frames where captured_at in ('{day} 14:00+00','{day} 15:00+00','{day} 16:00+00') and camera_code in {V} order by captured_at,camera_code")
old=json.load(open(f)) if os.path.exists(f) else {}
use=[x for x in r if not x['stale'] and x['e'] is None and x['p']]
todo=[x for x in use if x['id'] not in old]
def go(b): return b,post(U+'/functions/v1/peaks-read-test',{'items':[x['p'] for x in b]})
if not dry:
    with cf.ThreadPoolExecutor(4) as ex:
        for b,o in ex.map(go,[todo[a:a+5] for a in range(0,len(todo),5)]):
            for x,y in zip(b,o.get('out') or [{'error':str(o)[:200]}]*len(b)):
                if y.get('peaks'): old[x['id']]=y
                else: print('NOT READ',x['c'],x['h'],y.get('error'))
    json.dump(old,open(f,'w'))
n=sum(x['id'] in old for x in use); print(f"PICTURES saved {len(r)}, usable {len(use)}, answered {n}", 'PASS' if use and n>=.9*len(use) else 'FAIL')
for h in sorted({x['h'] for x in use}):
    g=[x for x in use if x['h']==h]; print(h[11:13]+'Z','old',dict(collections.Counter('out' if x['v'] else 'hidden' for x in g)),'new',dict(collections.Counter(old.get(x['id'],{}).get('peaks') for x in g)))
rows=','.join(f"('{x['id']}'::uuid,'{old[x['id']]['peaks']}')" for x in use if x['id'] in old)
d=q(f"select id from replay_days where trip_id='{T}' and replay_date='{day}'")
if not d or not rows: print('T TRIAL skipped: no replay day or no readings',d); sys.exit()
mig=open(f'{HERE}/peaks_three_way.sql').read(); patch=mig[mig.index('do $mig$'):]; L=1019767701+81920
b=lambda n:f"create temp table zz on commit drop as select replay_build({d[0]['id']},'earlyf',{L},null::timestamptz) b; insert into r select '{n}', avg(100-u.h/2.5) from (select unnest(s.h) h from replay_scores_c s where s.build_id=(select b from zz)) u; drop table zz;"
s=f"begin; set local statement_timeout='50s'; set local lock_timeout='3s'; create temp table r(k text,o float8) on commit drop; create temp table webcam_frames on commit drop as select * from public.webcam_frames where captured_at between '{day} 12:00+00' and '{day} 18:00+00'; alter table pg_temp.webcam_frames add column peaks text;"+b('old')+patch+f"update pg_temp.webcam_frames f set peaks=v.p, hills_visible=case when v.p='cannot_judge' then null else v.p='out' end from (values {rows}) v(id,p) where v.id=f.id;"+b('new')+"select k,round(o::numeric)::int o from r; rollback;"
z=q(s,70); print('T TRIAL', z if isinstance(z,dict) else {x['k']:x['o'] for x in z}, 'PASS' if isinstance(z,list) and len(z)==2 and all(x['o'] is not None for x in z) else 'FAIL')
