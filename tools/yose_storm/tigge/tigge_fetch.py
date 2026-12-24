#!/usr/bin/env python3
"""Past ensemble forecasts from the TIGGE archive (ECMWF Data Store dataset `tigge-forecasts`) at the grid point by
Yosemite Valley, written in the same CSV shape as tools/yose_storm/ens_fetch.py:

    out/<origin>/YYYY-MM.csv.gz : init,member,kind,hour,value
      kind p = precipitation in mm over the 6 hours ENDING at `hour` (differences of the run's running total)
      kind t = 850 hPa temperature in K at `hour`
      member 0 = the control run, 1..N = the perturbed runs; init = YYYYMMDD of the 00 UTC run

What is fetched is the `plans` list in state.json, worked through in order (one plan = one centre, a range of winters,
its member count, its lead hours, its box). As shipped:
    1. origin ncep  (the American GEFS), 20 perturbed + control, winters 2007-08 .. 2016-17
    2. origin ecmwf, 50 perturbed + control, winters 2006-07 .. 2015-16
(ECMWF 2016-2024 is public elsewhere without a queue, so the old 2016-2022 plan is gone; the one-day test
`test_2019-02-01` that was already queued stays and is written to out/test_2019-02-01.csv.gz as before.)

Commands (all safe to run again and again; everything is remembered in state.json):
    python3 tigge_fetch.py plan            the plans, every monthly job with its day counts, the totals
    python3 tigge_fetch.py request <job> [part]   the exact request that would be sent (nothing is sent)
    python3 tigge_fetch.py submit [n]      submit the requests of the next n months (default: as many as the queue cap allows)
    python3 tigge_fetch.py collect         download + decode what has finished, write out/<origin>/YYYY-MM.csv.gz
    python3 tigge_fetch.py status          one line per month + the live queue
    python3 tigge_fetch.py test YYYY-MM-DD [origin]   one single day as its own job (out/test_[origin_]YYYY-MM-DD.csv.gz)
    python3 tigge_fetch.py decode <job>    decode a job again from the kept GRIB files (after changing LAT/LON)
A job is `<origin>/YYYY-MM` (e.g. ncep/2010-12), or `test_...`, or a bare `YYYY-MM` left over from the old ECMWF plan.

No key handling in cloud sessions: the network proxy adds the account key to requests to ecds.ecmwf.int; on GitHub
Actions it comes from the secret ECDS_KEY. Needs: pip install eccodes numpy.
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
# north, west, south, east. It holds the valley and 37.5 N 119.5 W, and at least one point of every ECMWF grid since 2006
# (the coarsest, 2006-2010, has points about 0.45 x 0.57 degrees apart, and the valley is 0.25 / 0.34 degrees inside the box).
AREA = [38.0, -120.0, 37.25, -119.25]
TP_STEPS = [6, 240, 6]                           # running total of precipitation: first, last, every (hours)
T_STEPS = [24, 228, 12]                          # 850 hPa temperature
PARTS = {                                        # one request each: the service takes one forecast type and one level type per request
    'pf_sfc': dict(forecast_type='perturbed_forecast', level_type='single_level', variable=['total_precipitation'], lev='sfc'),
    'pf_pl': dict(forecast_type='perturbed_forecast', level_type='pressure', variable=['temperature'], level_value=['850_hpa'], lev='pl'),
    'cf_sfc': dict(forecast_type='control_forecast', level_type='single_level', variable=['total_precipitation'], lev='sfc'),
    'cf_pl': dict(forecast_type='control_forecast', level_type='pressure', variable=['temperature'], level_value=['850_hpa'], lev='pl'),
}
# Jobs without an origin in their name (the one-day tests, and any month of the old ECMWF 2016-2022 plan that had already
# been sent to the service when the plans changed) are read with these values, exactly as before.
LEGACY = dict(origin='ecmwf', members=50, tp_steps=TP_STEPS, t_steps=T_STEPS, area=AREA)
# What a fresh or an old (version 1) state.json gets as its `plans`. After that the list in state.json is what counts: edit it there.
#   winters: [first, last] = the years the winters START in (2007 = Nov 2007 - Mar 2008); months: which months of a winter
#   members: perturbed members expected (the control is always asked for as well); steps: [first, last, every] in hours
#   skip_days: days the dataset's constraints file does not list for the 00 UTC run (sfc = precipitation, pl = 850 hPa
#              temperature); they are left out of the request and are not counted as short.
#              From constraints_dd84761d...json (read 24 Dec 2026): NCEP has 29 such winter days for precipitation and 17
#              for temperature, all in Jan 2015 - Dec 2016; ECMWF has none in Nov 2006 - Mar 2016.
#   area: NCEP sent TIGGE a 1 degree grid (from memory, not yet seen in a file): the box is wide enough for four of its
#         points, and the nearest one (38 N, 120 W, about 45 km from the valley) is not on the box's edge.
DEFAULT_PLANS = [
    {'origin': 'ncep', 'winters': [2007, 2016], 'months': [11, 12, 1, 2, 3], 'members': 20, 'tp_steps': TP_STEPS, 't_steps': T_STEPS,
     'area': [38.5, -120.35, 37.0, -118.85],
     'skip_days': {'sfc': ["2015-01-21", "2015-01-23", "2015-01-24", "2015-01-25", "2015-02-10", "2015-02-15",
                           "2015-12-03", "2015-12-04", "2015-12-05", "2015-12-06", "2015-12-07", "2015-12-08", "2015-12-09", "2015-12-10", "2015-12-11", "2015-12-12",
                           "2015-12-13", "2015-12-14", "2015-12-15", "2015-12-16", "2015-12-17", "2015-12-18", "2015-12-19",
                           "2016-03-29", "2016-03-30", "2016-03-31", "2016-11-06", "2016-11-07", "2016-12-11"],
                   'pl': ["2015-01-23", "2015-02-10", "2015-02-15", "2015-12-03", "2015-12-04", "2015-12-05", "2015-12-10", "2015-12-11",
                          "2015-12-13", "2015-12-15", "2015-12-16", "2015-12-17", "2015-12-18", "2015-12-19", "2016-11-06", "2016-11-07", "2016-12-11"]}},
    {'origin': 'ecmwf', 'winters': [2006, 2015], 'months': [11, 12, 1, 2, 3], 'members': 50, 'tp_steps': TP_STEPS, 't_steps': T_STEPS,
     'area': AREA, 'skip_days': {'sfc': [], 'pl': []}},
]
CENTRE = {'ecmwf': 'ecmf', 'ncep': 'kwbc', 'ukmo': 'egrr', 'eccc': 'cwao', 'jma': 'rjtd', 'cma': 'babj', 'kma': 'rksl'}   # GRIB `centre` of each origin: a file from another centre is refused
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
        with open(STATE) as f: st = json.load(f)
    else:
        st = {'version': 2, 'requests': {}, 'months': {}, 'notes': [], 'plans': json.loads(json.dumps(DEFAULT_PLANS))}
    if st.get('version', 1) < 2 or 'plans' not in st: migrate(st)
    return st


def migrate(st):
    """A version 1 state (one fixed ECMWF 2016-2022 plan) -> version 2 (a `plans` list). Old monthly requests that were
    never sent are dropped; anything that has a job at the service (the one-day test, a month already sent) is kept as it is."""
    dropped = 0
    for key in sorted(st['requests']):
        r = st['requests'][key]
        if '/' in r['job'] or r['job'].startswith('test_'): continue
        if r.get('status') == 'planned' and not r.get('tries') and not r.get('job_id'):
            del st['requests'][key]; dropped += 1
    for name in sorted(st['months']):
        if '/' in name or name.startswith('test_') or st['months'][name].get('done'): continue
        left = [p for p in PARTS if name + '/' + p in st['requests']]
        if not left: del st['months'][name]
        else:                                    # a month that was partly sent: keep all four of its requests so it can finish
            for p in PARTS: st['requests'].setdefault(name + '/' + p, {'job': name, 'part': p, 'status': 'planned', 'tries': 0})
    st['plans'] = json.loads(json.dumps(DEFAULT_PLANS)); st['version'] = 2
    st.setdefault('notes', []).append({'at': now(), 'note': 'plans changed: %d never-sent requests of the old ECMWF 2016-2022 plan dropped; now %s' % (
        dropped, '; '.join('%s %d-%02d..%d-%02d' % (p['origin'], p['winters'][0], (p['winters'][0] + 1) % 100, p['winters'][1], (p['winters'][1] + 1) % 100) for p in st['plans']))})
    st['_migrated'] = True


def save(st):
    st.pop('_migrated', None)
    tmp = STATE + '.tmp'
    with open(tmp, 'w') as f: json.dump(st, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def steps(tri): return list(range(tri[0], tri[1] + 1, tri[2]))


def plan_months(p):
    out = []
    for w in range(p['winters'][0], p['winters'][1] + 1):
        out += ['%04d-%02d' % (w if m >= 7 else w + 1, m) for m in p.get('months', [11, 12, 1, 2, 3])]
    return out


def months(st):
    """every monthly job of the plans, in the order they are worked through"""
    out = []
    for p in st['plans']:
        out += [p['origin'] + '/' + ym for ym in plan_months(p) if p['origin'] + '/' + ym not in out]
    return out


def is_test(name): return name.startswith('test_')


def spec(st, name):
    """Everything about one job. name = '<origin>/YYYY-MM' (a month of a plan), 'test_YYYY-MM-DD' or 'test_<origin>_YYYY-MM-DD'
    (one day), or a bare 'YYYY-MM' (a month of the old ECMWF plan)."""
    if is_test(name):
        rest = name[5:]; org = None
        if '_' in rest: org, rest = rest.split('_', 1)
        y, m, d = rest.split('-'); days = [d]
        p = next((q for q in st['plans'] if q['origin'] == org), None) if org else LEGACY
        if p is None: raise SystemExit('no plan for origin %s in state.json' % org)
        out = os.path.join(OUT, name + '.csv.gz')
    else:
        org, ym = name.split('/') if '/' in name else (None, name)
        y, m = ym.split('-')
        days = ['%02d' % d for d in range(1, calendar.monthrange(int(y), int(m))[1] + 1)]
        if org is None: p = LEGACY; out = os.path.join(OUT, name + '.csv.gz')
        else:
            p = next((q for q in st['plans'] if q['origin'] == org and ym in plan_months(q)), None)
            if p is None: raise SystemExit('%s is in no plan in state.json' % name)
            out = os.path.join(OUT, org, ym + '.csv.gz')
    skip = p.get('skip_days') or {}
    return {'origin': p['origin'], 'members': int(p['members']), 'area': p.get('area', AREA), 'year': y, 'month': m, 'out': out,
            'steps': {'sfc': steps(p['tp_steps']), 'pl': steps(p['t_steps'])},
            'days': {lev: [d for d in days if '%s-%s-%s' % (y, m, d) not in (skip.get(lev) or [])] for lev in ('sfc', 'pl')}}


def request_for(st, name, part):
    sp = spec(st, name); p = PARTS[part]; days = sp['days'][p['lev']]
    inp = {'origin': sp['origin'], 'year': sp['year'], 'month': sp['month'], 'day': days if len(days) > 1 else days[0], 'time': '00:00',
           'level_type': p['level_type'], 'variable': p['variable'], 'forecast_type': p['forecast_type'],
           'leadtime_hour': [str(s) for s in sp['steps'][p['lev']]], 'data_format': 'grib', 'area': sp['area']}
    if 'level_value' in p: inp['level_value'] = p['level_value']
    return inp


def ensure(st, name):
    sp = spec(st, name)
    for part in PARTS:
        # a part with no day to ask for (every day of the month missing at the service) needs no request
        st['requests'].setdefault(name + '/' + part, {'job': name, 'part': part, 'status': 'planned' if sp['days'][PARTS[part]['lev']] else 'nodata', 'tries': 0})
    st['months'].setdefault(name, {'done': False})


def old_names(st):
    """the tests, and months left over from the old plan: they go first"""
    ms = months(st)
    return sorted(k for k in st['months'] if k not in ms)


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
    for name in months(st): ensure(st, name)
    save(st)
    tot_r = tot_m = 0
    for i, p in enumerate(st['plans']):
        names = [p['origin'] + '/' + ym for ym in plan_months(p)]
        nreq = sum(1 for n in names for part in PARTS if st['requests'][n + '/' + part]['status'] != 'nodata')
        tp, t = steps(p['tp_steps']), steps(p['t_steps'])
        print('plan %d: origin %s, winters %d-%02d .. %d-%02d, %d perturbed members + control, 00 UTC runs, area %s (N, W, S, E)' % (
            i + 1, p['origin'], p['winters'][0], (p['winters'][0] + 1) % 100, p['winters'][1], (p['winters'][1] + 1) % 100, p['members'], p.get('area', AREA)))
        print('   total_precipitation leadtime_hour %d..%d every %d (%d); temperature 850_hpa leadtime_hour %d..%d every %d (%d)' % (
            tp[0], tp[-1], p['tp_steps'][2], len(tp), t[0], t[-1], p['t_steps'][2], len(t)))
        print('   %d months, %d requests (%s per month)' % (len(names), nreq, ', '.join(PARTS)))
        dsfc = dpl = fields = 0
        for n in names:
            sp = spec(st, n); a, b = len(sp['days']['sfc']), len(sp['days']['pl']); dsfc += a; dpl += b
            fields += (p['members'] + 1) * (a * len(tp) + b * len(t))
            full = calendar.monthrange(int(sp['year']), int(sp['month']))[1]
            print('   %-14s precipitation %2d days, temperature %2d days%s' % (n, a, b, '' if a == b == full else '   (of %d: the rest are not at the service)' % full))
        print('   run days asked for: precipitation %d, temperature %d; fields %d; CSV rows expected %d' % (dsfc, dpl, fields, fields))
        tot_r += nreq; tot_m += len(names)
    old = old_names(st)
    nold = sum(1 for n in old for part in PARTS if not st['months'][n].get('done'))
    print('all plans: %d months, %d requests; at %d requests a round: %d rounds' % (tot_m, tot_r, MAX_ACTIVE, -(-tot_r // MAX_ACTIVE)))
    if old: print('kept from before (they go first): %s, %d requests not yet written' % (', '.join(old), nold))
    cmd_status(st, live=False)


def cmd_request(st, name, part=None):
    for p in ([part] if part else PARTS): print(name + '/' + p, json.dumps(request_for(st, name, p)))


def cmd_submit(st, n=None, names=None):
    for name in months(st): ensure(st, name)
    act, notes = active_at_service()
    if act is None:
        print('cannot read the queue (%s): nothing submitted' % notes); return
    todo = []
    for name in (names or old_names(st) + months(st)):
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
        stop = False
        for key in parts:
            # one request at a time up to the cap: a month is 4 requests, so it goes through in two rounds
            # (checking the whole month against the cap at once meant no month could ever be sent)
            if act >= MAX_ACTIVE:
                print('queue cap: %d of ours already at the service, cap %d: stopping before %s' % (act, MAX_ACTIVE, key)); stop = True; break
            r = st['requests'][key]
            inp = request_for(st, r['job'], r['part'])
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
        if r.get('status') == 'downloaded' and not st['months'].get(key.rsplit('/', 1)[0], {}).get('done') and not os.path.exists(os.path.join(HERE, r.get('raw', ''))):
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
        rs = [st['requests'][name + '/' + p] for p in PARTS if st['requests'][name + '/' + p]['status'] != 'nodata']
        if rs and all(r['status'] == 'downloaded' for r in rs):
            try:
                info = decode(st, name, [os.path.join(HERE, r['raw']) for r in rs])
            except Exception as e:
                m['error'] = repr(e); save(st); print('%s: decode failed: %r' % (name, e)); continue
            m.update(done=True, written_at=now(), **info); m.pop('error', None)
            save(st); print('%s: wrote %s (%d rows, %d days%s)' % (name, info['file'], info['rows'], info['days'],
                                                                 ', SHORT DAYS: %s' % info['short_days'] if info['short_days'] else ''))
    cmd_status(st, live=False)


def decode(st, name, files):
    """GRIB files of one job -> its CSV (out/<origin>/YYYY-MM.csv.gz, or out/<name>.csv.gz for a test). Returns counts.
    The same for every centre, because TIGGE files share one convention: `dataType` cf = the control run (member 0), pf = a
    perturbed run numbered by `perturbationNumber` (NCEP 1..20, ECMWF 1..50); precipitation `tp` is a running total since
    hour 0 in kg m-2 (= mm) even where the centre's own files hold 6-hour amounts (NCEP); temperature in K."""
    import eccodes as ec
    import numpy as np
    sp = spec(st, name)
    y, mth = sp['year'], sp['month']
    want = {'sfc': {y + mth + d for d in sp['days']['sfc']}, 'pl': {y + mth + d for d in sp['days']['pl']}}
    allwant = want['sfc'] | want['pl']
    tps, ts = sp['steps']['sfc'], sp['steps']['pl']; dstep = tps[1] - tps[0] if len(tps) > 1 else tps[0]
    centre = CENTRE.get(sp['origin'])
    tot = {}; trow = {}; grids = {}; idx_cache = {}; seen = set(); missing = 0
    for path in files:
        with open(path, 'rb') as f:
            while True:
                g = ec.codes_grib_new_from_file(f)
                if g is None: break
                try:
                    init = str(ec.codes_get(g, 'dataDate'))
                    if ec.codes_get(g, 'dataTime') != 0 or init not in allwant:
                        raise ValueError('field of run %s %04d does not belong in %s' % (init, ec.codes_get(g, 'dataTime'), name))
                    if centre and ec.codes_get(g, 'centre') != centre:
                        raise ValueError('field from centre %s in a job for %s' % (ec.codes_get(g, 'centre'), sp['origin']))
                    sn = ec.codes_get(g, 'shortName'); step = int(ec.codes_get(g, 'endStep'))
                    dtp = ec.codes_get(g, 'dataType')
                    if dtp not in ('pf', 'cf'): raise ValueError('data type %s is neither a perturbed nor a control forecast' % dtp)
                    mem = int(ec.codes_get(g, 'perturbationNumber')) if dtp == 'pf' else 0
                    if dtp == 'pf' and mem < 1: raise ValueError('perturbed forecast numbered %d' % mem)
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
                    # TIGGE marks a missing value with a bitmap: such a point reads as the file's `missingValue`, never as a forecast
                    if ec.codes_get(g, 'bitmapPresent') and v == float(ec.codes_get(g, 'missingValue')):
                        missing += 1; continue
                    if sn == 'tp':
                        if ec.codes_get(g, 'units') not in ('kg m**-2', 'mm'): raise ValueError('precipitation unit %s' % ec.codes_get(g, 'units'))
                        if int(ec.codes_get(g, 'startStep')) != 0: raise ValueError('precipitation is not a running total from hour 0')
                        tot[(init, mem, step)] = v
                    elif sn == 't' and int(ec.codes_get(g, 'level')) == 850:
                        if ec.codes_get(g, 'units') != 'K': raise ValueError('temperature unit %s' % ec.codes_get(g, 'units'))
                        trow[(init, mem, step)] = v
                    else:
                        raise ValueError('unexpected field %s' % sn)
                    seen.add(mem)
                finally:
                    ec.codes_release(g)
    rows = {}
    for (init, mem, step), v in trow.items():
        if step in ts: rows.setdefault(init, []).append((0, step, mem, 't', v))
    for (init, mem, step), v in tot.items():
        if step not in tps: continue
        prev = 0.0 if step - dstep <= 0 else tot.get((init, mem, step - dstep))      # the total starts at 0 at hour 0
        if prev is not None: rows.setdefault(init, []).append((1, mem, step, 'p', max(0.0, v - prev)))
    nmem = sp['members'] + 1; short = []; n = 0
    out = sp['out']; tmp = out + '.tmp'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with gzip.open(tmp, 'wt') as f:
        f.write('init,member,kind,hour,value\n')
        for init in sorted(allwant):
            rs = sorted(rows.get(init, []))
            full = nmem * ((len(tps) if init in want['sfc'] else 0) + (len(ts) if init in want['pl'] else 0))
            if len(rs) != full: short.append('%s:%d' % (init, len(rs)))
            for r in rs:
                mem, step = (r[2], r[1]) if r[3] == 't' else (r[1], r[2])
                f.write('%s,%d,%s,%d,%.2f\n' % (init, mem, r[3], step, r[4])); n += 1
    os.replace(tmp, out)
    return {'file': os.path.relpath(out, HERE), 'rows': n, 'days': len([i for i in allwant if rows.get(i)]), 'short_days': short, 'grid_points': grids,
            'members_seen': len(seen), 'member_max': max(seen) if seen else None, 'members_expected': nmem, 'missing_values': missing}


