import sys; sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/bl_wt/tools/yose_storm')
import arrive as A
A.runs(); day=A.day
for g,s in A.GROUPS:
    print('==',g, A.winters(s), [(x,min(A.RUNS[x].inits),max(A.RUNS[x].inits),len(A.RUNS[x].inits)) for x in s])
    for t in sorted(A.get(g,s,A.B),key=lambda t:t['i']):
        print(t['wy'],'S' if t['share']>=.9-1e-9 else 'P',round(t['share'],2),'dec',t['i'],'fly',t['i']+t['A']*day,'aim',t['X'],'end',t['i']+t['A']*day+t['nights']*day,t['out'],t['nights'],t['src'],'inf' if t['inf'] else '-')
