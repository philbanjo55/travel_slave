import json,collections,datetime as dt,random,math
L=lambda f:json.load(open(f))
pt=lambda s:dt.datetime.fromisoformat(s.replace('+00','+00:00') if s.endswith('+00') else s)
wx={}
for f in ('w1','w2','w3'):
    for x in L(f): wx[(x['day'],x['model'])]=x['cloud']
dup={(x['day'],x['model']) for x in L('du')}
cams=collections.defaultdict(dict)
for f in ('hl','fl'):
    for x in L(f): cams[pt(x['hr'])][x['c']]=x['h']
NV={'GT-DRIGGS','GT-HEARTSIX','GT-JHMR-CODYBOWL','GT-JHMR-TETONLIFT','GT-SPRINGCREEK','GT-THEBIRD'}
RES={'GT-JHMR-SUMMIT','GT-JHMR-RENDEZVOUS'}
tr={pt(x['hr']):x for x in L('tr')}
def b(c): return 1 if c<20 else 2 if c<50 else 3 if c<80 else 4 if c<95 else 5
def season(d): return d.year if d.month>=7 else d.year-1
truth={}
for hr,x in tr.items():
    mst=(hr-dt.timedelta(hours=7)).hour
    if not 8<=mst<=16: continue
    c={k:v for k,v in cams.get(hr,{}).items() if k not in NV}
    nr=[v for k,v in c.items() if k not in RES]
    t={'now':x['v'],'old':x['old'],'tc':c.get('GT-TETONIA'),'ap':x['ap'],'res':sum(c[k] for k in RES if k in c)}
    t['noRes']=(int(2*(sum(nr)+(x['ap'] or 0))>=len(nr)+(x['ap'] is not None)) if len(nr)>=2 else None)
    t['full']=int(2*(sum(c.values())+(x['ap'] or 0))>=len(c)+(x['ap'] is not None)) if len(c)>=2 else None
    t['tcf']=t['tc'] if t['tc'] is not None else x['old']
    truth[hr]=t
H=[h for h in truth if h.year<2026 or h.month<3]; N=[h for h in truth if h>=pt('2026-11-30 00:00:00+00') ]
base=['ecmwf_ifs025','gem_seamless','gfs_seamless','icon_seamless','jma_seamless','meteofrance_seamless','ncep_hrrr_conus','ukmo_seamless']
def fit(key,skip=None):
    c=collections.defaultdict(lambda:[0,0])
    for h in H:
        s=season(h)
        if s==skip or truth[h][key] is None: continue
        d=h.strftime('%Y-%m-%d')
        for ld in range(1,8):
            for m in base:
                mm=m if ld==1 else f'{m}@{ld}'
                q=wx.get((d,mm))
                if not q or q[h.hour] is None or (d,mm) in dup: continue
                e=c[(mm,b(q[h.hour]))]; e[0]+=1; e[1]+=truth[h][key]
    p={}
    for mm in {k[0] for k in c}:
        n=sum(c[(mm,i)][0] for i in range(1,6)); hh=sum(c[(mm,i)][1] for i in range(1,6))
        for i in range(1,6): p[(mm,i)]=(c[(mm,i)][1]+2*hh/n)/(c[(mm,i)][0]+2)
    return p
def pred(p,h,ld):
    d=h.strftime('%Y-%m-%d');o=[]
    for m in base:
        mm=m if ld==1 else f'{m}@{ld}'; q=wx.get((d,mm))
        if not q or q[h.hour] is None or (d,mm) in dup: continue
        k=b(q[h.hour]); 
        if (mm,k) not in p: continue
        o.append(max(p[(mm,k)],.95 if k==5 else 0))
    return 1-sum(o)/len(o) if o else None
if __name__=='__main__':
    print('hours hist',len(H),'this winter',len(N))
    for k in ('now','old','tcf','noRes','full','tc'): 
        for nm,S in (('hist',H),('dec26',N)):
            v=[truth[h][k] for h in S if truth[h][k] is not None]
            if v: print(nm,k,len(v),'peaks out %.2f'%(1-sum(v)/len(v)))
    P={k:fit(k) for k in ('now','old','tcf')}
    for ld in (1,3):
        for T in ('noRes','tc','full'):
            for k in P:
                r=[(pred(P[k],h,ld),1-truth[h][T],h) for h in N if truth[h][T] is not None]; r=[x for x in r if x[0] is not None]
                br=sum((a-y)**2 for a,y,_ in r)/len(r)
                bands=[]
                for lo,hi in ((0,.2),(.2,.4),(.4,.6),(.6,.8),(.8,1.01)):
                    z=[(a,y) for a,y,_ in r if lo<=a<hi]
                    bands.append(f"{sum(a for a,_ in z)/len(z):.2f}->{sum(y for _,y in z)/len(z):.2f}({len(z)})" if z else '-')
                print('Dec26 lead',ld,'judge',T,'odds',k,'n',len(r),'Brier %.3f'%br,'said %.2f was %.2f'%(sum(a for a,_,_ in r)/len(r),sum(y for _,y,_ in r)/len(r)),' '.join(bands))
    # paired by day bootstrap
    for T in ('noRes','tc'):
        for k in ('old','tcf'):
            D=collections.defaultdict(list)
            for h in N:
                if truth[h][T] is None: continue
                a,c=pred(P['now'],h,1),pred(P[k],h,1)
                if a is None: continue
                y=1-truth[h][T]; D[h.date()].append((c-y)**2-(a-y)**2)
            ds=list(D.values()); random.seed(1); m=lambda q:sum(map(sum,q))/sum(map(len,q))
            bs=sorted(m(random.choices(ds,k=len(ds))) for _ in range(3000))
            print('judge',T,k,'minus now Brier %.4f'%m(ds),'90%% %.4f..%.4f'%(bs[150],bs[2850]),'days',len(ds),'better',sum(sum(x)<0 for x in ds))
    # LOSO winters judged by TetonCam
    for T in ('tc',):
        for k in P:
            s=0;n=0;sa=0;sy=0
            for sk in (2024,2025):
                p=fit(k,sk)
                for h in H:
                    if season(h)!=sk or truth[h][T] is None: continue
                    a=pred(p,h,1); 
                    if a is None: continue
                    y=1-truth[h][T]; s+=(a-y)**2;n+=1;sa+=a;sy+=y
            print('past winters LOSO judge',T,'odds',k,n,'Brier %.3f said %.2f was %.2f'%(s/n,sa/n,sy/n))
    # validate vs stored
    ft={(x['season'],x['hb'],x['model'],x['bin']):x['p'] for x in L('ft')}
    for m in ('ecmwf_ifs025','gfs_seamless'): print(m,'stored now',[round(ft.get((2026,10,m,i),-1),2) for i in range(1,6)],'mine',[round(P['now'][(m,i)],2) for i in range(1,6)],'stored old',[round(ft.get((2026,0,m,i),-1),2) for i in range(1,6)],'tcf',[round(P['tcf'][(m,i)],2) for i in range(1,6)])
