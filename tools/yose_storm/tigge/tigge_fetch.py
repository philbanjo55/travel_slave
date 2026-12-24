import os
#!/usr/bin/env python3
"""Past ECMWF ensemble forecasts (TIGGE archive, ECMWF Data Store dataset `tigge-forecasts`) at the grid point by
Yosemite Valley, winters 2015-16 .. 2021-22, written in the same CSV shape as tools/yose_storm/ens_fetch.py:

    out/YYYY-MM.csv.gz : init,member,kind,hour,value
      kind p = precipitation in mm over the 6 hours ENDING at `hour` (differences of the run's running total)
      kind t = 850 hPa temperature in K at `hour`
      member 0 = the control run, 1..50 = the perturbed runs; init = YYYYMMDD of the 00 UTC run

Commands (all safe to run again and again; everything is remembered in state.json):
    python3 tigge_fetch.py plan            list the monthly jobs (35 months x 4 requests each) and where each stands
    python3 tigge_fetch.py submit [n]      submit the requests of the next n months (default: as many as the queue cap allows)
    python3 tigge_fetch.py collect         download + decode what has finished, write out/YYYY-MM.csv.gz
    python3 tigge_fetch.py status          one line per month + the live queue
    python3 tigge_fetch.py test YYYY-MM-DD one single day as its own job (writes out/test_YYYY-MM-DD.csv.gz)
    python3 tigge_fetch.py decode <name>   decode a month again from the kept GRIB files (after changing LAT/LON)

No key handling: the environment's network proxy adds the account key to requests to ecds.ecmwf.int.
Needs: pip install eccodes numpy.
"""
import sys, os, json, gzip, time, calendar, hashlib, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
API = 'https://ecds.ecmwf.int/api/retrieve/v1'
PROC = API + '/processes/tigge-forecasts/execution'
STATE = os.path.join(HERE, 'state.json')
RAW = os.path.join(HERE, 'raw')
OUT = os.path.join(HERE, 'out')

# the place read from each field: the same spot ens_fetch.py reads (the valley); the nearest point of the model's own grid is used
LAT, LON = 37.7456, -119.5936
# TIGGE is served on the model's own grid (no regridding), so a single point cannot be asked for: a small box instead.
# north, west, south, east. It holds the valley and 37.5 N 119.5 W, and at least one point of every ECMWF grid of 2015-2022.
AREA = [38.0, -120.0, 37.25, -119.25]
WINTERS = range(2015, 2022)                      # winter 2015-16 .. 2021-22
TP_STEPS = list(range(6, 241, 6))                # running total of precipitation
T_STEPS = list(range(24, 229, 12))               # 850 hPa temperature
PARTS = {                                        # one request each: the service takes one forecast type and one level type per request
    'pf_sfc': dict(forecast_type='perturbed_forecast', level_type='single_level', variable=['total_precipitation'], steps=TP_STEPS),
    'pf_pl': dict(forecast_type='perturbed_forecast', level_type='pressure', variable=['temperature'], level_value=['850_hpa'], steps=T_STEPS),
    'cf_sfc': dict(forecast_type='control_forecast', level_type='single_level', variable=['total_precipitation'], steps=TP_STEPS),
    'cf_pl': dict(forecast_type='control_forecast', level_type='pressure', variable=['temperature'], level_value=['850_hpa'], steps=T_STEPS),
}
MAX_ACTIVE = 2          # the service allows 2 of a user's requests in its queue for this dataset; a third is rejected (measured 24 Dec 2026)
MAX_TRIES = 3           # a request that failed is submitted again at most this many times


