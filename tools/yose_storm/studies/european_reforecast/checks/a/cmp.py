import json, collections, datetime as dt
from mine2 import *
R,A,sc=pickle.load(open('main2.pkl','rb')); E='/tmp/claude-0/s/812067163339/scratchpad/ecr_study/'
J=json.load(open(E+'results_main.json'))
def codestart(a,L):
    w=a['wet']; ok=lambda n:0<=n<=8 and w[n]>=.5-EPS
    e=next((n for n in(L-1,L-2,L) if ok(n)),None)
    if e is None: return L
    while e-1>=0 and ok(e-1): e-=1
    return e
n1=[(i,L) for i in A for L in range(3,9) if codestart(A[i],L)==2 and not(A[i]['start'][L]==2)]
n2=[(i,L) for i in A for L in range(3,9) if codestart(A[i],L)!=2 and (A[i]['start'][L]==2)]
print('start rule cells: code yes/doc no',len(n1),[(str(i),L,A[i]['cnt'][L]) for i,L in n1 if A[i]['cnt'][L]>=6],'code no/doc yes',len(n2),[(str(i),L,A[i]['cnt'][L]) for i,L in n2 if A[i]['cnt'][L]>=6], 'cells>=3',sum(A[i]['cnt'][L]>=3 for i,L in n1+n2))
def elig(a,L): return codestart(a,L)==2 and a['wet'][1]<.5-EPS
def sim2(share):
    T=[]; busy=None
    for i in sorted(A):
        a=A[i]; b=None
        for L in range(3,9):
            if busy and i+L*day<=busy+day: continue
            if a['cnt'][L]>=share*10-EPS and elig(a,L) and (b is None or a['cnt'][L]>b[0]): b=(a['cnt'][L],L)
        if not b: continue
        c,L=b
        if T and i+day<=busy+day: T[-1]['L']=(i+L*day-T[-1]['i']).days; T[-1]['m']+=1
        else: T.append(dict(i=i,L=L,cnt=c,m=0))
        busy=i+L*day+day
    for t in T: t['prize'],t['pday'],t['last']=grade(t['i'],t['L'])
    return T
for nm,sh,key in(('strong',.9,'strong_trips'),('possible',.6,'possible_trips')):
    T=sim2(sh); 
    if sh==.6: T=[t for t in T if t['cnt']<9]
    m={str(t['i']):(t['cnt'],bool(t['prize']),str(t['last'])) for t in T}
    th={t['decided']:(int(t['count'].split()[0]),t['out']=='prize',t['stay'][12:]) for t in J[key]}
    print(nm,'mine (code rule)',len(m),sum(v[1] for v in m.values()),'theirs',len(th),sum(v[1] for v in th.values()),'same keys/values',m==th)
    for k in sorted(set(m)|set(th)):
        if m.get(k)!=th.get(k): print('   DIFF',k,m.get(k),th.get(k))
# no call
def base(lo,hi):
    c=[]
    for i in sorted(A):
        a=A[i]; Ls=[L for L in range(3,9) if elig(a,L)]
        if not Ls: continue
        L=max(Ls,key=lambda L:(a['cnt'][L],-L)); 
        if lo<=a['cnt'][L]<=hi: c.append((i,L))
    T=[];busy=None;ung=0
    for i,L in c:
        g=grade(i,L)
        aimed=[P(i+k*day) for k in range(2,L+2)]
        if g[0]!=1 and None in aimed: ung+=1; continue
        if g[0] is None: g=(0,None,g[2])
        if busy and i+day<=busy: continue
        T.append((i,L,g[0])); busy=g[2]
    return len(c),ung,len(T),sum(t[2] for t in T)
for r in((0,5),(3,5),(0,2),(6,8),(9,10)): print('best count',r,'mornings, ungraded, trips, prizes',base(*r))
print({k:(v['mornings'],v['graded'],v['trips'],v['prize']) for k,v in J['base'].items()})
print({k:v for k,v in J['reliability'].items() if k!='by_lead'})
