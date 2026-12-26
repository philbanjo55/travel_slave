# own reader and grader, no project code
import gzip,csv,json,datetime as dt
D=dt.date; day=dt.timedelta(days=1)
R='/tmp/claude-0/s/812067163339/scratchpad/bl_wt/tools/yose_storm/'
B='/tmp/claude-0/s/812067163339/scratchpad/ecr_check_b/ct/'
def rd(s):
    o={}
    for l in csv.reader(gzip.open(R+'stations/%s.csv.gz'%s,'rt')):
        if l[0]=='ID': continue
        d=D(int(l[1][:4]),int(l[1][4:6]),int(l[1][6:8])); o.setdefault(d,{})[l[2]]=(int(l[3]),l[4],l[5],l[7])
    return o
V=rd('USC00049855'); H=rd('USC00043939')
def g(S,d,e):
    x=S.get(d,{}).get(e)
    return None if x is None or x[2] or x[1]=='P' else x[0]
def sn(S,d):
    """raw reading: snowfall in; falls back on depth change"""
    s=g(S,d,'SNOW'); p=g(S,d,'PRCP'); a=g(S,d,'SNWD'); b=g(S,d-day,'SNWD')
    dep=None if a is None or b is None else max(0,(a-b)/25.4)
    if s is not None:
        s/=25.4
        if s>=2.99 and p is not None and p*2.5<s*25.4: return None
        if s==0 and dep: return dep
        return s
    if dep is not None: return dep
    if p==0: return 0.
    return None
def snow(d):
    if not D(2024,1,2)<=d<=D(2024,1,14):
        v=sn(V,d)
        if v is not None: return v,'V'
    h=sn(H,d); return (h,'H') if h is not None else (None,'-')
ERA={D.fromisoformat(r['date']):r for r in csv.DictReader(gzip.open(R+'truth/era5_daily.csv.gz','rt'))}
OPEN={D.fromisoformat(r['date']):r for r in csv.DictReader(gzip.open(R+'truth/camera_open_daily.csv.gz','rt'))}
LAB={D.fromisoformat(r['date']):r for r in csv.DictReader(open(B+'camera_truth/merged_all_r3.csv'))}
OLD={D.fromisoformat(r['date']):r for r in csv.DictReader(open(B+'camera_truth/merged_all.csv'))}
CL=[(D.fromisoformat(r['from']),D.fromisoformat(r['to'])) for r in csv.DictReader(open(R+'truth/closures.csv'))]
shut=lambda d:any(a<=d<=b for a,b in CL)
def eclear(d):
    e=ERA.get(d); return None if e is None else float(e['low_cloud_9_15'])<=50 and float(e['precip_9_16_mm'])<=1
def clear(d):
    c=eclear(d)
    return False if c and d in OPEN and OPEN[d]['open']!='1' else c
def prize(d):
    c=clear(d)
    if not c: return c
    a,_=snow(d); b,_=snow(d-day)
    if a is None and b is None: return None
    t=(a or 0)+(b or 0)
    if t<2.99: return None if None in(a,b) else False
    return True if a else (None if clear(d-day) is None else not clear(d-day))
f=lambda x:'  . ' if x is None else '%4.1f'%x
def line(d):
    e=ERA[d]; o=OPEN.get(d); l=LAB.get(d); p=lambda S:(lambda x:'  .  ' if x is None else '%5.1f'%(x/10))(g(S,d,'PRCP')); q=lambda S:(lambda x:' . ' if x is None else '%3.0f'%(x/25.4))(g(S,d,'SNWD'))
    s,w=snow(d)
    c='nolabel' if l is None else f"{l['usable']}|{l['sky_am']}/{l['sky_noon']}|cl {l['cliffs_am']}|gr {l['ground']}|tr {l['trees_am']}/{l['trees_noon']}|P={l['prize']}({l['prize_votes']})"
    return f"{d} V {f(sn(V,d))} dep{q(V)} pr{p(V)} | H {f(sn(H,d))} dep{q(H)} pr{p(H)} | use {f(s)}{w} | lowcl {float(e['low_cloud_9_15']):5.1f} pm {float(e['precip_9_16_mm']):4.1f} | open {'-' if o is None else o['visible']+'/'+o['frames']+'='+o['open']} | {'CLEAR' if clear(d) else '     '} {'PRIZE' if prize(d) else '?' if prize(d) is None else ''} {'SHUT' if shut(d) else ''} | {c}"
