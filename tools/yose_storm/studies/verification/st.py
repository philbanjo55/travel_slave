import csv, gzip, datetime as dt, collections, sys
SRC='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm/'
D=dt.date; day=dt.timedelta(days=1)
def pd(s): return D(int(s[:4]),int(s[4:6]),int(s[6:8]))
def load(sid, keepflag=False):
    out=collections.defaultdict(dict)
    for r in csv.reader(gzip.open(SRC+'stations/'+sid+'.csv.gz','rt')):
        if r[0]=='ID': continue
        out[pd(r[1])][r[2]]=(int(r[3]),r[4],r[5],r[6])
    return out
VAL=load('USC00049855'); HET=load('USC00043939')
ERA={}
for r in csv.DictReader(gzip.open(SRC+'truth/era5_daily.csv.gz','rt')):
    ERA[D.fromisoformat(r['date'])]=r
if __name__=='__main__':
    a=D.fromisoformat(sys.argv[1]); b=D.fromisoformat(sys.argv[2])
    print('date        | VAL tmax tmin prcp snow snwd flags | HET tmax tmin prcp snow snwd | ERA tmax precip snowcm')
    d=a
    while d<=b:
        def f(S):
            x=S.get(d,{})
            def g(k,sc):
                v=x.get(k); return '   . ' if v is None else '%5.1f'%(v[0]/sc)
            fl=''.join(sorted({(v[1] or '')+(v[2] or '')+v[3] for v in x.values()}))
            return g('TMAX',10)+g('TMIN',10)+g('PRCP',10)+' '+g('SNOW',25.4)+g('SNWD',25.4)+' '+fl.ljust(4)
        e=ERA.get(d)
        print(d, '|', f(VAL), '|', f(HET), '|', (e['tmax_c'], e['era_precip_mm'], e['era_snow_cm']) if e else None)
        d+=day
