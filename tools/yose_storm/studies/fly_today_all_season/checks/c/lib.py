import sys,json,collections,random,csv
sys.dont_write_bytecode=True
S='/tmp/claude-0/s/812067163339/scratchpad'; sys.path.insert(0,S+'/ecr_study')
import ecrlib as E
from ecrlib import C,ab,AR,day,D,P
SC=json.load(open(E.S+'/results_scale.json'))['main']; E.make(E.fc(),SC['odd'][0]); [E.stored(s) for s in ('reforecast','gefs11','gefs','ecmwf')]
CL=[(D.fromisoformat(r['from']),D.fromisoformat(r['to'])) for r in csv.DictReader(open(S+'/lateall_c/cf.csv')) if any(k in r['what'] for k in('WHOLE','whole','VALLEY','DE FACTO'))]
cl=lambda d:any(a<=d<=b for a,b in CL)
def trip(i,L,s,A,late,src):
    o=AR.grade(i,L,A)
    if o[0] is None or o[1] is None: return None
    out,out2,inb,ns,ad,pw,st=o
    t=E.conv(AR.Trip('h',i,L,i+L*day,A,A+1,out,out2,inb,ns,ad,pw,st,L+1-A,C.wyear(i+L*day),s,0)); pz=list(E.prize_days(t)); sd=E.stay_days(t)
    return dict(i=i,s=s,late=late,L=L,src=src,w=t['wy'],out=t['out'],n=t['nights'],inb=inb,shut0=cl(i),paper=t['out']=='prize',win=t['out']=='prize' and any(not cl(d) for d in pz) and not cl(i),cam=E.camera(t),pz=[str(d) for d in pz],last=sd[-1])
def cands(ss):
    on,la={},{}
    for s in ss:
        for i in AR.RUNS[s].inits:
            b=E.best_ok(s,i)
            if b and b['share']+1e-9>=.6 and (i not in on or b['share']>on[i][0]): on[i]=(b['share'],b['L'],s)
            q=E.best([r for r in E.rows(s,i) if r['sf']==1])
            if q and q['share']+1e-9>=.6 and (i not in la or q['share']>la[i][0]): la[i]=(q['share'],q['L'],s)
    T=[]
    for i in sorted(set(on)|set(la)):
        for d,late in((on,False),(la,True)):
            if i in d:
                x=trip(i,d[i][1],d[i][0],0 if late else 1,late,d[i][2])
                if x: T.append(x)
    return T
def dt(w,md): return D(w-1 if md[0]>=9 else w,*md)
st=lambda t:t['s']+1e-9>=.9
def pick(T,w,ls,lp,pc=(1,5),end=(2,28)):
    for t in T:                       # on-time before late on the same morning
        if t['w']!=w or t['shut0'] or t['i']>dt(w,end): continue
        cut=(9,1) if (st(t) and not t['late']) else pc if not t['late'] else ls if st(t) else lp
        if t['i']>=dt(w,cut): return t
mar={}
for w in range(2000,2027):
    days=[D(w,3,3)+k*day for k in range(5)]; mar[w]=(ab.outcome(D(w,3,3),5)=='prize',ab.outcome(D(w,3,3),5)=='prize' and any(P.get(d) and not cl(d) for d in days))
def camwin(t): return t['win'] if t['cam'] is None or t['cam'] not in('yes','no') else (t['cam']=='yes' and not t['shut0'] and (t['win'] or not t['paper']))
def sc(t,w,k): return (mar[w][0] if k=='paper' else mar[w][1]) if t is None else (camwin(t) if k=='cam' else t[k])
POL={'P0 now':((2,15),(2,15)),'P1 strong late 5 Jan':((1,5),(2,15)),'P2 both late 5 Jan':((1,5),(1,5)),'P1 from 1 Nov':((9,1),(2,15)),'P2 from 1 Nov':((9,1),(9,1)),'no late at all':((6,1),(6,1))}
f=lambda t:'none' if t is None else f"{t['i']} {'LATE' if t['late'] else 'ontime'} {t['s']:.2f} {t['src']} {'WIN' if t['win'] else 'paper' if t['paper'] else t['out']} cam:{t['cam']} inb:{t['inb']}"
