import sys,pickle,csv,datetime as dt,collections,itertools
S='/tmp/claude-0/s/812067163339/scratchpad'; sys.dont_write_bytecode=True; sys.path.insert(0,S+'/ecr_study')
import ecrlib as E
AR,C,ab=E.AR,E.C,E.ab
D=dt.date; day=dt.timedelta(days=1)
A=pickle.load(open(S+'/lateall_a/calls.pkl','rb'))
CF=[(D.fromisoformat(r['from']),D.fromisoformat(r['to']),r['what']) for r in csv.DictReader(open(S+'/lateall/cf.csv'))]
full=[(a,b) for a,b,w in CF if not w.startswith(('PARTIAL','NEAR'))]; near=full+[(a,b) for a,b,w in CF if w.startswith('NEAR')]
OFFDAY=E.CL
def shut(d,t): return any(a<=d<=b for a,b in t)
NV5={'reforecast'}
def cands(sets,i,lw=(2,8),ow=(3,8)):
    o=[]
    for s in sets:
        if i not in A[s]: continue
        for L,k,t,sf in A[s][i][0]:
            x=k/t; w=A[s][i][1]
            if x<.6-1e-9: continue
            g='S' if x>=.9-1e-9 else 'P'
            if sf==1 and lw[0]<=L<=lw[1]: o.append(('late',g,x,L,s,k,t))
            elif (sf==2 or (sf is None and L==2)) and w[1] is not None and w[1]<.5-1e-9 and ow[0]<=L<=ow[1]: o.append(('on',g,x,L,s,k,t))
    return o
_g={}
def grade(i,L,a,cap=3):
    if (i,L,a,cap) not in _g:
        out,out2,inb,ns,adry,pw,st=AR.grade(i,L,a)
        if out is None or out2 is None: _g[i,L,a,cap]=None
        else:
            t=AR.Trip('x',i,L,i+L*day,a,2-a,out,out2,inb,ns,adry,pw,st,L+1-a,C.wyear(i+L*day),0,0)
            o,n=AR.stay(t,cap); f=i+(a+1)*day; ds=[f+k*day for k in range(n)]
            _g[i,L,a,cap]=dict(out=o,n=n,days=ds,prize=[d for d in ds if ab.TR['strict'].get(d)],inf=AR.in_first_floor(t),fs=AR.fsnow(i+a*day),cam=[E.lab(d) for d in ds],first=f,last=ds[-1])
    return _g[i,L,a,cap]
def wins(g,cl): return [d for d in g['prize'] if not shut(d,cl)]
def march(y,cl,a=3,b=7): return any(ab.TR['strict'].get(D(y,3,k)) and not shut(D(y,3,k),cl) for k in range(a,b+1))
def onseason(d,m,dd):  # d >= md in same winter
    y=d.year if d.month<7 else d.year+1; return d>=D(y if m<7 else y-1,m,dd)
def winter(sets,y,plan,lw=(2,8),ow=(3,8),end=(2,28),cl=full,cap=3,ls=(1,5),fb=True,tie='share',paper=False,possend=None,ung='skip',mar=(3,7)):
    """plan P0/P1/P2"""
    c=[] if paper else cl
    i=D(y-1,11,1); e=D(y,*end)
    while i<=e:
        if not shut(i,cl):
            cc=[]
            for x in cands(sets,i,lw,ow):
                k,g=x[0],x[1]
                if k=='on': ok= g=='S' or onseason(i,1,5)
                else:
                    ok=onseason(i,2,15)
                    if plan in('P1','P2') and g=='S': ok=ok or onseason(i,*ls)
                    if plan=='P2': ok=ok or onseason(i,*ls)
                if ok: cc.append(x)
            if tie=='share': cc.sort(key=lambda x:(-x[2],x[0]!='on',x[3]))
            elif tie=='on': cc.sort(key=lambda x:(x[0]!='on',-x[2],x[3]))
            elif tie=='late': cc.sort(key=lambda x:(-x[2],x[0]=='on',-x[3]))
            for x in cc[:1]:
                g=grade(i,x[3],0 if x[0]=='late' else 1,cap)
                if g is None:
                    if ung=='skip': continue
                    return False,(i,x,None)
                return bool(wins(g,c)),(i,x,g)
        i+=day
    return (march(y,c,*mar) if fb else False),None
