#!/bin/bash
# usage: runlog.sh <start iso> <end iso> : compact webcam-archive worker / request log
D=$(dirname "$0")
"$D/logq.sh" "select timestamp, source, event_message, log_attributes['execution_id'] ex, log_attributes['event_type'] et, log_attributes['reason'] reason, log_attributes['cpu_time_used'] cpu, log_attributes['memory_used.total'] mem, log_attributes['response.status_code'] st, log_attributes['response.headers.x_envoy_upstream_service_time'] ms, log_attributes['request.headers.user_agent'] ua, log_attributes['response.headers.x_sb_edge_region'] rg, log_attributes['execution_time_ms'] etm from logs where source in ('function_logs','function_edge_logs') and (event_message ilike '%webcam-archive%' or log_attributes['function_id'] = 'b8f2503b-a100-4655-8511-b2ad1c1238ec') order by timestamp limit 300" "$1" "$2" | python3 -I -c "
import json,sys
d=json.load(sys.stdin); r=d.get('result') if isinstance(d,dict) else d
if not isinstance(r,list): print(d); sys.exit()
for x in r:
    if x['source']=='function_edge_logs': print(x['timestamp'][11:23],'REQ ',x['st'],'ms',x['ms'],'etm',x['etm'],'ua',(x['ua'] or '')[:22])
    else: print(x['timestamp'][11:23],'WRK ',x['ex'][:8],x['et'],x['reason'],'cpu',x['cpu'],'mem',x['mem'],'|',x['event_message'][:110].replace(chr(10),' '))
"
