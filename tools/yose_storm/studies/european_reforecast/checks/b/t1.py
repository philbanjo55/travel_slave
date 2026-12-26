import sys; from my import *
J=json.load(open('/tmp/claude-0/s/812067163339/scratchpad/ecr_study/results_main.json'))
for k in ('strong_trips','possible_trips'):
    print('=======',k)
    for t in J[k]:
        a,b=[D.fromisoformat(x) for x in t['stay'].split('..')]; fly=D.fromisoformat(t['fly'])
        mp=[str(a+i*day) for i in range((b-a).days+1) if prize(a+i*day)]
        print('\n##',t['decided'],t['count'],'fly',fly,'stay',t['stay'],'aimed',t['aimed'],'| study',t['out'],t['prize_days'],'cam',t['camera'],t['camera_days'],'infirst',t['in_first'],'openprize',t['park_open_prize'],'| MINE',mp, 'SAME' if mp==t['prize_days'] else 'DIFF')
        d=fly-3*day
        while d<=b+2*day:
            print(('F ' if d==fly else '> ' if a<=d<=b else '  ')+line(d)); d+=day
