# my own reader of the stored forecast CSVs and station files (independent of chase.py except where stated)
import csv, gzip, glob, os, pickle, datetime as dt, collections
S='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm/'
HERE=os.path.dirname(os.path.abspath(__file__))
D=dt.date; day=dt.timedelta(1)
def pd(s): return D(int(s[:4]),int(s[4:6]),int(s[6:8]))
def load_fc(src):
    f=os.path.join(HERE,'cache','my_%s.pkl'%src)
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    F={}
    for fn in sorted(glob.glob(S+src+'/*.csv.gz')):
        with gzip.open(fn,'rt') as fh:
            rd=csv.reader(fh); hdr=next(rd); ix={k:i for i,k in enumerate(hdr)}
            vi=ix.get('value',ix.get('near'))
            for r in rd:
                m=F.setdefault(r[ix['init']],{}).setdefault(r[ix['member']],({}, {}))
                m[0 if r[ix['kind']]=='p' else 1][int(r[ix['hour']])]=float(r[vi])
    F={pd(k):v for k,v in F.items()}
    if src=='ecmwf':
        for i,mem in F.items():
            if i<D(2024,2,29):
                for P,T in mem.values():
                    for h in P: P[h]/=0.89
    os.makedirs(os.path.join(HERE,'cache'),exist_ok=True)
    pickle.dump(F,open(f,'wb'))
    return F
RATIO=[(-2,7.0),(-1,5.5),(0,5.3),(1,3.7),(2,1.5),(3,1.0),(4,0.67),(5,0.0)]
def ratio(t):
    if t<=-2: return 7.0
    for (a,ra),(b,rb) in zip(RATIO,RATIO[1:]):
        if t<=b: return ra+(rb-ra)*(t-a)/(b-a)
    return 0.0
def t_at(T,h):
    if h in T: return T[h]
    a,b=T.get(h-6),T.get(h+6)
    if a is not None and b is not None: return (a+b)/2
    return a if a is not None else b
def station(sid, drop_bad=True):
    out={}
    for r in csv.reader(gzip.open(S+'stations/'+sid+'.csv.gz','rt')):
        if r[0]=='ID' or r[4]=='P' or r[5] or r[1]<'19991001': continue
        out.setdefault(pd(r[1]),{})[r[2]]=int(r[3])
    if drop_bad and sid=='USC00049855':
        for k in range(13): out.pop(D(2024,1,2)+k*day,None)
    return out
def snow1(S_,d):
    x=S_.get(d)
    if x is None: return None
    if 'SNOW' in x:
        s=x['SNOW']/25.4
        if s>=2.99 and 'PRCP' in x and x['PRCP']/10*25<x['SNOW']: return None
        if s==0 and 'SNWD' in x and 'SNWD' in S_.get(d-day,{}): s=max(0.0,(x['SNWD']-S_[d-day]['SNWD'])/25.4)
        return s
    if 'SNWD' in x and 'SNWD' in S_.get(d-day,{}): return max(0.0,(x['SNWD']-S_[d-day]['SNWD'])/25.4)
    if x.get('PRCP')==0: return 0.0
    return None
def auc(score,y):
    pos=[s for s,t in zip(score,y) if t]; neg=[s for s,t in zip(score,y) if not t]
    if not pos or not neg: return float('nan')
    w=0.0
    for p in pos:
        for n in neg: w+= 1.0 if p>n else (0.5 if p==n else 0.0)
    return w/(len(pos)*len(neg))
