from my import *
J=json.load(open('/tmp/claude-0/s/812067163339/scratchpad/ecr_study/results_main.json'))
for k in ('strong_trips','possible_trips'):
    print(k)
    for t in J[k]:
        a,b=[D.fromisoformat(x) for x in t['stay'].split('..')]; X=D.fromisoformat(t['aimed'])
        pd=[D.fromisoformat(x) for x in t['prize_days']]
        when=['aimed' if 0<=(p-X).days<=1 else 'early' if p<X else 'EXTRA' for p in pd]
        labs=[(str(a+i*day)[5:],LAB[a+i*day]['prize']) if a+i*day in LAB else (str(a+i*day)[5:],'-') for i in range((b-a).days+1)]
        yes=[x for x,l in labs if l=='yes']; miss=[x for x,l in labs if l in('-','na')]
        print(t['decided'],'X',X,t['out'],[(str(p)[5:],w,'low',ERA[p]['low_cloud_9_15'],'mid',ERA[p]['mid_cloud_9_15'],'tot',ERA[p]['total_cloud_9_15'],'sun',ERA[p]['sun_share'],'two-rep V',f(sn(V,p)),f(sn(V,p-day)),'H',f(sn(H,p)),f(sn(H,p-day)),snow(p)[1]+snow(p-day)[1],'lab',LAB[p]['prize_votes'] if p in LAB else '-') for p,w in zip(pd,when)],'YES',yes,'nolab',miss)
