import json,random
from math import comb
R=json.load(open('/tmp/claude-0/s/812067163339/scratchpad/ecr_study/results_main.json'))
T=[dict(t,b='S') for t in R['strong_trips']]+[dict(t,b='P') for t in R['possible_trips']]
T.sort(key=lambda t:t['decided'])
W=range(2000,2020)
def md(t): m,d=map(int,t['decided'][5:].split('-')); return ((m-11)%12)*100+d   # Nov=0.. Mar=4
def paper(t): return t['out']=='prize'
def strict(t): return paper(t) and t['park_open_prize'] is not False and t['camera']!='no'
def cam(t):  # pictures decide where known, park open, else paper
    if t['camera']=='yes' : return t['park_open_prize'] is not False or not paper(t)
    return strict(t)
CUT=[('S only',999),('15 Feb',315),('1 Feb',301),('15 Jan',215),('1 Jan',201),('1 Dec',101),('any',0)]
def first(w,c): return next((t for t in T if t['winter']==w and (t['b']=='S' or md(t)>=c)),None)
def res(c,g,ws=W): return {w:(first(w,c),(lambda t:bool(t and g(t)))(first(w,c))) for w in ws}
for n,c in CUT:
    print(n,'trips',sum(first(w,c) is not None for w in W),*[f"{g.__name__} {sum(v for _,v in res(c,g).values())}" for g in(paper,strict,cam)],
     *['%s: %d/%d'%(nm,sum(v for _,v in res(c,paper,ws).values()),sum(first(w,c) is not None for w in ws)) for nm,ws in(('odd',range(2001,2020,2)),('even',range(2000,2020,2)),('00-09',range(2000,2010)),('10-19',range(2010,2020)))])
for w in W: print(w,[(f"{n}:{t['decided'][5:]}{t['b']}{'+' if paper(t) else '-'}{'+' if strict(t) else '-'}{'+' if cam(t) else '-'}" if (t:=first(w,c)) else n+':none') for n,c in CUT])
random.seed(1); mw=list(W)
def sign(a,b): n=a+b; return min(1,2*sum(comb(n,k) for k in range(max(a,b),n+1))/2**n) if n else 1
for g in(paper,strict,cam):
  for (n1,c1) in CUT:
    if n1=='1 Jan': continue
    x,y=res(c1,g),res(201,g); d=[y[w][1]-x[w][1] for w in W]
    up=[w for w in W if y[w][1]>x[w][1]];dn=[w for w in W if y[w][1]<x[w][1]]
    B=sorted(sum(random.choices(d,k=20)) for _ in range(20000))
    print(g.__name__,'1 Jan minus',n1,sum(d),'gain',up,'lose',dn,'p2',round(sign(len(up),len(dn)),3),'CI90',B[1000],B[18999],'CI95',B[500],B[19499],'P(>0)',sum(b>0 for b in B)/20000)
# hold-out: pick best cutoff on one half, score on other
for nm,a,b in(('odd->even',range(2001,2020,2),range(2000,2020,2)),('even->odd',range(2000,2020,2),range(2001,2020,2)),('00s->10s',range(2000,2010),range(2010,2020)),('10s->00s',range(2010,2020),range(2000,2010))):
  for g in(paper,cam):
    s={n:sum(v for _,v in res(c,g,a).values()) for n,c in CUT}; o={n:sum(v for _,v in res(c,g,b).values()) for n,c in CUT}
    print(nm,g.__name__,'train',s,'test',o)
# bootstrap: how often each cut is best
cnt={n:0 for n,_ in CUT}; V={n:[res(c,paper)[w][1] for w in W] for n,c in CUT}
for _ in range(5000):
  k=[random.randrange(20) for _ in W]; s={n:sum(V[n][i] for i in k) for n in V}; m=max(s.values()); b=[n for n in s if s[n]==m]
  for n in b: cnt[n]+=1/len(b)
print('best-cut share',{n:round(v/5000,2) for n,v in cnt.items()})
for t in T:
  if t['b']=='P': print(t['decided'],md(t),paper(t),cam(t),end=' | ')
