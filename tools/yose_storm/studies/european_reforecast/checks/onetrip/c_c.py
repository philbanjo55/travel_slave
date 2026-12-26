import sys,json,collections,random,csv
sys.dont_write_bytecode=True
sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/ecr_study')
import ecrlib as E
from ecrlib import C,ab,AR,day,D,P
SC=json.load(open(E.S+'/results_scale.json'))['main']
E.make(E.fc(),SC['odd'][0]); [E.stored(s) for s in ('reforecast','gefs11','gefs','ecmwf')]
CL=[(D.fromisoformat(r['from']),D.fromisoformat(r['to'])) for r in csv.DictReader(open('cf.csv')) if ('WHOLE' in r['what'] or 'whole' in r['what'] or 'VALLEY' in r['what'] or 'DE FACTO' in r['what'])]
cl=lambda d:any(a<=d<=b for a,b in CL)
def h(i,L,s,A):
    o=AR.grade(i,L,A)
    if o[0] is None or o[1] is None: return None
    out,out2,inb,ns,ad,pw,st=o
    return E.conv(AR.Trip('h',i,L,i+L*day,A,A+1,out,out2,inb,ns,ad,pw,st,L+1-A,C.wyear(i+L*day),s,0))
def cands(ss,late):
    by={}
    for s in ss:
        for i in AR.RUNS[s].inits:
            b=E.best_ok(s,i); t=None
            if b and b['share']+1e-9>=.5: t=(b['share'],1,b['L'],s)
            if late:
                rr=[r for r in E.rows(s,i) if r['sf']==1]; q=E.best(rr)
                if q and q['share']+1e-9>=.6 and (t is None or q['share']>t[0]): t=(q['share'],0,q['L'],s)
            if t and (i not in by or t[0]>by[i][0]): by[i]=t
    out=[]
    for i,(s,A,L,src) in sorted(by.items()):
        t=h(i,L,s,A)
        if t:
            sd=E.stay_days(t); pz=[d for d in E.prize_days(t)]
            out.append(dict(i=i,s=s,A=A,L=L,src=src,out=t['out'],w=t['wy'],n=t['nights'],closed0=cl(i),reach=any(not cl(d) for d in pz) and not cl(i),cam=E.camera(t),pz=[str(d) for d in pz],vin=E.snow_in('USC00049855' if 0 else C.V if hasattr(C,'V') else 'valley',sd[0],sd[-1]) if 0 else None,late=A==0))
    return out
SETS={'EU 2000-20':(['ecr'],range(2000,2021)),'R5 2000-20':(['reforecast'],range(2000,2021)),'EITHER EU|R5 2000-19':(['ecr','reforecast'],range(2000,2020)),
 'BIG 2017-26':(['gefs11','gefs'],range(2017,2027)),'BIG|EU all 2017-26':(['gefs11','gefs','ecr','ecmwf'],range(2017,2027))}
def dt(w,md):return D(w-1 if md[0]>=9 else w,*md)
def pick(T,w,cut,end=(2,28),lo=.6,latebar=None):
    for t in T:
        if t['w']!=w or t['i']>dt(w,end): continue
        if t['closed0']: continue            # park already shut that morning: SOP says do not go
        if t['late']:
            if latebar and t['s']+1e-9>=latebar and (t['s']+1e-9>=.9 or t['i']>=dt(w,cut)): return t
            continue
        if t['s']+1e-9>=.9 or (t['s']+1e-9>=lo and t['i']>=dt(w,cut)): return t
