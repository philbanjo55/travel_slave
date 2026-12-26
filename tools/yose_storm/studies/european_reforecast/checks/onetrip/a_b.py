import json,ecrlib as E
from ecrlib import D
SC=json.load(open('results_scale.json'))['main']; run=E.make(E.fc(),SC['odd'][0])
S,_=E.sim('ecr',.9)
CUT=[('S only',None),('15 Feb',(2,15)),('1 Feb',(2,1)),('15 Jan',(1,15)),('1 Jan',(1,1)),('1 Dec',(12,1)),('any',(11,1))]
win=lambda i:i.year+(i.month>=8)
G={}
for n,c in CUT:
  o=[]
  for w in range(2000,2020):
    s=[t for t in S if win(t['i'])==w][:1]
    if c:
      a=D(w-(c[0]>8),*c); ii=[i for i in run.inits if win(i)==w and i>=a]
      s+=E.sim('ecr',.6,inits=ii)[0][:1]
    t=min(s,key=lambda t:t['i']) if s else None
    o.append((w,str(t['i']) if t else None,t['out'] if t else None,E.camera(t) if t else None,t['merged'] if t else None))
  G[n]={x[0]:x[2]=='prize' for x in o}
  print(n,'trips',sum(x[1] is not None for x in o),'prize',sum(G[n].values()),[x[1:] for x in o if x[1]])
print([w for w in G['1 Jan'] if G['1 Jan'][w]!=G['15 Feb'][w]])
