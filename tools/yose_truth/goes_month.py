"""GOES-West Clear Sky Mask (ABI-L2-ACMC) at six Yosemite rim points, one file per daylight UTC hour.
usage: python3 -I goes_month.py YYYY-MM out.csv dl_dir [max_hours]
Writes CSV rows source,at,value,extra_json (source goes_rims; value = share of good-quality points cloudy).
Resumable: hours already in out.csv are skipped. Days Dec-Mar only are expected; any month works."""
import sys, os, re, math, time, json, csv, subprocess, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import threading
import numpy as np, netCDF4 as N
NCLOCK=threading.Lock()  # netCDF4/HDF5 is not thread-safe: downloads run in parallel, reads one at a time
PTS={'half_dome':(37.7459,-119.5332),'el_cap':(37.7340,-119.6377),'sentinel':(37.7230,-119.5844),
     'glacier_pt':(37.7310,-119.5740),'yosemite_pt':(37.7570,-119.5870),'cathedral':(37.7147,-119.6369)}
def sun_alt(t, lat, lng):
    jd=(t-dt.datetime(2000,1,1,12,tzinfo=dt.timezone.utc)).total_seconds()/86400.0
    g=math.radians((357.529+0.98560028*jd)%360); q=(280.459+0.98564736*jd)%360
    L=math.radians((q+1.915*math.sin(g)+0.020*math.sin(2*g))%360); e=math.radians(23.439-0.00000036*jd)
    dec=math.asin(math.sin(e)*math.sin(L)); ra=math.degrees(math.atan2(math.cos(e)*math.sin(L),math.cos(L)))
    gmst=(18.697374558+24.06570982441908*jd)%24; ha=math.radians(gmst*15+lng-ra); la=math.radians(lat)
    return math.degrees(math.asin(math.sin(la)*math.sin(dec)+math.cos(la)*math.cos(dec)*math.cos(ha)))
def curl(url, out=None):
    for k in range(6):
        cmd=['curl','-s','-w','%{http_code}','--max-time','180']+(['-o',out] if out else [])+[url]
        r=subprocess.run(cmd,capture_output=True,text=True); code=r.stdout[-3:]
        if code=='200': return r.stdout[:-3]
        if code in ('429','500','502','503','000'): time.sleep(5*2**k); continue
        raise RuntimeError(f'{code} {url}')
    raise RuntimeError('gave up '+url)
def listday(sat, y, doy):
    keys=[]; tok=None
    while True:
        u=f'https://noaa-goes{sat}.s3.amazonaws.com/?list-type=2&prefix=ABI-L2-ACMC/{y}/{doy:03d}/'
        if tok: u+='&continuation-token='+tok.replace('+','%2B').replace('/','%2F').replace('=','%3D')
        t=curl(u); keys+=re.findall(r'<Key>([^<]+)</Key>',t)
        m=re.search(r'<NextContinuationToken>([^<]+)<',t)
        if not m: return keys
        tok=m.group(1)
def fixgrid(p, lat, lon):
    a=p.getncattr('semi_major_axis'); b=p.getncattr('semi_minor_axis'); H=p.getncattr('perspective_point_height')+a
    l0=math.radians(p.getncattr('longitude_of_projection_origin')); e2=(a*a-b*b)/(a*a)
    phi=math.radians(lat); lam=math.radians(lon)
    pc=math.atan((b*b)/(a*a)*math.tan(phi)); rc=b/math.sqrt(1-e2*math.cos(pc)**2)
    sx=H-rc*math.cos(pc)*math.cos(lam-l0); sy=-rc*math.cos(pc)*math.sin(lam-l0); sz=rc*math.sin(pc)
    return math.asin(-sy/math.sqrt(sx*sx+sy*sy+sz*sz)), math.atan(sz/sx)
def readfile(path):
  with NCLOCK:
    d=N.Dataset(path); d.set_auto_mask(False)
    p=d['goes_imager_projection']
    xs=np.asarray(d['x'][:],dtype=float); ys=np.asarray(d['y'][:],dtype=float)  # netCDF4 applies scale_factor itself
    res={}
    for k,(la,lo) in PTS.items():
        x,y=fixgrid(p,la,lo); i=int(np.argmin(abs(ys-y))); j=int(np.argmin(abs(xs-x)))
        res[k]=dict(bcm=int(d['BCM'][i,j]),acm=int(d['ACM'][i,j]),dqf=int(d['DQF'][i,j]))
    d.close(); return res
def main():
    month, out, DL = sys.argv[1], sys.argv[2], sys.argv[3]
    maxh=int(sys.argv[4]) if len(sys.argv)>4 else 10**9
    os.makedirs(DL,exist_ok=True); os.makedirs(os.path.dirname(out) or '.',exist_ok=True)
    y,m=map(int,month.split('-')); d=dt.date(y,m,1)
    end=min((dt.date(y+(m==12),m%12+1,1)-dt.timedelta(days=1)), dt.datetime.now(dt.timezone.utc).date()-dt.timedelta(days=1))
    have=set()
    if os.path.exists(out):
        for r in csv.reader(open(out)): have.add(r[1])
    else:
        with open(out,'w',newline='') as f: csv.writer(f).writerow(['source','at','value','extra'])
    cands=[]
    while d<=end:  # local (Pacific) day: UTC 13..23 of d and 0..3 of d+1
        for h in list(range(13,24))+list(range(24,28)):
            t=dt.datetime(d.year,d.month,d.day,tzinfo=dt.timezone.utc)+dt.timedelta(hours=h)
            if sun_alt(t+dt.timedelta(minutes=3),37.74,-119.59)>3: cands.append(t)
        d+=dt.timedelta(days=1)
    cands=[t for t in cands if t.isoformat() not in have][:maxh]
    lists={}
    def keyfor(t):
        sat=18 if t.date()>=dt.date(2023,1,4) else 17
        k=(sat,t.year,t.timetuple().tm_yday)
        if k not in lists: lists[k]=listday(*k)
        best=None
        for key in lists[k]:
            mm=re.search(r'_s\d{7}(\d{2})(\d{2})',key)
            if mm and int(mm.group(1))==t.hour and int(mm.group(2))<=15 and (best is None or key<best): best=key
        return sat,best
    def job(t):
        sat,key=keyfor(t)
        if not key: return None
        fn=key.split('/')[-1]; path=os.path.join(DL,fn)
        try:
            curl(f'https://noaa-goes{sat}.s3.amazonaws.com/{key}',path); res=readfile(path)
        except Exception as e:
            print('ERR',t,e,flush=True); return None
        finally:
            if os.path.exists(path): os.remove(path)
        good=[v['bcm'] for v in res.values() if v['dqf']==0 and v['bcm'] in (0,1)]
        val=round(sum(good)/len(good),4) if good else ''
        return ['goes_rims',t.isoformat(),val,json.dumps(dict(points=res,file=fn,n_good=len(good),sat=f'G{sat}'),separators=(',',':'))]
    for t in sorted(set((c.year,c.timetuple().tm_yday) for c in cands)): pass
    n=0; miss=0
    with ThreadPoolExecutor(3) as ex, open(out,'a',newline='') as f:
        w=csv.writer(f)
        for r in ex.map(job,cands):
            if r: w.writerow(r); n+=1
            else: miss+=1
            if (n+miss)%50==0: f.flush(); print(month,n,miss,flush=True)
    print('done',month,'rows',n,'missing',miss,flush=True)
if __name__=='__main__': main()
