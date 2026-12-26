from lib import *
import lib
OLDC=AR.CACHE
def setscale(ecr=None,mult=None):
    if ecr is not None: E.make(E.fc(),ecr)
    for s in ('reforecast','gefs11','gefs','ecmwf'):
        if mult is None or mult==1: AR.CACHE=OLDC; AR.RUNS[s],AR.PM0[s]=AR.load(s)
        else: AR.CACHE=S+'/lateall_c/cache'; AR.RUNS[s],AR.PM0[s]=AR.load(s,round(ab.SCALE[s]*mult,4))
        E.TAB.pop(s,None)
P0=((2,15),(2,15));P1=((1,5),(2,15));P2=((1,5),(1,5))
def head(): return [t for t in cands(['ecr','reforecast']) if t['w']<2017], cands(['gefs11','gefs','ecmwf'])
def lst(T,sel,lo=(9,1),hi=(4,15)):
    busy=None;L=[]
    for t in T:
        if not sel(t) or not dt(t['w'],lo)<=t['i']<=dt(t['w'],hi): continue
        if busy and t['i']<=busy: continue
        busy=t['last'];L.append(t)
    return L
SL=lambda t:t['late'] and st(t); PL=lambda t:t['late'] and not st(t); PO=lambda t:not t['late'] and not st(t)
def marks(nm,old,big,win=None,march=None,**kw):
    win=win or (lambda t:t['win']); march=march or (lambda w:mar[w][1])
    H=old+[t for t in big if t['w']>=2017]
    def res(T,pol,ws): 
        R={w:pick(T,w,*pol,**kw) for w in ws}; return R,{w:int(win(R[w]) if R[w] else march(w)) for w in ws}
    out=[]
    for lab_,A,B,sel in (('P1vP0',P1,P0,SL),('P2vP1',P2,P1,PL),('P2vP0',P2,P0,lambda t:t['late'])):
        ws=range(2000,2027); Ra,a=res(H,A,ws); Rb,b=res(H,B,ws); d=[a[w]-b[w] for w in ws]; up=sum(x>0 for x in d); dn=sum(x<0 for x in d)
        wb=range(2017,2027); _,ga=res(big,A,wb); _,gb=res(big,B,wb); db=sum(ga.values())-sum(gb.values())
        L=lst(H,sel); O=lst(H,PO); r=sum(map(win,L))/len(L); ro=sum(map(win,O))/len(O); loo=min(sum(d)-x for x in d)
        wet=[str(t['i']) for t in L if AR.fsnow(t['i'])>=1]
        m=[up-dn>=1 and dn<=up/2, db>=0, r>=ro and len(L)>=5, loo>0, not wet]
        chg=[f"{w}:{str(Rb[w]['i'])[5:]+('L' if Rb[w]['late'] else 'o') if Rb[w] else 'Mar'}{'+' if b[w] else '-'}>{str(Ra[w]['i'])[5:]}{'+' if a[w] else '-'}" for w in ws if Ra[w] is not Rb[w]]
        out.append(f"  {lab_} {sum(a.values())}v{sum(b.values())} +{up}-{dn} big{db:+d} rate {sum(map(win,L))}/{len(L)} v {sum(map(win,O))}/{len(O)} loo{loo} wet{wet} "+''.join('P' if x else 'F' for x in m)+'  '+' '.join(chg))
    print(nm); print('\n'.join(out),flush=True)
if __name__=='__main__':
    base=head(); marks('BASE',*base)
    marks('end 14 Feb',*base,end=(2,14)); marks('end 23 Feb',*base,end=(2,23)); marks('end 2 Mar',*base,end=(3,2))
    marks('possible on-time never auto',*base,pc=(6,1)); marks('possible on-time from 15 Feb',*base,pc=(2,15))
    marks('March always miss',*base,march=lambda w:0); marks('March paper',*base,march=lambda w:mar[w][0]); marks('March always win',*base,march=lambda w:1)
    marks('paper',*base,win=lambda t:t['paper'],march=lambda w:mar[w][0]); marks('camera on trips only',*base,win=camwin)
    def marcam(w):
        v=[E.lab(D(w,3,3)+k*day) for k in range(5)]; o=[not cl(D(w,3,3)+k*day) for k in range(5)]
        return 1 if any(x=='yes' and y for x,y in zip(v,o)) else 0 if None not in v else mar[w][1]
    marks('camera on both',*base,win=camwin,march=marcam)
    def ev(t): return t['win'] and not any(cl(t['i']+k*day) for k in range((D.fromisoformat(t['pz'][-1])-t['i']).days+1))
    marks('no closure from flying day to the prize day',*base,win=ev)
    marks('prize on aimed 2 days only',*base,win=lambda t:t['win'] and any(D.fromisoformat(p) in (t['i']+t['L']*day,t['i']+(t['L']+1)*day) for p in t['pz']))
    b2=lambda ss:cands(ss)
    marks('old = EU only',[t for t in cands(['ecr']) if t['w']<2017],base[1]); marks('old = US5 only',[t for t in cands(['reforecast']) if t['w']<2017],base[1])
    o=AR.stay
    for c in (0,): 
        AR.stay=lambda t,cap=3:o(t,c); marks(f'no extra days (cap {c})',*head()); AR.stay=o
    for e,m in ((1.411,1),(1.369,1),(1.205*.85,1),(1.205*1.15,1),(1.205*.85,.85),(1.205*1.15,1.15),(1.369*.85,.85),(1.369*1.15,1.15),(1.411,1.15)):
        setscale(e,m); marks(f'scale ecr {e:.3f} others x{m}',*head())
    setscale(1.205,1); a=cands(['ecr','reforecast']); setscale(1.411,1); b=cands(['ecr','reforecast'])
    marks('cross-fitted (each winter read with the other half)',[t for t in sorted(a+b,key=lambda t:(t['i'],t['late'])) if t['w']<2017 and ((t['w']%2==0)==(t in a if False else any(t is x for x in a)))],base[1])
