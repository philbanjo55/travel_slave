import sys,os,csv,gzip,json,datetime as dt
S=os.environ['S']; T=S+'/bl_wt/tools/yose_storm'
sys.argv=['x','x']; sys.path.insert(0,T); os.environ['STRICT']='1'
import chase as C
day=C.day
DS="2000-02-21, 2001-02-07, 2001-11-23, 2002-12-13, 2005-01-05, 2005-02-17, 2006-02-26, 2007-02-20, 2007-03-25, 2008-02-01, 2009-02-07, 2009-03-20, 2010-11-18, 2010-12-27, 2011-02-14, 2011-02-23, 2012-03-15, 2012-12-20, 2017-01-17, 2017-03-03, 2018-02-27, 2019-02-01, 2019-11-25, 2021-12-11, 2022-12-07, 2023-03-03, 2023-03-27, 2024-02-28, 2025-03-11".split(', ')
RAW={}
for sid,k in(('USC00049855','V'),('USC00043939','H')):
    for r in csv.reader(gzip.open(T+'/stations/'+sid+'.csv.gz','rt')):
        if r[0]=='ID':continue
        RAW.setdefault(k,{}).setdefault(r[1],{})[r[2]]=(int(r[3]),r[4],r[5],r[7])
def f(k,d):
    x=RAW[k].get(d.strftime('%Y%m%d'),{})
    o=''
    for e,s in(('SNOW',25.4),('SNWD',25.4),('PRCP',254.),('TMAX',None),('TMIN',None)):
        if e in x:
            v,m,q,ob=x[e]; o+='%6s%s'%(('%.1f'%(v/s) if e!='PRCP' else '%.2f'%(v/s)) if s else '%d'%round(v/10*1.8+32),(m or '')+('!'+q if q else ''))
        else:o+='     -'
    return o+' '+(x.get('SNOW') or x.get('PRCP') or('','','','--'))[3]
E={r['date']:r for r in csv.DictReader(gzip.open(T+'/truth/era5_daily.csv.gz','rt'))}
print('report date row: SNOW SNWD PRCP TMAX TMIN obs | Hetch | era: low9-15 mid tot p9-16mm pday sun tmax| cam | clear strictprize')
for s in DS:
    D=dt.date.fromisoformat(s); print('\n=====',s)
    for n in range(-1,10):
        d=D+n*day; e=E.get(str(d),{})
        c=C.CAM.get(d)
        print('%+d %s V%s | H%s | %5s %5s %5s p%5s day%5s sun%5s %5s| %s | %s %s'%(n,str(d)[5:],f('V',d),f('H',d),e.get('low_cloud_9_15'),e.get('mid_cloud_9_15'),e.get('total_cloud_9_15'),e.get('precip_9_16_mm'),e.get('era_precip_mm'),e.get('sun_share'),e.get('tmax_c'),c,C.clear(d),C.payoff_strict(d)))
