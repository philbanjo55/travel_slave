"""When does the last file of each run land on the host? (object Last-Modified; read-only HEAD requests)"""
import urllib.request, datetime as dt, email.utils, json, statistics
EC = 'https://storage.googleapis.com/ecmwf-open-data'; GE = 'https://noaa-gefs-pds.s3.amazonaws.com'
def lm(url):
    try:
        req = urllib.request.Request(url, method='HEAD')
        with urllib.request.urlopen(req, timeout=30) as r:
            return email.utils.parsedate_to_datetime(r.headers['Last-Modified'])
    except Exception as e:
        return None
today = dt.date(2026, 12, 23); out = {}
for back in range(1, 31):
    d = today - dt.timedelta(days=back); init = d.strftime('%Y%m%d')
    for cyc in (0, 12):
        c = '%02d' % cyc; base = dt.datetime.combine(d, dt.time(cyc), dt.timezone.utc)
        for name, url in (('ecmwf', f'{EC}/{init}/{c}z/ifs/0p25/enfo/{init}{c}0000-240h-enfo-ef.index'), ('gefs', f'{GE}/gefs.{init}/{c}/atmos/pgrb2ap5/gep30.t{c}z.pgrb2a.0p50.f240.idx')):
            t = lm(url)
            out.setdefault((name, cyc), []).append(None if t is None else round((t - base).total_seconds() / 3600, 2))
for (name, cyc), v in sorted(out.items()):
    ok = sorted(x for x in v if x is not None)
    need = 12.12 if cyc == 0 else 5.5       # 12:07 UTC for the 00 UTC run; 17:30 UTC (12:30 PM Eastern) for the 12 UTC run
    print(f'{name} {cyc:02d} UTC run: last file lands {ok[0]:.1f} to {ok[-1]:.1f} h after the run time (median {statistics.median(ok):.1f}, {len(ok)} of {len(v)} days found); later than the read time ({need} h) on {sum(x > need for x in ok)} days; values {ok[-5:]}')
json.dump({f'{k[0]}_{k[1]}': v for k, v in out.items()}, open('upload_times.json', 'w'))
