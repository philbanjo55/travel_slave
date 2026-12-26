from lib import *
import pickle
S9,ps,S6,nc,md,lo=pickle.load(open('trips.pkl','rb'))
J=json.load(open(E.S+'/results_sens.json'))
base=[str(t['i']) for t in S9]; near=lambda a,b:abs((D.fromisoformat(a)-D.fromisoformat(b)).days)<=4
allst=collections.Counter()
for r in J['rows']:
    sl=r['strong_list']; print(f"{r['name'][:45]:45} {r['strong']['prize']}/{r['strong']['trips']} six+ {r['six_up']['prize']}/{r['six_up']['trips']}  kept of 8: {sum(any(near(b,x[0]) for x in sl) for b in base)}  Mar2011 in: {any(near('2011-03-16',x[0]) for x in sl)}")
print({k:v for k,v in json.load(open(E.S+'/results_main.json'))['base'].items()})
# leakage: refit scale without any day within the study's called stays +-3; and leave one winter out
F=E.fc(); B=C.build(F)
hot={d+k*day for t in S6 for d in E.stay_days(t) for k in range(-3,4)}
use=[i for i in B if i>=E.FIRST and C.usable(i)]
odd=[i for i in use if C.wyear(i)%2]
print('scale odd',C.fit_scale(B,odd),'odd without days near any called trip',C.fit_scale(B,[i for i in odd if i+2*day not in hot]))
ws=sorted({C.wyear(i) for i in use}); t9=[];t6=[]
for w in ws:
    sc=C.fit_scale(B,[i for i in use if C.wyear(i)!=w])[0]; run=E.make(F,sc)
    ii=[i for i in run.inits if C.wyear(i)==w]
    t9+=E.sim('ecr',.9,inits=ii)[0]; t6+=E.sim('ecr',.6,inits=ii)[0]
f=lambda tr:f"{sum(t['out']=='prize' for t in tr)}/{len(tr)}"
print('leave-one-winter-out scale: strong',f(t9),'possible',f([t for t in t6 if t['share']+1e-9<.9]),'six+',f(t6))
print([(str(t['i']),t['out']) for t in t9])
