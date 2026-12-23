import json, glob, csv, collections, datetime as dt, sys, statistics as st
TS=float(sys.argv[1]) if len(sys.argv)>1 else 1.0      # snow if temp at the valley floor <= TS
WET=7.5; AGREE=0.78; MINN=3
D=dt.date; day=dt.timedelta(days=1)
# ---- forecasts: daily[(lead, model)][date] = (precip, snow_water)
daily=collections.defaultdict(dict)
for f in sorted(glob.glob('fc_202[3-6]_*.json')):
    lead=int(f.split('_')[2].split('.')[0]); j=json.load(open(f))
    if 'hourly' not in j: print('SKIP',f); continue
    h=j['hourly']; T=h['time']
    suf='' if lead==0 else f'_previous_day{lead}'
    for k in h:
        if not k.startswith('precipitation'+suf+'_') or (lead==0 and '_previous_' in k): continue
        m=k[len('precipitation'+suf+'_'):]; P=h[k]; Tm=h.get('temperature_2m'+suf+'_'+m)
        if Tm is None: continue
        acc=collections.defaultdict(lambda:[0,0.0,0.0])
        for t,p,tc in zip(T,P,Tm):
            if p is None or tc is None: continue
            a=acc[t[:10]]; a[0]+=1; a[1]+=p; a[2]+= p if tc<=TS else 0.0
        for d,a in acc.items():
            if a[0]>=20: daily[(lead,m)][D.fromisoformat(d)]=(a[1],a[2])
models=sorted({m for l,m in daily})
def win(I,L,m):
    """model m's forecast issued on day I for the 2-day window starting I+L: (precip, snow water) or None"""
    a=daily.get((L,m),{}).get(I+L*day); b=daily.get((L+1,m),{}).get(I+(L+1)*day)
    if a is None or b is None: return None
    return (a[0]+b[0], a[1]+b[1])
def dry(I,L,m):
    a=daily.get((L,m),{}).get(I+L*day)
    return None if a is None else a[0]<=1.0
def state(I,L):
    v=[win(I,L,m) for m in models]; v=[x for x in v if x]
    if len(v)<MINN: return None
    n=len(v); wet=sum(x[1]>=WET for x in v); wetp=sum(x[0]>=WET for x in v)
    cl=[]
    for k in (2,3):
        if L+k<=7:
            dd=[dry(I,L+k,m) for m in models]; dd=[x for x in dd if x is not None]
            if len(dd)>=MINN: cl.append(sum(dd)/len(dd))
    return dict(n=n,wet=wet,frac=wet/n,precip_frac=wetp/n,med=st.median(x[1] for x in v),clear=max(cl) if cl else None)
# ---- truth: station daily (report at 8 AM covers the 24 h before)
S={}
for r in csv.reader(open('../ysnow/y.csv')):
    if r[0]=='ID' or r[1]<'20231001': continue
    d=D(int(r[1][:4]),int(r[1][4:6]),int(r[1][6:])); S.setdefault(d,{})[r[2]]=int(r[3])
def snow(d):
    x=S.get(d)
    if x is None: return None
    if 'SNOW' in x: return x['SNOW']
    if x.get('PRCP')==0: return 0
    return None
def truth(Dw):
    a,b=snow(Dw+day),snow(Dw+2*day)
    if a is None or b is None: return None
    return a+b
# storms = runs of report days with snow, total >= 76 mm
storms=[]; cur=None
for d in sorted(S):
    s=snow(d)
    if s and s>0:
        if cur and (d-cur['last']).days<=1: cur['last']=d; cur['mm']+=s
        else:
            cur=dict(first=d,last=d,mm=s); storms.append(cur)
storms=[s for s in storms if s['mm']>=76]
cam={r['d']:(r['vis'],r['n']) for r in json.load(open('cam.json'))}
def clear_after(s):
    out=[]
    for k in range(0,4):
        d=(s['last']+k*day).isoformat()
        if d in cam and cam[d][1]>=6: out.append((k, round(cam[d][0]/cam[d][1],2)))
    return out
# ---- alerts
first=min(d for (l,m),v in daily.items() if l>=3 for d in v); last=max(d for (l,m),v in daily.items() if l>=3 for d in v)
def go(I,L,need_clear=True,twice=False):
    s=state(I,L)
    if not s or s['frac']<AGREE: return False
    if need_clear and not (s['clear'] is not None and s['clear']>=0.5): return False
    if twice:
        p=state(I-day,L+1) if L+1<=6 else None
        if not p or p['frac']<AGREE: return False
    return True
def alerts(need_clear,twice,leads=(2,3,4,5)):
    A={}
    d=first
    while d<=last:
        if d.month in (11,12,1,2,3,4):
            for L in leads:
                if go(d,L,need_clear,twice):
                    A.setdefault(d+L*day,[]).append((d,L))   # window start -> issue days
        d+=day
    return A
def episodes(A):
    eps=[]; 
    for w in sorted(A):
        if eps and (w-eps[-1]['w1']).days<=1: eps[-1]['w1']=w; eps[-1]['iss']+=A[w]
        else: eps.append(dict(w0=w,w1=w,iss=list(A[w])))
    return eps
def grade(ep):
    best=None; unk=False
    w=ep['w0']-day
    while w<=ep['w1']+day:
        t=truth(w)
        if t is None: unk=True
        elif best is None or t>best: best=t
        w+=day
    return best,unk
print('TS',TS,'models',models,'forecast days',first,'..',last)
print('\nSTORMS (station, 3 in or more):')
for s in storms:
    if s['first']<first+8*day: continue
    start=s['first']-day
    row=[]
    for L in (6,5,4,3,2,1):
        best=None
        for off in (-1,0,1):
            I=start+off*day-L*day
            x=state(I,L)
            if x and (best is None or x['frac']>best['frac']): best=x
        row.append(f"{L}d:{best['wet']}/{best['n']}" + ('c' if best['clear'] is not None and best['clear']>=0.5 else '') if best else f"{L}d:-")
    print(s['first'], 'to', s['last'], f"{s['mm']/25.4:.1f} in", ' '.join(row), 'clear after(day,share):',clear_after(s))
for name,nc,tw in (('A as live (agree + clear after)',True,False),('B agree only',False,False),('C agree twice in a row + clear',True,True)):
    A=alerts(nc,tw); eps=episodes(A)
    print(f'\nRULE {name}: {len(eps)} alerts')
    hit=small=false=unk=0
    for e in eps:
        best,u=grade(e)
        firstI=min(i for i,l in e['iss']); notice=(e['w0']-firstI).days
        if best is None: k='unknown (station gap)'; unk+=1
        elif best>=76: k='HIT'; hit+=1
        elif best>=25: k='small (1-3 in)'; small+=1
        else: k='FALSE'; false+=1
        print('  window',e['w0'],'-',e['w1'],'first said',firstI,f'({notice} d ahead)', k, f"{best/25.4:.1f} in" if best is not None else '', '(some days unknown)' if u and best is not None else '')
    # storms caught
    caught=[];
    for s in storms:
        if s['first']<first+8*day: continue
        start=s['first']-day
        c=[e for e in eps if e['w0']-2*day<=start<=e['w1']+2*day]
        caught.append((s['first'], max(((start-min(i for i,l in e['iss'])).days for e in c), default=None)))
    print('  hits',hit,'small',small,'false',false,'unknown',unk,'| storms caught (first report day, days of notice):',[(str(a),b) for a,b in caught])
