import sys,json; sys.dont_write_bytecode=True
S='/tmp/claude-0/s/812067163339/scratchpad/ecr_study'; sys.path.insert(0,S)
import ecrlib as E
SC=json.load(open(S+'/results_scale.json'))['main']; run=E.make(E.fc(),SC['odd'][0]); N='ecr'
el=[(i,r['L'],r['share']) for i in run.inits for r in [E.best_ok(N,i)] if r]
ms=[x for x in el if x[2]+1e-9<.6]; tr=E.once(ms)
out=[dict(decided=str(t['i']),L=t['L'],share=t['share'],fly=str(E.fly(t)),aimed=str(t['X']),a=str(E.stay_days(t)[0]),b=str(E.stay_days(t)[-1]),out=t['out'],prize=[str(d) for d in E.prize_days(t)],cam=E.camera(t),inf=t['inf']) for t in tr]
json.dump(out,open('nocall.json','w')); print(len(out),sum(t['out']=='prize' for t in out))