SETS=dict(ecr=(['ecr'],range(2000,2021)),r5=(['reforecast'],range(2000,2021)),big=(['gefs11','gefs','ecmwf'],range(2017,2027)))
def wl(name):
    if name=='head': return [(['ecr','reforecast'],y) for y in range(2000,2017)]+[(SETS['big'][0],y) for y in range(2017,2027)]
    s,ys=SETS[name]; return [(s,y) for y in ys]
def total(name,plan,**k): return {y:winter(s,y,plan,**k) for s,y in wl(name)}
def f(t):
    if t is None: return 'March'
    i,x,g=t; return f"{i} {x[0]}/{x[1]} {x[4]} {x[5]}/{x[6]} L{x[3]} {'ungraded' if g is None else g['out']+' prize '+','.join(str(d)[5:] + ('*SHUT' if shut(d,full) else '') for d in g['prize'])}"
def cmp(a,b):
    up=[y for y in a if b[y][0] and not a[y][0]]; dn=[y for y in a if a[y][0] and not b[y][0]]; return up,dn
if __name__=='__main__':
    for n in ('ecr','r5','big','head'):
        r={p:total(n,p) for p in('P0','P1','P2')}
        print(n,{p:sum(v[0] for v in r[p].values()) for p in r},'of',len(r['P0']),'| P0->P1',cmp(r['P0'],r['P1']),'| P1->P2',cmp(r['P1'],r['P2']),'| paper',{p:sum(v[0] for v in total(n,p,paper=True).values()) for p in r},'1Nov',{p:sum(v[0] for v in total(n,p,ls=(11,1)).values()) for p in('P1','P2')})
        for y in r['P0']:
            t=[r[p][y] for p in r]
            if any((x[1] and x[1][:2])!=(t[0][1] and t[0][1][:2]) for x in t): print('   ',y,' || '.join(f"{'WIN' if x[0] else '-'} {f(x[1])}" for x in t))
    print('\nHEADLINE P0 trips'); 
    for y,v in total('head','P0').items(): print(y,v[0],f(v[1]))
    # storm lists
    def storms(sets,kind,gr,lo,hi,start=(11,1),end=(3,31)):
        out=[];last=None
        ds=sorted({i for s in sets for i in A[s] if lo<=i.year+(i.month>6)<=hi})
        for i in ds:
            if not onseason(i,*start) or i>D(i.year+(i.month>6),*end): continue
            cc=[x for x in cands(sets,i) if x[0]==kind and x[1]==gr]
            if gr=='P' and any(x[1]=='S' and x[0]==kind for x in cands(sets,i)): cc=[]
            if not cc: continue
            x=sorted(cc,key=lambda x:(-x[2],x[3]))[0]; g=grade(i,x[3],0 if kind=='late' else 1)
            if g is None: print('   ungraded',i,x); continue
            if last and g['first']-day<=last: continue
            out.append((i,x,g)); last=g['last']
        return out
    for nm,sets,lo,hi in (('ecr',['ecr'],2000,2020),('r5',['reforecast'],2000,2020),('big',SETS['big'][0],2017,2026)):
        for k,gr in(('late','S'),('on','P'),('late','P'),('on','S')):
            z=storms(sets,k,gr,lo,hi); print(nm,k,gr,'trips',len(z),'paper',sum(bool(g['prize']) for *_,g in z),'open',sum(bool(wins(g,full)) for *_,g in z),'fly-day floor snow>=1:',sum(g['fs']>=1 for *_,g in z))
            z5=storms(sets,k,gr,lo,hi,(1,5),(2,28)); print('     from 5 Jan-28 Feb:',len(z5),sum(bool(wins(g,full)) for *_,g in z5))
            if (k,gr)==('late','S'):
                for t in z: print('    ',f(t),'shut on site:',[str(d)[5:] for d in t[2]['days'] if shut(d,full)],'shut on fly day' if shut(t[0],full) else '','fly-day snow',round(t[2]['fs'],1),'cam',t[2]['cam'])
    z=[]
    for sets,lo,hi in ((['ecr','reforecast'],2000,2016),(SETS['big'][0],2017,2026)):
        for k,gr in(('late','S'),('on','P'),('on','S')):
            q=storms(sets,k,gr,lo,hi); print('HEAD',lo,k,gr,len(q),'paper',sum(bool(g['prize']) for *_,g in q),'open',sum(bool(wins(g,full)) for *_,g in q))
            if k=='late': [print('    ',f(t),'fly snow',round(t[2]['fs'],1)) for t in q]
