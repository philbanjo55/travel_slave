import csv, gzip, collections, datetime as dt, sys
S='/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm/'
def load(sid):
    out=collections.defaultdict(dict); fl=collections.defaultdict(dict)
    for r in csv.reader(gzip.open(S+'stations/'+sid+'.csv.gz','rt')):
        if r[0]=='ID': continue
        d=dt.date(int(r[1][:4]),int(r[1][4:6]),int(r[1][6:8]))
        out[d][r[2]]=int(r[3]); fl[d][r[2]]=(r[4],r[5],r[6],r[7])
    return out,fl
V,VF=load('USC00049855'); H,HF=load('USC00043939')
ERA={}
for r in csv.DictReader(gzip.open(S+'truth/era5_daily.csv.gz','rt')):
    ERA[dt.date.fromisoformat(r['date'])]=r
if __name__=='__main__':
    a=dt.date.fromisoformat(sys.argv[1]); b=dt.date.fromisoformat(sys.argv[2])
    print('date       | VAL tmax tmin tobs prcp snow snwd flags | HET tmax tmin prcp snow snwd | ERA tmax precip snowcm')
    d=a
    while d<=b:
        v=V.get(d,{}); h=H.get(d,{}); e=ERA.get(d,{})
        f=lambda x,k,s=10: ('%6.1f'%(x[k]/s)) if k in x else '     .'
        fl=''.join(sorted({VF[d][k][2] for k in VF.get(d,{})}))+'/'+''.join(sorted({VF[d][k][1] for k in VF.get(d,{}) if VF[d][k][1]}))
        print(d, '|', f(v,'TMAX'),f(v,'TMIN'),f(v,'TOBS'),f(v,'PRCP'),f(v,'SNOW',25.4),f(v,'SNWD',25.4),fl,'|',f(h,'TMAX'),f(h,'TMIN'),f(h,'PRCP'),f(h,'SNOW',25.4),f(h,'SNWD',25.4),'|',e.get('tmax_c'),e.get('era_precip_mm'),e.get('era_snow_cm'))
        d+=dt.timedelta(1)