# ---------- small helpers ----------
def now(): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def http(method, url, body=None, tries=4):
    """-> (status, parsed json or text). Never sends a key: the proxy adds it."""
    last = None
    for k in range(tries):
        hd = {'Content-Type': 'application/json'} if body is not None else {}
        # in this project's cloud sessions the network proxy adds the key; on GitHub Actions it comes from the secret ECDS_KEY
        if os.environ.get('ECDS_KEY') and urllib.parse.urlparse(url).hostname == 'ecds.ecmwf.int': hd['PRIVATE-TOKEN'] = os.environ['ECDS_KEY']
        req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None, headers=hd)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                t = r.read().decode()
                return r.status, (json.loads(t) if t else None)
        except urllib.error.HTTPError as e:
            t = e.read().decode(errors='replace')
            try: t = json.loads(t)
            except Exception: pass
            if e.code in (429, 502, 503, 504) and k < tries - 1:
                time.sleep(float(e.headers.get('Retry-After') or 0) or 10 * (k + 1)); last = (e.code, t); continue
            return e.code, t
        except Exception as e:
            last = (0, repr(e)); time.sleep(5 * (k + 1))
    return last


def load():
    if os.path.exists(STATE):
        with open(STATE) as f: return json.load(f)
    return {'version': 1, 'requests': {}, 'months': {}, 'notes': []}


def save(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w') as f: json.dump(st, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def months():
    out = []
    for w in WINTERS:
        out += [(w, 11), (w, 12), (w + 1, 1), (w + 1, 2), (w + 1, 3)]
    return ['%04d-%02d' % m for m in out]


def job_days(name):
    """name = 'YYYY-MM' (every day of the month) or 'test_YYYY-MM-DD' (that day) -> (year, month, [days])"""
    if name.startswith('test_'):
        y, m, d = name[5:].split('-'); return y, m, [d]
    y, m = name.split('-')
    return y, m, ['%02d' % d for d in range(1, calendar.monthrange(int(y), int(m))[1] + 1)]


def request_for(name, part):
    y, m, days = job_days(name)
    p = PARTS[part]
    inp = {'origin': 'ecmwf', 'year': y, 'month': m, 'day': days if len(days) > 1 else days[0], 'time': '00:00',
           'level_type': p['level_type'], 'variable': p['variable'], 'forecast_type': p['forecast_type'],
           'leadtime_hour': [str(s) for s in p['steps']], 'data_format': 'grib', 'area': AREA}
    if 'level_value' in p: inp['level_value'] = p['level_value']
    return inp


def ensure(st, name):
    for part in PARTS:
        st['requests'].setdefault(name + '/' + part, {'job': name, 'part': part, 'status': 'planned', 'tries': 0})
    st['months'].setdefault(name, {'done': False})


def active_at_service():
    """our requests queued or running at the service, whoever submitted them -> (count or None, queue notes)"""
    code, d = http('GET', API + '/jobs?limit=100&status=accepted&status=running&qos=true')
    if code != 200: return None, 'job list answered %s' % code
    notes = []
    for j in d.get('jobs', []):
        for lim in ((j.get('metadata') or {}).get('qos') or {}).get('status', {}).get('limit', []) or []:
            s = '%s (running %s, queued %s)' % (str(lim.get('info', '')).strip('"'), lim.get('running'), lim.get('queued'))
            if s not in notes: notes.append(s)
    return len(d.get('jobs', [])), notes


# ---------- commands ----------
def cmd_plan(st):
    for name in months(): ensure(st, name)
    save(st)
    print('%d monthly jobs, %d requests each (%s); area %s; 00 UTC runs; tp steps %d..%d /6, t850 steps %d..%d /12' % (
        len(months()), len(PARTS), ', '.join(PARTS), AREA, TP_STEPS[0], TP_STEPS[-1], T_STEPS[0], T_STEPS[-1]))
    cmd_status(st, live=False)


def cmd_submit(st, n=None, names=None):
    for name in months(): ensure(st, name)
    act, notes = active_at_service()
    if act is None:
        print('cannot read the queue (%s): nothing submitted' % notes); return
    todo = []
    for name in (names or [k for k in st['months'] if k.startswith('test_')] + months()):
        if st['months'][name].get('done'): continue
        parts = [name + '/' + p for p in PARTS if st['requests'][name + '/' + p]['status'] in ('planned', 'failed', 'expired')
                 and st['requests'][name + '/' + p]['tries'] < MAX_TRIES]
        if parts: todo.append((name, parts))
    if n is not None: todo = todo[:n]
    # a one-day test that is not finished cleanly holds the months back: its requests go first, and months wait for its file
    bad = [k for k, m in st['months'].items() if k.startswith('test_') and (not m.get('done') or m.get('short_days'))]
    if bad and not names:
        held = [x for x in todo if not x[0].startswith('test_')]
        todo = [x for x in todo if x[0].startswith('test_')]
        if held: print('months wait until the test %s is written with every row (%d months held)' % (', '.join(bad), len(held)))
    sent = 0
    for name, parts in todo:
        if act + len(parts) > MAX_ACTIVE:
            print('queue cap: %d of ours already at the service, cap %d: stopping before %s' % (act, MAX_ACTIVE, name)); break
        stop = False
        for key in parts:
            r = st['requests'][key]
            inp = request_for(r['job'], r['part'])
            code, d = http('POST', PROC, {'inputs': inp})
            if code not in (200, 201) or not isinstance(d, dict) or 'jobID' not in d:
                msg = json.dumps(d)[:600] if not isinstance(d, str) else d[:600]
                print('%s: refused (%s) %s' % (key, code, msg))
                st['notes'].append({'at': now(), 'key': key, 'refused': code, 'detail': msg}); stop = True; break
            r.update(status='submitted', job_id=d['jobID'], submitted_at=now(), tries=r['tries'] + 1, request=inp)
            for k in ('error', 'finished_at', 'started_at'): r.pop(k, None)
            save(st); act += 1; sent += 1
            print('%s: submitted %s' % (key, d['jobID']))
        if stop: break
    print('submitted %d requests; ours at the service now: %d (cap %d)' % (sent, act, MAX_ACTIVE))
    for s in notes: print('  queue:', s)


def download(url, dest, size=None, checksum=None):
    tmp = dest + '.part'
    for k in range(4):
        try:
            h = hashlib.md5(); n = 0
            with urllib.request.urlopen(urllib.request.Request(url), timeout=300) as r, open(tmp, 'wb') as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b); h.update(b); n += len(b)
            if size is not None and n != size: raise IOError('size %d, expected %d' % (n, size))
            if checksum and len(checksum) == 32 and h.hexdigest() != checksum: raise IOError('checksum differs')
            os.replace(tmp, dest); return n
        except Exception as e:
            err = repr(e); time.sleep(5 * (k + 1))
    raise IOError('download failed: ' + err)


