from base import *
import json
AR.runs()
out = {}
for name, r in (('strong38', (0.9,(3,8),'last',5.0,0.5)), ('A0', AR.A0), ('B', AR.B)):
    tr = sorted(AR.get('big', AR.BIG, r), key=lambda t: t['i'])
    print('==', name, len(tr), sum(t['out']=='prize' for t in tr))
    for t in tr:
        run = AR.RUNS[t['src']]
        r_ = ab.share(run, t['i'], t['L'], dict(ab.BASE, trip=2 if t['L']+1<=9 else 1))
        print(' ', t['src'], t['i'], 'L', t['L'], 'X', t['X'], 'share %.3f'%t['share'], 'count', round(r_[0]*r_[1]), '/', r_[1], t['out'], 'nights', t['nights'], 'wy', t['wy'])
    out[name] = [dict(src=t['src'], i=str(t['i']), X=str(t['X']), L=t['L'], share=t['share'], out=t['out'], wy=t['wy'], nights=t['nights']) for t in tr]
for name, r in (('strong38', (0.9,(3,8),'last',5.0,0.5)), ('B', AR.B)):
    tr = sorted(AR.get('R5', ('reforecast',), r), key=lambda t: t['i'])
    print('== R5', name, len(tr), sum(t['out']=='prize' for t in tr))
    for t in tr: print(' ', t['i'], 'L', t['L'], 'X', t['X'], 'share %.2f'%t['share'], t['out'], 'wy', t['wy'])
    out['R5_'+name] = [dict(src=t['src'], i=str(t['i']), X=str(t['X']), L=t['L'], share=t['share'], out=t['out'], wy=t['wy'], nights=t['nights']) for t in tr]
json.dump(out, open('t1.json','w'), indent=1)
