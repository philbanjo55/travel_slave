import csv,gzip,os,datetime as dt
T=os.environ['S']+'/bl_wt/tools/yose_storm'
E={r['date']:float(r['era_precip_mm']or 0) for r in csv.DictReader(gzip.open(T+'/truth/era5_daily.csv.gz','rt'))}
def corr(a,b):
    n=len(a);ma=sum(a)/n;mb=sum(b)/n
    return sum((x-ma)*(y-mb) for x,y in zip(a,b))/(sum((x-ma)**2 for x in a)*sum((y-mb)**2 for y in b))**.5
for sid in('USC00049855','USC00043939'):
    P={r[1]:int(r[3])/10 for r in csv.reader(gzip.open(T+'/stations/'+sid+'.csv.gz','rt')) if r[2]=='PRCP' and not r[4] and not r[5] and r[1][4:6] in('11','12','01','02','03')}
    for era in((1999,2006),(2006,2012),(2012,2019),(2019,2027)):
        o=[]
        for lag in(-2,-1,0,1):
            a=[];b=[]
            for k,v in P.items():
                d=dt.date(int(k[:4]),int(k[4:6]),int(k[6:]))
                if not era[0]<=d.year<era[1]:continue
                e=E.get(str(d+dt.timedelta(lag)))
                if e is not None:a.append(v);b.append(e)
            o.append('%+d:%.2f'%(lag,corr(a,b)))
        print(sid,era,len(a),o)