def cmd_collect(st):
    os.makedirs(RAW, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    # a downloaded file that is no longer on this machine (a fresh runner) is fetched again while the service still holds the result
    for key, r in st['requests'].items():
        if r.get('status') == 'downloaded' and not st['months'].get(key.split('/')[0], {}).get('done') and not os.path.exists(os.path.join(HERE, r.get('raw', ''))):
            r['status'] = 'submitted'
    for key, r in sorted(st['requests'].items()):
        if r['status'] != 'submitted': continue
        code, d = http('GET', API + '/jobs/' + r['job_id'])
        if code == 404:
            r.update(status='expired', error='the service no longer knows this job'); save(st); print(key, 'expired'); continue
        if code != 200:
            print('%s: status answered %s' % (key, code)); continue
        r['service_status'] = d.get('status'); r['started_at'] = d.get('started'); r['finished_at'] = d.get('finished')
        if d.get('status') == 'failed':
            c2, res = http('GET', API + '/jobs/' + r['job_id'] + '/results')
            r.update(status='failed', error=(res.get('traceback') or res.get('detail') or json.dumps(res)) if isinstance(res, dict) else str(res))
            r['error'] = r['error'][-1500:]
            save(st); print('%s: FAILED at the service: %s' % (key, r['error'].strip().splitlines()[-1][:200])); continue
        if d.get('status') == 'rejected':
            # not an error of the request: the queue was full ("Maximum number queued requests for this dataset has been
            # reached. Please configure your scripts to request data sequentially"). Back to planned, the try is not counted.
            c2, res = http('GET', API + '/jobs/' + r['job_id'] + '/results')
            why = (res.get('traceback') or res.get('detail') or '') if isinstance(res, dict) else str(res)
            r.update(status='planned', tries=max(0, r['tries'] - 1), last_rejection={'at': now(), 'job_id': r['job_id'], 'why': why[:300]})
            save(st); print('%s: rejected by the service (%s): will be submitted again' % (key, why.strip()[:160])); continue
        if d.get('status') in ('dismissed', 'deleted'):
            r.update(status='failed', error='job ' + d['status']); save(st); print(key, d['status']); continue
        if d.get('status') != 'successful':
            save(st); continue
        c2, res = http('GET', API + '/jobs/' + r['job_id'] + '/results')
        if c2 != 200:
            if c2 in (404, 410): r.update(status='expired', error='result gone (%s)' % c2)
            save(st); print('%s: result answered %s' % (key, c2)); continue
        a = res['asset']['value']
        dest = os.path.join(RAW, key.replace('/', '_') + '.grib')
        try:
            n = download(a['href'], dest, a.get('file:size'), a.get('file:checksum'))
        except Exception as e:
            print('%s: %s' % (key, e)); continue
        r.update(status='downloaded', raw=os.path.relpath(dest, HERE), bytes=n, collected_at=now())
        save(st); print('%s: downloaded %d bytes' % (key, n))
    for name, m in sorted(st['months'].items()):
        if m.get('done'): continue
        rs = [st['requests'][name + '/' + p] for p in PARTS]
        if all(r['status'] == 'downloaded' for r in rs):
            try:
                info = decode(name, [os.path.join(HERE, r['raw']) for r in rs])
            except Exception as e:
                m['error'] = repr(e); save(st); print('%s: decode failed: %r' % (name, e)); continue
            m.update(done=True, written_at=now(), **info); m.pop('error', None)
            save(st); print('%s: wrote %s (%d rows, %d days%s)' % (name, info['file'], info['rows'], info['days'],
                                                                 ', SHORT DAYS: %s' % info['short_days'] if info['short_days'] else ''))
    cmd_status(st, live=False)


def decode(name, files):
    """GRIB files of one job -> out/<name>.csv.gz. Returns counts."""
    import eccodes as ec
    import numpy as np
    y, mth, days = job_days(name)
    want = {y + mth + d for d in days}
    tot = {}; trow = {}; grids = {}; idx_cache = {}
    for path in files:
        with open(path, 'rb') as f:
            while True:
                g = ec.codes_grib_new_from_file(f)
                if g is None: break
                try:
                    init = str(ec.codes_get(g, 'dataDate'))
                    if ec.codes_get(g, 'dataTime') != 0 or init not in want:
                        raise ValueError('field of run %s %04d does not belong in %s' % (init, ec.codes_get(g, 'dataTime'), name))
                    sn = ec.codes_get(g, 'shortName'); step = int(ec.codes_get(g, 'endStep'))
                    mem = int(ec.codes_get(g, 'perturbationNumber')) if ec.codes_get(g, 'dataType') == 'pf' else 0
                    sig = (ec.codes_get(g, 'gridType'), ec.codes_get(g, 'numberOfDataPoints'),
                           round(ec.codes_get(g, 'latitudeOfFirstGridPointInDegrees'), 4), round(ec.codes_get(g, 'longitudeOfFirstGridPointInDegrees'), 4))
                    if sig not in idx_cache:
                        la = ec.codes_get_array(g, 'latitudes'); lo = ec.codes_get_array(g, 'longitudes')
                        lo = np.where(lo > 180, lo - 360, lo)
                        d = 6371.0 * np.sqrt(np.radians(la - LAT) ** 2 + (np.cos(np.radians(LAT)) * np.radians(lo - LON)) ** 2)
                        i = int(np.argmin(d))
                        if d[i] > 60: raise ValueError('nearest grid point is %.0f km away' % d[i])
                        idx_cache[sig] = i
                        try: nn = ec.codes_get(g, 'N')
                        except Exception: nn = None
                        grids[init[:6] + ' ' + sig[0] + (' N%s' % nn if nn else '')] = {'lat': round(float(la[i]), 4), 'lon': round(float(lo[i]), 4), 'km_from_valley': round(float(d[i]), 1), 'points_in_box': int(sig[1]), 'first_init': init}
                    v = float(ec.codes_get_array(g, 'values')[idx_cache[sig]])
                    if sn == 'tp':
                        if ec.codes_get(g, 'units') not in ('kg m**-2', 'mm'): raise ValueError('precipitation unit %s' % ec.codes_get(g, 'units'))
                        if int(ec.codes_get(g, 'startStep')) != 0: raise ValueError('precipitation is not a running total from hour 0')
                        tot[(init, mem, step)] = v
                    elif sn == 't' and int(ec.codes_get(g, 'level')) == 850:
                        trow[(init, mem, step)] = v
                    else:
                        raise ValueError('unexpected field %s' % sn)
                finally:
                    ec.codes_release(g)
    rows = {}
    for (init, mem, step), v in trow.items(): rows.setdefault(init, []).append((0, step, mem, 't', v))
    for (init, mem, step), v in tot.items():
        prev = 0.0 if step == 6 else tot.get((init, mem, step - 6))      # the total starts at 0 at hour 0
        if prev is not None: rows.setdefault(init, []).append((1, mem, step, 'p', max(0.0, v - prev)))
    full = 51 * (len(TP_STEPS) + len(T_STEPS)); short = []; n = 0
    out = os.path.join(OUT, name + '.csv.gz'); tmp = out + '.tmp'
    with gzip.open(tmp, 'wt') as f:
        f.write('init,member,kind,hour,value\n')
        for init in sorted(want):
            rs = sorted(rows.get(init, []))
            if len(rs) != full: short.append('%s:%d' % (init, len(rs)))
            for r in rs:
                mem, step = (r[2], r[1]) if r[3] == 't' else (r[1], r[2])
                f.write('%s,%d,%s,%d,%.2f\n' % (init, mem, r[3], step, r[4])); n += 1
    os.replace(tmp, out)
    return {'file': os.path.relpath(out, HERE), 'rows': n, 'days': len([i for i in want if rows.get(i)]), 'short_days': short, 'grid_points': grids}


def cmd_status(st, live=True):
    names = [k for k in st['months'] if k.startswith('test_')] + [m for m in months() if m in st['months']]
    cnt = {}
    for name in names:
        ss = [st['requests'][name + '/' + p]['status'] for p in PARTS]
        m = st['months'][name]
        for s in ss: cnt[s] = cnt.get(s, 0) + 1
        line = 'DONE %6d rows %2d days' % (m['rows'], m['days']) if m.get('done') else ' '.join('%s=%s' % (p, s) for p, s in zip(PARTS, ss))
        if m.get('done') and m.get('short_days'): line += '  short: ' + ','.join(m['short_days'][:6])
        if m.get('error'): line += '  decode error: ' + m['error'][:100]
        if m.get('done') or any(s != 'planned' for s in ss): print('%-16s %s' % (name, line))
    done = sum(1 for n in names if st['months'][n].get('done') and not n.startswith('test_'))
    print('months done %d of %d; requests: %s' % (done, len(months()), ', '.join('%s %d' % kv for kv in sorted(cnt.items())) or 'none'))
    if live:
        act, notes = active_at_service()
        print('ours queued or running at the service: %s' % act)
        for s in (notes if isinstance(notes, list) else [notes]): print('  queue:', s)


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('plan', 'submit', 'collect', 'status', 'test', 'decode'):
        print(__doc__); return 2
    st = load()
    if a[0] == 'plan': cmd_plan(st)
    elif a[0] == 'submit': cmd_submit(st, int(a[1]) if len(a) > 1 else None)
    elif a[0] == 'collect': cmd_collect(st)
    elif a[0] == 'status': cmd_status(st)
    elif a[0] == 'test':
        name = 'test_' + a[1]; ensure(st, name); save(st); cmd_submit(st, names=[name])
    elif a[0] == 'decode':
        name = a[1]; os.makedirs(OUT, exist_ok=True)
        info = decode(name, [os.path.join(HERE, st['requests'][name + '/' + p]['raw']) for p in PARTS])
        st['months'][name].update(done=True, written_at=now(), **info); save(st); print(json.dumps(info, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
