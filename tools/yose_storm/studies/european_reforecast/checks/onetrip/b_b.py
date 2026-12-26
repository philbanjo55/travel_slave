import sys, csv; sys.path.insert(0,'/tmp/claude-0/s/812067163339/scratchpad/bl_wt/tools/yose_storm')
import arrive as A, ab
A.runs(); day=A.day; D=A.C.D; PR=ab.TR['strict']
R=A.rule(.6,(3,8))
CL=[]
for f in ('/tmp/claude-0/s/812067163339/scratchpad/bl_wt/tools/yose_storm/truth/closures.csv',):
    for r in csv.DictReader(open(f)): CL.append((D.fromisoformat(r['from']),D.fromisoformat(r['to']),r['lodge_guests'].startswith('allowed')))
FULL=[(D.fromisoformat(r['from']),D.fromisoformat(r['to']),r['what'][:70]) for r in csv.DictReader(open('cf.csv'))]
def shut(d,guest): return any(a<=d<=b and not(guest and g) for a,b,g in CL)
def conv(t):
    o,n=A.stay(t); a=t.i+t.A*day
    days=[a+k*day for k in range(1,n+1)]; pd=[d for d in days if PR.get(d)]
    r=dict(i=t.i,wy=t.wy,S=t.share>=.9-1e-9,share=round(t.share,2),fly=a,X=t.X,end=days[-1],out=o,pd=pd,merged=t.merged,src=t.src)
    for k,g in (('guest',True),('noguest',False)):
        # lenient: a prize day with park open; strict: also open on every day from the fly day to that prize day
        r['len_'+k]=any(not shut(d,g) for d in pd)
        r['str_'+k]=any(not any(shut(a+j*day,g) for j in range((d-a).days+1)) for d in pd)
    r['shut']=[str(d)[5:] for d in [a]+days if shut(d,False)]
    r['full']=[w for f,to,w in FULL if f<=days[-1] and to>=a]
    return r
def cands(srcs):
    """every morning's call with nobody travelling yet: trip from that morning alone (merges by later calls included)"""
    out=[]
    for s in srcs:
        run=A.RUNS[s]
        for i in run.inits:
            if not A.simulate(run,R,'last',inits=[i]): continue
            t=A.simulate(run,R,'last',inits=[j for j in run.inits if i<=j<=i+40*day])[0]
            if t.i==i: out.append(conv(t))
    return sorted(out,key=lambda r:r['i'])
POL=[('S only',None),('P from 15 Feb',(2,15)),('P from 1 Feb',(2,1)),('P from 15 Jan',(1,15)),('P from 1 Jan',(1,1)),('P from 1 Dec',(12,1)),('P any time',(7,1))]
def ok(r,c):
    if r['S']: return True
    if c is None: return False
    return r['i']>=D(r['wy']-(c[0]>=7),*c)
def pick(L,c):
    f={}
    for r in L:
        if ok(r,c): f.setdefault(r['wy'],r)
    return f
for g,srcs in A.GROUPS:
    C=cands(srcs); B=[dict(conv2) for conv2 in [conv(t) for s in srcs for t in A.simulate(A.RUNS[s],R,'last')]]; B.sort(key=lambda r:r['i'])
    ws=sorted({A.C.wyear(i) for s in srcs for i in A.RUNS[s].inits})
    print('=====',g,len(ws),'winters',ws[0],ws[-1],'candidate mornings',len(C),'S mornings',sum(r['S'] for r in C))
    full={r['i'] for r in B}
    print('S mornings not trip starts in full sim:',[(str(r['i']),str(r['fly']),str(r['X']),r['out'],[str(x) for x in r['pd']]) for r in C if r['S'] and r['i'] not in full])
    print('P mornings not trip starts:',[(str(r['i']),r['share'],str(r['X']),r['out']) for r in C if not r['S'] and r['i'] not in full])
    for nm,L in (('from the full-sim trip list',B),('re-simulated, one trip a winter',C)):
        print('--',nm)
        for p,c in POL:
            f=pick(L,c); v=f.values()
            print(f"{p:14} trips {len(f):2} S {sum(r['S'] for r in v):2} paper {sum(r['out']=='prize' for r in v):2} | open on prize day: guest {sum(r['len_guest'] for r in v):2} noguest {sum(r['len_noguest'] for r in v):2} | open whole way: guest {sum(r['str_guest'] for r in v):2} noguest {sum(r['str_noguest'] for r in v):2}")
    a,b=pick(C,(2,15)),pick(C,(1,1))
    print('-- first choices, resimulated')
    for w in ws:
        ks=[]
        for p,c in POL:
            r=pick(C,c).get(w)
            ks.append((p,r))
        seen={}
        for p,r in ks:
            if r: seen.setdefault(r['i'],[r,[]])[1].append(p)
        print(w,'(none under: %s)'%[p for p,r in ks if not r])
        for r,ps in seen.values():
            print('    ','S' if r['S'] else 'P',r['share'],'dec',r['i'],'fly',r['fly'],'aim',r['X'],'end',r['end'],'m',r['merged'],r['out'],'prize days',[str(x)[5:] for x in r['pd']],'shut',r['shut'],'reach len/str guest',r['len_guest'],r['str_guest'],'nog',r['len_noguest'],r['str_noguest'],ps,r['full'])
    print('DIFF 15Feb vs 1Jan:',[w for w in ws if (a.get(w) or {}).get('i')!=(b.get(w) or {}).get('i')])