def cmd_status(st, live=True):
    ms = months(st)
    names = old_names(st) + [m for m in ms if m in st['months']]
    cnt = {}
    for name in names:
        ss = [st['requests'][name + '/' + p]['status'] for p in PARTS]
        m = st['months'][name]
        for s in ss: cnt[s] = cnt.get(s, 0) + 1
        line = 'DONE %6d rows %2d days' % (m['rows'], m['days']) if m.get('done') else ' '.join('%s=%s' % (p, s) for p, s in zip(PARTS, ss))
        if m.get('done') and m.get('short_days'): line += '  short: ' + ','.join(m['short_days'][:6])
        if m.get('done') and m.get('members_seen') not in (None, m.get('members_expected')): line += '  MEMBERS: %s seen, %s expected' % (m['members_seen'], m['members_expected'])
        if m.get('error'): line += '  decode error: ' + m['error'][:100]
        if m.get('done') or any(s not in ('planned', 'nodata') for s in ss): print('%-16s %s' % (name, line))
    for p in st['plans']:
        mine = [n for n in ms if n.startswith(p['origin'] + '/') and n in st['months'] and n.split('/')[1] in plan_months(p)]
        print('%s %d-%02d..%d-%02d: months done %d of %d' % (p['origin'], p['winters'][0], (p['winters'][0] + 1) % 100, p['winters'][1], (p['winters'][1] + 1) % 100,
                                                            sum(1 for n in mine if st['months'][n].get('done')), len(plan_months(p))))
    done = sum(1 for n in ms if st['months'].get(n, {}).get('done'))
    print('months done %d of %d; requests: %s' % (done, len(ms), ', '.join('%s %d' % kv for kv in sorted(cnt.items())) or 'none'))
    if live:
        act, notes = active_at_service()
        print('ours queued or running at the service: %s' % act)
        for s in (notes if isinstance(notes, list) else [notes]): print('  queue:', s)


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('plan', 'request', 'submit', 'collect', 'status', 'test', 'decode'):
        print(__doc__); return 2
    st = load()
    if st.get('_migrated'): save(st)
    if a[0] == 'plan': cmd_plan(st)
    elif a[0] == 'request': cmd_request(st, a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'submit': cmd_submit(st, int(a[1]) if len(a) > 1 else None)
    elif a[0] == 'collect': cmd_collect(st)
    elif a[0] == 'status': cmd_status(st)
    elif a[0] == 'test':
        name = 'test_' + (a[2] + '_' if len(a) > 2 else '') + a[1]; ensure(st, name); save(st); cmd_submit(st, names=[name])
    elif a[0] == 'decode':
        name = a[1]; os.makedirs(OUT, exist_ok=True)
        info = decode(st, name, [os.path.join(HERE, st['requests'][name + '/' + p]['raw']) for p in PARTS if st['requests'][name + '/' + p]['status'] != 'nodata'])
        st['months'][name].update(done=True, written_at=now(), **info); save(st); print(json.dumps(info, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
