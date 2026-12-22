import json,subprocess
from concurrent.futures import ThreadPoolExecutor
src=json.load(open('b1'))[0]['d'];T='5e247891-d800-4d07-b5e0-8ad748ae2754';LEAD=1019767061
def q(s,f='/dev/stdin'):
    return subprocess.run(['curl','-s','-m','110','-X','POST','https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query','-H','Content-Type: application/json','--data','@-'],input=json.dumps({'query':s}),capture_output=True,text=True).stdout
days=json.loads(q(f"select distinct d.id, d.replay_date from replay_days d join bench_weeks w on w.trip_id=d.trip_id and w.set_name='winter' and d.replay_date between w.start_date and w.start_date+6 where d.trip_id='{T}' and not exists (select 1 from replay_builds b where b.replay_day_id=d.id and b.kind='earlyf' and b.lead={LEAD}) order by 2"))
print('days',len(days))
s=src.replace('public.replay_build(','pg_temp.zz_nr(',1); a="and o.cams >= 2"; assert s.count(a)==1; s=s.replace(a,a+' and v_vfit').rstrip().rstrip(';')+';\n'
def go(ch):
    ids=','.join(str(x['id']) for x in ch)
    return q(s+f"select count(pg_temp.zz_nr(i,'earlyf',{LEAD},null)) n from unnest(array[{ids}]::bigint[]) i;")
ch=[days[i:i+8] for i in range(0,len(days),8)]
with ThreadPoolExecutor(3) as ex: r=list(ex.map(go,ch))
print([x[:160] for x in r])