mar={w:ab.outcome(D(w,3,3),5)=='prize' and any(P.get(D(w,3,3)+k*day) and not cl(D(w,3,3)+k*day) for k in range(5)) for w in range(2000,2027)}
W=lambda t:t is not None and t['out']=='prize' and t['reach']
for g,(ss,ws) in SETS.items():
    T0=cands(ss,False);T1=cands(ss,True)
    print('=====',g)
    base={w:pick(T0,w,(2,15)) for w in ws}; new={w:pick(T0,w,(1,1)) for w in ws}
    for nm,TT,kw in (('strong only',T0,dict(cut=(4,30))),('Feb15',T0,dict(cut=(2,15))),('Feb1',T0,dict(cut=(2,1))),('Jan15',T0,dict(cut=(1,15))),('Jan1',T0,dict(cut=(1,1))),('Dec15',T0,dict(cut=(12,15))),('Dec1',T0,dict(cut=(12,1))),('Nov1',T0,dict(cut=(11,1))),
        ('Feb15 7in10',T0,dict(cut=(2,15),lo=.7)),('Jan1 7in10',T0,dict(cut=(1,1),lo=.7)),('Jan1 5in10',T0,dict(cut=(1,1),lo=.5)),('Feb15+late strong',T1,dict(cut=(2,15),latebar=.9)),('Feb15+late 6',T1,dict(cut=(2,15),latebar=.6)),('Jan1+late strong',T1,dict(cut=(1,1),latebar=.9)),('Jan1+late6',T1,dict(cut=(1,1),latebar=.6))):
        r={w:pick(TT,w,**kw) for w in ws}
        k=sum(W(t) for t in r.values()); n=sum(t is not None for t in r.values()); no=len(ws)-n
        v=k+.16*no; m=k+sum(mar[w] for w in ws if r[w] is None)
        up=sum(W(r[w]) and not W(base[w]) for w in ws); dn=sum(W(base[w]) and not W(r[w]) for w in ws)
        print(f'  {nm:18} storm wins {k}/{n} trips; +16% fallback {v:.1f}; real March {m} of {len(ws)}; vs Feb15 +{up} -{dn}')
    f=lambda t:'-' if t is None else f"{t['i']} {t['s']:.2f} {t['src'][:5]} {t['out']}{'' if W(t) or t['out']!='prize' else ' SHUT'} cam:{t['cam']} pz{t['pz']}"
    for w in ws:
        if base[w] is not new[w]:
            ls=[str(t['i']) for t in T0 if t['w']==w and t['i']>new[w]['i'] and t['s']+1e-9>=.9]
            print('   ',w,'OLD',f(base[w]),('| March '+('win' if mar[w] else 'miss')) if base[w] is None else '','|| NEW',f(new[w]),'later strong',ls)
    # possible calls by period
    c=collections.defaultdict(lambda:[0,0]); busy=None
    for t in T0:
        if not(.6-1e-9<=t['s']<.9-1e-9): continue
        if busy and t['i']<=busy: continue
        busy=t['i']+t['n']*day; m=t['i']; b='NovDec' if m.month>=11 else 'Jan-Feb14' if (m.month,m.day)<(2,15) else 'Feb15+'
        c[b][0]+=1;c[b][1]+=t['out']=='prize'
    print('   possible by period (trips,prizes)',dict(c))

print('=== continuation value: chance of a win if a call on date d is declined and the old plan is followed after it')
for g,(ss,ws) in SETS.items():
    T0=cands(ss,False)
    for end in ((2,28),(4,15)):
        o=[]
        for d in((11,1),(12,1),(1,1),(1,15),(2,1),(2,15)):
            r={w:pick([t for t in T0 if t['i']>=dt(w,d)],w,(2,15),end) for w in ws}
            k=sum(W(t) for t in r.values()); no=sum(t is None for t in r.values()); o.append(f"{d}: {k+.16*no:.1f}/{len(ws)}={(k+.16*no)/len(ws):.2f}")
        print(g,end,o)
# headline 27 winters: EITHER to 2016, BIG|EU after
T1=cands(SETS['EITHER EU|R5 2000-19'][0],False);T2=cands(SETS['BIG|EU all 2017-26'][0],False);T3=cands(SETS['BIG 2017-26'][0],False)
for nm,TT2 in(('all27 big|eu',T2),('all27 big only',T3)):
  for end in((2,28),(4,15)):
    df=[];w0=w1=0
    for w in range(2000,2027):
        T=T1 if w<2017 else TT2
        a,b=pick(T,w,(2,15),end),pick(T,w,(1,1),end)
        va=W(a) if a else .16; vb=W(b) if b else .16; df.append(vb-va); w0+=va;w1+=vb
    rng=random.Random(1); bs=sorted(sum(rng.choice(df) for _ in df) for _ in range(5000))
    print(nm,end,'old',round(w0,1),'new',round(w1,1),'diff',round(sum(df),1),'90%',round(bs[250],1),round(bs[4750],1),'winters changed',sum(abs(x)>0 for x in df))
