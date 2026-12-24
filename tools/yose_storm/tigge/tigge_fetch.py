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
(The one-day test `test_2019-02-01` that was already queued stays and is written to out/test_2019-02-01.csv.gz as before.)

How much one request asks for is the plan's `chunk` (the wait at the service is per request, not per byte):
    winter  the winter months of ONE CALENDAR YEAR in one request: Jan-Mar (the end of one winter) + Nov-Dec (the start of
            the next). The service has no date range, a request is year x month x day, so this is the winter-sized piece
            that is exactly one request. About 151 days; 4 requests a year (perturbed / control x precipitation / temperature).
    half    Jan-Mar of a year, or Nov-Dec of a year
    month   one month (what every request was before)
A month that has days to skip (the NCEP gaps) always travels alone, with its own day list, so no missing day is ever asked for.
If the service will not take a request (refused when sent, or failed when run), it is cut one size down by itself
(winter -> half -> month), the same cut is applied to the requests of that kind not yet sent, and nothing else loses its place.
Whatever the size of a request, the files written stay one CSV per month.

Commands (all safe to run again and again; everything is remembered in state.json):
    python3 tigge_fetch.py plan            the plans, every request with its day and field counts, the totals
    python3 tigge_fetch.py request <job> [part]   the exact request that would be sent (nothing is sent)
    python3 tigge_fetch.py submit [n]      submit the next requests (at most n; default: as many as the queue cap allows)
    python3 tigge_fetch.py collect         download + decode what has finished, write out/<origin>/YYYY-MM.csv.gz
    python3 tigge_fetch.py status          what is under way, the months written, the complete winters + the live queue
    python3 tigge_fetch.py test YYYY-MM-DD [origin]   one single day as its own job (out/test_[origin_]YYYY-MM-DD.csv.gz)
    python3 tigge_fetch.py decode <job>    decode a month again from the kept GRIB files (after changing LAT/LON)
    python3 tigge_fetch.py rechunk         after editing a plan's `chunk` in state.json: re-cut the requests never sent
    python3 tigge_fetch.py cost <job> [part]   ask the service's cost check what it makes of a request: says at once, without
                                           the queue, whether it takes the request as written and what it counts it as
A job is `<origin>/wYYYY` (winter-sized), `<origin>/hYYYYa` or `b` (Jan-Mar / Nov-Dec), `<origin>/YYYY-MM` (a month),
`test_...`, or a bare `YYYY-MM` left over from the old ECMWF plan.

No key handling in cloud sessions: the network proxy adds the account key to requests to ecds.ecmwf.int; on GitHub
Actions it comes from the secret ECDS_KEY. Needs: pip install eccodes numpy.
"""
import sys, os, re, json, gzip, time, calendar, hashlib, urllib.request, urllib.error, urllib.parse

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
# How much one request asks for, biggest first (a plan's `chunk`; a plan without one is `month`, as before chunks existed):
#   winter = the winter months of one calendar year (Jan-Mar + Nov-Dec), half = Jan-Mar or Nov-Dec of a year, month = one month,
#   all = as many calendar years of winter months as fit under the service's cost limit (years x months x days in one request).
# A plan's `chunk` is one of these for every request, or one for each part: {"pf_sfc": "winter", ..., "cf_sfc": "all", ...}.
CHUNKS = ['all', 'winter', 'half', 'month']
# what a state file from before chunks (version 2) is given when this script first reads it: the perturbed requests (big: 20 or
# 50 members) one calendar year of winter months each, the control requests (one member, a fortieth of the size) many years in one
DEFAULT_CHUNK = {'pf_sfc': 'winter', 'pf_pl': 'winter', 'cf_sfc': 'all', 'cf_pl': 'all'}
DEFAULT_PLANS = [
    {'origin': 'ncep', 'winters': [2007, 2016], 'months': [11, 12, 1, 2, 3], 'members': 20, 'tp_steps': TP_STEPS, 't_steps': T_STEPS,
     'area': [38.5, -120.35, 37.0, -118.85], 'chunk': DEFAULT_CHUNK, 'order': 'oldest',
     'skip_days': {'sfc': ["2015-01-21", "2015-01-23", "2015-01-24", "2015-01-25", "2015-02-10", "2015-02-15",
                           "2015-12-03", "2015-12-04", "2015-12-05", "2015-12-06", "2015-12-07", "2015-12-08", "2015-12-09", "2015-12-10", "2015-12-11", "2015-12-12",
                           "2015-12-13", "2015-12-14", "2015-12-15", "2015-12-16", "2015-12-17", "2015-12-18", "2015-12-19",
                           "2016-03-29", "2016-03-30", "2016-03-31", "2016-11-06", "2016-11-07", "2016-12-11"],
                   'pl': ["2015-01-23", "2015-02-10", "2015-02-15", "2015-12-03", "2015-12-04", "2015-12-05", "2015-12-10", "2015-12-11",
                          "2015-12-13", "2015-12-15", "2015-12-16", "2015-12-17", "2015-12-18", "2015-12-19", "2016-11-06", "2016-11-07", "2016-12-11"]}},
    {'origin': 'ecmwf', 'winters': [2006, 2015], 'months': [11, 12, 1, 2, 3], 'members': 50, 'tp_steps': TP_STEPS, 't_steps': T_STEPS,
     'area': AREA, 'chunk': DEFAULT_CHUNK, 'order': 'oldest', 'skip_days': {'sfc': [], 'pl': []}},
]
CENTRE = {'ecmwf': 'ecmf', 'ncep': 'kwbc', 'ukmo': 'egrr', 'eccc': 'cwao', 'jma': 'rjtd', 'cma': 'babj', 'kma': 'rksl'}   # GRIB `centre` of each origin: a file from another centre is refused
MAX_ACTIVE = 2          # the service allows 2 of a user's requests in its queue for this dataset; a third is rejected (measured 24 Dec 2026)
MAX_TRIES = 3           # a request that failed is submitted again at most this many times
BIG_TRIES = 2           # a request bigger than a month that failed at the service for no stated reason is tried this often, then cut down
MAX_REFUSALS = 10       # one run of `submit` stops after this many refusals (two slots x the cuts all -> same without impossible days -> winter -> half -> month)
COST_LIMIT = 1000000    # the service's cost limit per request (from its cost check, 24 Dec 2026; not in its public pages).
COST_PF = 51            # ... which priced a month of ECMWF perturbed precipitation as listed days x lead hours x 51
# what the service says when a request asks for too much / is not shaped as it wants (read from its refusal or failure text)
SIZE_RE = re.compile(r'too (large|big|many)|exceed|cost limit|reduce your selection|quota|size limit|request is too|maximum (size|number of fields)', re.I)
SHAPE_RE = re.compile(r'invalid (date|day|month|year|value|request)|not (a )?valid|no such (date|day)|expected a? ?(string|str)\b|cannot be a list|list (is )?not (allowed|supported|accepted)|must be a (string|single)', re.I)
STOP_RE = re.compile(r'licen[cs]e|authent|token|credential|not accepted|queued requests', re.I)   # nothing to do with the request's size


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
        st = {'version': 3, 'requests': {}, 'months': {}, 'notes': [], 'plans': json.loads(json.dumps(DEFAULT_PLANS)), 'settings': {'interleave': True}}
    if st.get('version', 1) < 2 or 'plans' not in st: migrate(st)
    if st.get('version', 1) < 3: migrate3(st)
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


def migrate3(st):
    """A version 2 state (one request = one month) -> version 3 (a plan's `chunk` says how much one request asks for).
    Every request that was ever sent is kept exactly as it is and still fills its month; the monthly requests that were
    never sent are replaced by bigger ones."""
    for p in st['plans']:
        p.setdefault('chunk', json.loads(json.dumps(DEFAULT_CHUNK))); p.setdefault('order', 'oldest')
    st.setdefault('settings', {}).setdefault('interleave', True)
    st['version'] = 3
    for key, r in st['requests'].items():           # a monthly plan request from before: say which month it fills, in the new way
        if '/' in r['job'] and not is_test(r['job']) and 'months' not in r:
            org, ym = r['job'].split('/'); r.update(origin=org, years=[ym[:4]], months=[ym[5:]], chunk='month')
    dropped, made = rechunk(st)
    st.setdefault('notes', []).append({'at': now(), 'note': 'requests re-cut: %d never-sent monthly requests replaced by %d (%s)' % (
        dropped, made, '; '.join('%s: %s' % (p['origin'], chunk_words(p)) for p in st['plans']))})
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
    """every monthly job of the plans, in the order of the calendar"""
    out = []
    for p in st['plans']:
        out += [p['origin'] + '/' + ym for ym in plan_months(p) if p['origin'] + '/' + ym not in out]
    return out


def is_test(name): return name.startswith('test_')


def interleave(st): return bool((st.get('settings') or {}).get('interleave', False))


def spec(st, name):
    """Everything about one month or one test day. name = '<origin>/YYYY-MM' (a month of a plan), 'test_YYYY-MM-DD' or
    'test_<origin>_YYYY-MM-DD' (one day), or a bare 'YYYY-MM' (a month of the old ECMWF plan)."""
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
            'steps': {'sfc': steps(p['tp_steps']), 'pl': steps(p['t_steps'])}, 'all_days': days,
            'days': {lev: [d for d in days if '%s-%s-%s' % (y, m, d) not in (skip.get(lev) or [])] for lev in ('sfc', 'pl')}}


# ---------- which request fills which month ----------
def covers(r):
    """the months (or the one test) a request fills: its years x its months"""
    if 'months' in r: return ['%s/%s-%s' % (r['origin'], y, m) for y in r['years'] for m in r['months']]
    return [r['job']]


def cover_map(st):
    """(month, part) -> the key of the request that fills it. A request that was cut into smaller ones (`split`) fills nothing."""
    cov = {}
    for key in sorted(st['requests']):
        r = st['requests'][key]
        if r.get('status') == 'split': continue
        for name in covers(r): cov[(name, r['part'])] = key
    return cov


def plan_of(st, r):
    """(index, plan) a plan request belongs to"""
    ym = '%s-%s' % (r['years'][0], r['months'][0])
    for i, p in enumerate(st['plans']):
        if p['origin'] == r['origin'] and ym in plan_months(p): return i, p
    raise SystemExit('%s is in no plan in state.json' % r['job'])


def smaller(a, b):
    """is chunk a smaller than chunk b"""
    return CHUNKS.index(a) > CHUNKS.index(b)


def chunk_of(p, part):
    c = p.get('chunk', 'month')
    c = c.get(part, 'month') if isinstance(c, dict) else c
    if c not in CHUNKS: raise SystemExit('chunk must be one of %s, not %r' % (CHUNKS, c))
    return c


def chunk_words(p):
    c = {part: chunk_of(p, part) for part in PARTS}
    if len(set(c.values())) == 1: return 'one %s a request' % c['pf_sfc'] if c['pf_sfc'] != 'all' else 'as many years a request as the cost limit allows'
    return ', '.join('%s %s' % kv for kv in c.items())


def level_for(p, part):
    """the size of a request of this kind: the plan's `chunk`, or the smaller size the service made us fall back to"""
    lv = chunk_of(p, part); got = (p.get('learned') or {}).get(part)
    return got if got and smaller(got, lv) else lv


def groups(st, p, part, level, ymap):
    """Cut wanted months ({year: [months]}) into requests of the given size -> [(job, years, months, size)].
    The service's request is year x month x day (no date range), so months may share a request only if every day of each is
    wanted: a month with days to skip always gets a request of its own with its own day list. Years may share a request (`all`)
    only if the same months of each are wanted whole, and only as many as stay under the cost limit. With the plan's
    `exact_days`, months also share a request only when they have the same number of days (so not even a 31 November is asked
    for); such jobs carry an `e` at the end of their name."""
    lev = PARTS[part]['lev']; org = p['origin']; out = []; byset = {}; e = 'e' if p.get('exact_days') else ''

    def whole_of(year, s):
        sp = {m: spec(st, '%s/%s-%s' % (org, year, m)) for m in s}
        whole = [m for m in s if len(sp[m]['days'][lev]) == len(sp[m]['all_days'])]
        if p.get('exact_days') and whole:
            n = {}
            for m in whole: n.setdefault(len(sp[m]['all_days']), []).append(m)
            whole = max(n.values(), key=len)
        return whole if len(whole) >= 2 else []

    for year in sorted(ymap):
        mlist = sorted(ymap[year])
        if level == 'month': sets = [('', [m]) for m in mlist]
        elif level == 'half': sets = [('h%sa%s' % (year, e), [m for m in mlist if int(m) <= 6]), ('h%sb%s' % (year, e), [m for m in mlist if int(m) >= 7])]
        else: sets = [('w%s%s' % (year, e), mlist)]
        for job, s in sets:
            whole = whole_of(year, s)
            if whole and level == 'all': byset.setdefault(tuple(whole), []).append(year)
            elif whole: out.append((job, [year], whole, level))
            out += [('%s-%s' % (year, m), [year], [m], 'month') for m in s if m not in whole]
    for ms, years in byset.items():
        # as the cost check priced the test month: listed days x lead hours (x 51 for a perturbed request); keep a tenth in hand
        per_year = len(ms) * 31 * len(steps(p['tp_steps'] if lev == 'sfc' else p['t_steps'])) * (COST_PF if part.startswith('pf') else 1)
        k = max(1, int(0.9 * COST_LIMIT // per_year))
        for i in range(0, len(years), k):
            ys = years[i:i + k]
            out.append(('a%s%s' % (ys[0], e), ys, list(ms), 'all') if len(ys) > 1 else ('w%s%s' % (ys[0], e), ys, list(ms), 'winter'))
    return sorted(out, key=lambda g: (g[1][0], g[2][0]))


def new_request(st, p, job, part, years, mlist, size, src=None):
    org = p['origin']; key = '%s/%s/%s' % (org, job, part); lev = PARTS[part]['lev']
    if key in st['requests']: raise RuntimeError('request %s exists already' % key)
    nodays = not any(spec(st, '%s/%s-%s' % (org, y, m))['days'][lev] for y in years for m in mlist)   # every day missing at the service: no request needed
    r = {'job': org + '/' + job, 'part': part, 'status': 'nodata' if nodays else 'planned', 'tries': 0, 'origin': org, 'years': list(years), 'months': list(mlist), 'chunk': size}
    if src: r['cut_from'] = src
    st['requests'][key] = r
    return key


def ensure_plans(st):
    """Every month of every plan is filled by exactly one request for each of the four parts: make the ones that are missing.
    A request that exists already (sent, downloaded, failed, or a month from before chunks) keeps its months; only what is
    left over is asked for, in the plan's size where a whole group is free, else month by month. -> how many were made"""
    cov = cover_map(st); made = 0
    for p in st['plans']:
        org = p['origin']; ymap = {}
        for ym in plan_months(p):
            st['months'].setdefault(org + '/' + ym, {'done': False}); ymap.setdefault(ym[:4], []).append(ym[5:])
        for part in PARTS:
            for job, ys, ms, size in groups(st, p, part, level_for(p, part), ymap):
                cells = [(y, m) for y in ys for m in ms]
                free = [(y, m) for y, m in cells if ('%s/%s-%s' % (org, y, m), part) not in cov]
                todo = [(job, ys, ms, size)] if len(free) == len(cells) else [('%s-%s' % (y, m), [y], [m], 'month') for y, m in free]
                for j, yy, mm, sz in todo:
                    key = new_request(st, p, j, part, yy, mm, sz); made += 1
                    for y in yy:
                        for m in mm: cov[('%s/%s-%s' % (org, y, m), part)] = key
    return made


def rechunk(st):
    """Throw away the plan requests that were never sent (and the record of earlier cuts) and make them again in the plans'
    present sizes. Everything that was ever sent stays. -> (dropped, made)"""
    dropped = 0
    for key in sorted(st['requests']):
        r = st['requests'][key]
        if is_test(r['job']) or '/' not in r['job']: continue
        if r.get('status') in ('nodata', 'split') or (r.get('status') == 'planned' and not r.get('tries')):
            del st['requests'][key]; dropped += r.get('status') != 'split'
    return dropped, ensure_plans(st)


def cut(st, key, to, why):
    """One request the service will not take -> the next smaller ones. The old record stays (status `split`) so nothing is forgotten."""
    r = st['requests'][key]; i, p = plan_of(st, r)
    while True:
        g = groups(st, p, r['part'], to, {y: r['months'] for y in r['years']})
        # the next size down can be the very same request (Nov-Dec 2007 is a "winter" and a "half"): then one more size down
        if to != 'month' and len(g) == 1 and g[0][1] == r['years'] and g[0][2] == r['months']: to = down(to)
        else: break
    r.update(status='split', split_to=to, split_at=now(), split_why=why[:300])
    kids = [new_request(st, p, job, r['part'], ys, ms, size, src=key) for job, ys, ms, size in g]
    r['split_into'] = kids
    return kids


def learn(st, key, to, why):
    """The service refused this size for this kind of request: remember it in the plan and cut the same way every request
    of that kind that has not been sent yet, so the same refusal is not met again winter after winter."""
    r = st['requests'][key]; i, p = plan_of(st, r); part = r['part']
    cur = (p.get('learned') or {}).get(part)
    if cur is None or smaller(to, cur): p.setdefault('learned', {})[part] = to
    n = 0
    for k in sorted(st['requests']):
        q = st['requests'][k]
        if k == key or 'months' not in q or q['part'] != part or q.get('status') != 'planned' or q.get('tries') or not smaller(to, q['chunk']): continue
        if plan_of(st, q)[0] != i: continue
        cut(st, k, to, 'as %s: %s' % (key, why)); n += 1
    st['notes'].append({'at': now(), 'key': key, 'note': '%s requests of plan %d (%s) are now one %s each: %s; %d not yet sent were cut the same way' % (part, i + 1, p['origin'], to, why[:200], n)})
    return n


def down(size): return CHUNKS[min(len(CHUNKS) - 1, CHUNKS.index(size) + 1)]


def impossible(r):
    """does the request's year x month x day list hold a day that does not exist (a 31 November, a 30 February)? The service is
    expected to pass over such days, as its sister services do; if it objects, `learn_exact` stops asking for them."""
    if 'months' not in r: return False
    return len({calendar.monthrange(int(y), int(m))[1] for y in r['years'] for m in r['months']}) > 1


def learn_exact(st, key, why):
    """The service objected to a day that does not exist: from now on months share a request only when they have the same
    number of days (the plan's `exact_days`). This request and every one of the plan not yet sent that holds such a day are cut
    again at their own size: Jan + Mar + Dec stay together, February and November go alone."""
    r = st['requests'][key]; i, p = plan_of(st, r)
    p['exact_days'] = True
    kids = cut(st, key, r['chunk'], why); n = 0
    for k in sorted(st['requests']):
        q = st['requests'][k]
        if 'months' not in q or q.get('status') != 'planned' or q.get('tries') or not impossible(q) or plan_of(st, q)[0] != i: continue
        cut(st, k, q['chunk'], 'as %s: %s' % (key, why)); n += 1
    st['notes'].append({'at': now(), 'key': key, 'note': 'plan %d (%s): months now share a request only when they have the same number of days: %s; %d not yet sent were cut the same way' % (i + 1, p['origin'], why[:200], n)})
    return kids, n


def request_for(st, key, part=None):
    """the exact request for one record (key), or for an old-style job + part"""
    if part is not None: key = key + '/' + part
    r = st['requests'][key]; p = PARTS[r['part']]; lev = p['lev']
    sps = [spec(st, n) for n in covers(r)]; sp = sps[0]
    if len(sps) == 1:
        days = sp['days'][lev]; month = sp['month']; day = days if len(days) > 1 else days[0]
    else:
        for s in sps:
            if len(s['days'][lev]) != len(s['all_days']): raise RuntimeError('%s: %s-%s has days to skip and cannot share a request' % (key, s['year'], s['month']))
        month = r['months'] if len(r['months']) > 1 else r['months'][0]; day = sorted({d for s in sps for d in s['days'][lev]})
    year = r['years'] if 'years' in r and len(r['years']) > 1 else sp['year']
    inp = {'origin': sp['origin'], 'year': year, 'month': month, 'day': day, 'time': '00:00',
           'level_type': p['level_type'], 'variable': p['variable'], 'forecast_type': p['forecast_type'],
           'leadtime_hour': [str(s) for s in sp['steps'][lev]], 'data_format': 'grib', 'area': sp['area']}
    if 'level_value' in p: inp['level_value'] = p['level_value']
    return inp


def counts(st, key):
    """(run days, fields, the cost the service's check would likely put on it) of one request"""
    r = st['requests'][key]; lev = PARTS[r['part']]['lev']; pf = r['part'].startswith('pf')
    sps = [spec(st, n) for n in covers(r)]
    days = sum(len(s['days'][lev]) for s in sps); ns = len(sps[0]['steps'][lev])
    listed = len(sps) * max(len(s['days'][lev]) for s in sps) if len(sps) > 1 else days       # a request is year list x month list x day list
    return days, days * ns * (sps[0]['members'] if pf else 1), listed * ns * (COST_PF if pf else 1)


def ensure(st, name):
    """the four requests of a test day or an old-style month"""
    sp = spec(st, name)
    for part in PARTS:
        # a part with no day to ask for (every day of the month missing at the service) needs no request
        st['requests'].setdefault(name + '/' + part, {'job': name, 'part': part, 'status': 'planned' if sp['days'][PARTS[part]['lev']] else 'nodata', 'tries': 0})
    st['months'].setdefault(name, {'done': False})


def old_names(st):
    """the tests, and months left over from the old plan: they go first"""
    ms = months(st)
    return sorted(k for k in st['months'] if k not in ms)


def plan_keys(st):
    """every plan request that still counts, in the order they are sent: plan by plan; inside a plan year by year (the plan's
    `order`: oldest or newest first); inside a year the perturbed pair (precipitation + temperature) and then the control pair
    of each job, so the two queue slots hold one precipitation and one temperature request of the same piece."""
    out = []
    for key, r in st['requests'].items():
        if 'months' not in r or r.get('status') == 'split': continue
        i, p = plan_of(st, r); newest = p.get('order', 'oldest') == 'newest'
        ys = [int(y) for y in r['years']]; ms = [int(m) for m in r['months']]
        out.append(((i, -max(ys) if newest else min(ys), -max(ms) if newest else min(ms), r['job'], list(PARTS).index(r['part'])), key))
    return [k for _, k in sorted(out)]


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


MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def span(r):
    """'Jan-Mar + Nov-Dec 2008' for a request"""
    ms = [int(m) for m in r['months']]; runs = []
    for m in ms:
        if runs and m == runs[-1][1] + 1: runs[-1][1] = m
        else: runs.append([m, m])
    ys = r['years']; consecutive = [int(y) for y in ys] == list(range(int(ys[0]), int(ys[0]) + len(ys)))
    return ' + '.join(MON[a] if a == b else '%s-%s' % (MON[a], MON[b]) for a, b in runs) + ' ' + (ys[0] if len(ys) == 1 else '%s-%s' % (ys[0], ys[-1]) if consecutive else ','.join(ys))


def winters_done(st, p):
    org = p['origin']; mm = p.get('months', [11, 12, 1, 2, 3])
    return [w for w in range(p['winters'][0], p['winters'][1] + 1)
            if all(st['months'].get('%s/%04d-%02d' % (org, w if m >= 7 else w + 1, m), {}).get('done') for m in mm)]


# ---------- commands ----------
def cmd_plan(st):
    ensure_plans(st); save(st)
    keys = plan_keys(st); tot_r = 0; tot_m = 0
    print('interleave %s (a free slot is %s)' % (('on', 'always filled: what cannot go now is passed over, and the plans use the slot an unfinished test leaves free') if interleave(st)
                                                 else ('off', 'left empty when the next request in line cannot go; the plans wait for the test')))
    for i, p in enumerate(st['plans']):
        mine = [k for k in keys if plan_of(st, st['requests'][k])[0] == i]
        nreq = sum(1 for k in mine if st['requests'][k]['status'] != 'nodata')
        tp, t = steps(p['tp_steps']), steps(p['t_steps'])
        print('plan %d: origin %s, winters %d-%02d .. %d-%02d, %d perturbed members + control, 00 UTC runs, area %s (N, W, S, E)' % (
            i + 1, p['origin'], p['winters'][0], (p['winters'][0] + 1) % 100, p['winters'][1], (p['winters'][1] + 1) % 100, p['members'], p.get('area', AREA)))
        print('   total_precipitation leadtime_hour %d..%d every %d (%d); temperature 850_hpa leadtime_hour %d..%d every %d (%d)' % (
            tp[0], tp[-1], p['tp_steps'][2], len(tp), t[0], t[-1], p['t_steps'][2], len(t)))
        lr = p.get('learned') or {}
        print('   %s%s; %s years first; %d months, %d requests' % (chunk_words(p), ''.join(' (%s: one %s, the service refused more)' % kv for kv in sorted(lr.items())),
                                                                 p.get('order', 'oldest'), len(plan_months(p)), nreq))
        jobs = []
        for k in mine:
            if st['requests'][k]['job'] not in jobs: jobs.append(st['requests'][k]['job'])
        dsfc = dpl = fields = big = cost = 0
        for job in jobs:
            cells = []; spans = []
            for part in PARTS:
                r = st['requests'].get(job + '/' + part)
                if r is None or r.get('status') == 'split': continue
                d, f, c = counts(st, job + '/' + part); fields += f; big = max(big, f); cost = max(cost, c)
                if part == 'pf_sfc': dsfc += d
                if part == 'pf_pl': dpl += d
                if span(r) not in spans: spans.append(span(r))
                cells.append('%s%s %d days %d fields%s' % (part, ' (%s)' % span(r) if len(spans) > 1 else '', d, f, '' if r['status'] == 'planned' else ' [%s]' % r['status']))
            print('   %-13s %-22s %s' % (job, spans[0], ' | '.join(cells)))
        print('   run days asked for: precipitation %d, temperature %d; fields %d = CSV rows expected; largest request %d fields'
              ' (priced as the cost check priced the test month: about %d of %d)' % (dsfc, dpl, fields, big, cost, COST_LIMIT))
        tot_r += nreq; tot_m += len(plan_months(p))
    old = old_names(st)
    nold = sum(1 for n in old for part in PARTS if not st['months'][n].get('done'))
    left = sum(1 for k in keys if st['requests'][k]['status'] in ('planned', 'failed', 'expired'))
    print('all plans: %d months, %d requests (%d not yet sent); at %d requests a round: %d rounds' % (tot_m, tot_r, left, MAX_ACTIVE, -(-tot_r // MAX_ACTIVE)))
    if old: print('kept from before (they go first): %s, %d requests not yet written' % (', '.join(old), nold))
    cmd_status(st, live=False)


def cmd_request(st, name, part=None):
    ensure_plans(st)
    for p in ([part] if part else PARTS):
        r = st['requests'].get(name + '/' + p)
        if r is None or r.get('status') in ('split', 'nodata'): continue
        print(name + '/' + p, json.dumps(request_for(st, name + '/' + p)))


def cmd_cost(st, name, part=None):
    """The service's own cost check (the catalogue's `costing_api` link): nothing is queued. Prints its answer as it comes."""
    ensure_plans(st)
    for p in ([part] if part else PARTS):
        r = st['requests'].get(name + '/' + p)
        if r is None or r.get('status') in ('split', 'nodata'): continue
        d, f, c = counts(st, name + '/' + p)
        code, ans = http('POST', API + '/processes/tigge-forecasts/costing', {'inputs': request_for(st, name + '/' + p)})
        print('%s/%s: %d run days, %d fields, expected to count about %d of %d -> the service answers %s %s' % (name, p, d, f, c, COST_LIMIT, code, json.dumps(ans)[:800]))


def sendable(r): return r['status'] in ('planned', 'failed', 'expired') and r['tries'] < MAX_TRIES and r.get('refusals', 0) < MAX_TRIES


def refusal(code, msg):
    """why the service would not take a request when it was sent -> 'stop' (nothing to do with its size: the key, the licence,
    the service itself, the queue), 'size' (asks for too much) or 'shape' (it does not accept the request as written)"""
    if code in (0, 401, 408, 429) or code >= 500: return 'stop'
    if SIZE_RE.search(msg): return 'size'              # before the rest: the service's cost refusal is a 403 "permission denied ... cost limits exceeded"
    return 'stop' if STOP_RE.search(msg) or code == 403 else 'shape'


def cmd_submit(st, n=None, names=None):
    ensure_plans(st)
    act, notes = active_at_service()
    if act is None:
        print('cannot read the queue (%s): nothing submitted' % notes); return
    inter = interleave(st)
    # a one-day test that is not finished cleanly holds the months back: its requests go first. Written short: everything waits
    # (look before going on). Not written yet: the months wait too, unless `interleave` lets them use the slot the test leaves free.
    tests = [k for k in st['months'] if is_test(k)]
    short = [k for k in tests if st['months'][k].get('done') and st['months'][k].get('short_days')]
    unfinished = [k for k in tests if not st['months'][k].get('done')]
    hold = not names and bool(short or (unfinished and not inter))
    sent = 0; passed = set(); said = False; nrefused = 0
    while True:
        first = [name + '/' + p for name in (names or old_names(st)) for p in PARTS if not st['months'][name].get('done')]
        todo = [k for k in first + ([] if names else plan_keys(st)) if k not in passed and sendable(st['requests'][k])]
        if hold:
            held = [k for k in todo if not is_test(st['requests'][k]['job'])]
            todo = [k for k in todo if is_test(st['requests'][k]['job'])]
            if held and not said:
                print('months wait until the test %s is written with every row (%d requests held)' % (', '.join(short or unfinished), len(held))); said = True
        elif unfinished and not names and not said:
            print('the test %s is not written yet: its own requests go first, the plans use the slot it leaves free' % ', '.join(unfinished)); said = True
        if not todo or (n is not None and sent >= n): break
        if nrefused >= MAX_REFUSALS:
            print('%d requests refused in this run: stopping here, the next run goes on' % nrefused); break
        key = todo[0]
        # one request at a time up to the cap
        if act >= MAX_ACTIVE:
            print('queue cap: %d of ours already at the service, cap %d: stopping before %s' % (act, MAX_ACTIVE, key)); break
        r = st['requests'][key]
        inp = request_for(st, key)
        code, d = http('POST', PROC, {'inputs': inp})
        if code in (200, 201) and isinstance(d, dict) and 'jobID' in d:
            r.update(status='submitted', job_id=d['jobID'], submitted_at=now(), tries=r['tries'] + 1, request=inp)
            for k in ('error', 'finished_at', 'started_at'): r.pop(k, None)
            save(st); act += 1; sent += 1
            print('%s: submitted %s' % (key, d['jobID']))
            continue
        msg = json.dumps(d)[:600] if not isinstance(d, str) else d[:600]
        why = refusal(code, msg)
        print('%s: refused (%s) %s' % (key, code, msg)); nrefused += 1
        st['notes'].append({'at': now(), 'key': key, 'refused': code, 'detail': msg})
        if why == 'stop':                                   # the key, the licence, the queue, or the service is down: no request would do better
            save(st); break
        if smaller('month', r.get('chunk', 'month')):       # bigger than a month: make it smaller, here and for the ones not yet sent, and go on
            txt = 'refused when sent (%s): %s' % (code, msg)
            if why == 'shape' and impossible(r):
                kids, more = learn_exact(st, key, txt)      # not about size, and it asks for a 31 November: first try without such days
            else:
                to = down(r['chunk']); kids = cut(st, key, to, txt); more = learn(st, key, to, txt)
            save(st); print('%s: cut into %s (%d more not yet sent cut the same way)' % (key, ', '.join(kids), more))
            continue
        r['refusals'] = r.get('refusals', 0) + 1; r['last_refusal'] = {'at': now(), 'code': code, 'detail': msg}
        save(st)
        if not inter: break                                 # old behaviour: stop at a month the service refuses
        passed.add(key)                                     # with interleave: leave it for the next run and fill the slot with the next in line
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
    ensure_plans(st)
    # a downloaded file that is no longer on this machine (a fresh runner) is fetched again while the service still holds the result
    for key, r in st['requests'].items():
        if r.get('status') == 'downloaded' and not all(st['months'].get(n, {}).get('done') for n in covers(r)) and not os.path.exists(os.path.join(HERE, r.get('raw', ''))):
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
            save(st); print('%s: FAILED at the service: %s' % (key, r['error'].strip().splitlines()[-1][:200]))
            if smaller('month', r.get('chunk', 'month')):
                # A request bigger than a month that the service could not run.
                #  - it says the request is too big: one size down, for this one and for the ones of its kind not yet sent;
                #  - it says the request is written wrongly (a date it does not know, a list where it wants one value): if the
                #    request asks for days that do not exist (a 31 November), the same size without such days, for the whole plan;
                #    else a many-year request goes to single years and anything smaller straight to months, the form that is exact;
                #  - it gives no such reason: once more as it is; after BIG_TRIES this one is cut one size down, and when that
                #    has happened to two requests of a kind, the ones of that kind not yet sent are cut as well.
                last = r['error'].strip().splitlines()[-1][:200] if r['error'].strip() else ''
                txt = 'failed at the service: ' + last; pl = plan_of(st, r)[1]; kids = None; more = 0
                if SIZE_RE.search(r['error']):
                    to = down(r['chunk']); kids = cut(st, key, to, txt); more = learn(st, key, to, txt)
                elif SHAPE_RE.search(r['error']):
                    if impossible(r): kids, more = learn_exact(st, key, txt)
                    else:
                        to = down(r['chunk']) if r['chunk'] == 'all' else 'month'; kids = cut(st, key, to, txt); more = learn(st, key, to, txt)
                elif r['tries'] >= BIG_TRIES:
                    txt = 'failed %d times at the service: %s' % (r['tries'], last); to = down(r['chunk'])
                    kids = cut(st, key, to, txt)
                    n = pl.setdefault('unexplained', {}); n[r['part']] = n.get(r['part'], 0) + 1
                    if n[r['part']] >= 2: more = learn(st, key, to, txt)
                if kids is not None:
                    save(st); print('%s: cut into %s (%d more not yet sent cut the same way)' % (key, ', '.join(kids), more))
            continue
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
    # a month is written when the request that fills it is downloaded for each of its four parts, whatever size those requests are.
    # Months that come out of the same files (a winter-sized request holds five) are decoded together, each file read once.
    cov = cover_map(st); batches = {}
    for name, m in sorted(st['months'].items()):
        if m.get('done'): continue
        ks = [cov.get((name, p)) for p in PARTS]
        if any(k is None for k in ks): continue
        ks = [k for k in ks if st['requests'][k]['status'] != 'nodata']
        if ks and all(st['requests'][k]['status'] == 'downloaded' for k in ks): batches.setdefault(tuple(ks), []).append(name)
    for ks, names in sorted(batches.items()):
        try:
            infos = decode_many(st, names, [(os.path.join(HERE, st['requests'][k]['raw']), covers(st['requests'][k])) for k in ks])
        except Exception as e:
            for name in names: st['months'][name]['error'] = repr(e)
            save(st); print('%s: decode failed: %r' % (', '.join(names), e)); continue
        for name in names:
            m = st['months'][name]; info = infos[name]
            m.update(done=True, written_at=now(), **info); m.pop('error', None)
            print('%s: wrote %s (%d rows, %d days%s)' % (name, info['file'], info['rows'], info['days'],
                                                         ', SHORT DAYS: %s' % info['short_days'] if info['short_days'] else ''))
        save(st)
    cmd_status(st, live=False)


def decode(st, name, files):
    """GRIB files of one month or one test -> its CSV. Returns counts."""
    return decode_many(st, [name], files)[name]


def decode_many(st, names, files):
    """GRIB files -> one CSV for each of the months (or the one test) in `names`: out/<origin>/YYYY-MM.csv.gz, or
    out/<name>.csv.gz for a test. Returns {name: counts}. A file may hold more months than are being written (a winter-sized
    request holds five): `files` is a list of paths, or of (path, the months that file is for); a field of a month the file is
    for but that is not in `names` is passed over, a field that belongs to none of them is an error.
    The same for every centre, because TIGGE files share one convention: `dataType` cf = the control run (member 0), pf = a
    perturbed run numbered by `perturbationNumber` (NCEP 1..20, ECMWF 1..50); precipitation `tp` is a running total since
    hour 0 in kg m-2 (= mm) even where the centre's own files hold 6-hour amounts (NCEP); temperature in K."""
    import eccodes as ec
    import numpy as np
    sps = {n: spec(st, n) for n in names}
    bym = {}
    for n in names:
        ym = sps[n]['year'] + sps[n]['month']
        if ym in bym: raise ValueError('%s and %s are the same month' % (bym[ym], n))
        bym[ym] = n
    if len({s['origin'] for s in sps.values()}) != 1: raise ValueError('months of different centres cannot be decoded together')
    sp0 = sps[names[0]]
    want = {n: {'sfc': {s['year'] + s['month'] + d for d in s['days']['sfc']}, 'pl': {s['year'] + s['month'] + d for d in s['days']['pl']}} for n, s in sps.items()}
    allwant = {n: w['sfc'] | w['pl'] for n, w in want.items()}
    centre = CENTRE.get(sp0['origin'])
    tot = {}; trow = {}; grids = {n: {} for n in names}; idx_cache = {}; seen = {n: set() for n in names}; missing = {n: 0 for n in names}
    for item in files:
        path, mine = (item, names) if isinstance(item, str) else item
        others = set()
        for n in mine:
            if n not in sps:
                s = spec(st, n); others.add(s['year'] + s['month'])
        with open(path, 'rb') as f:
            while True:
                g = ec.codes_grib_new_from_file(f)
                if g is None: break
                try:
                    init = str(ec.codes_get(g, 'dataDate'))
                    name = bym.get(init[:6])
                    if name is None and init[:6] in others: continue          # a month of this file that is not being written now
                    if name is None or ec.codes_get(g, 'dataTime') != 0 or init not in allwant[name]:
                        raise ValueError('field of run %s %04d does not belong in %s' % (init, ec.codes_get(g, 'dataTime'), ', '.join(names)))
                    if centre and ec.codes_get(g, 'centre') != centre:
                        raise ValueError('field from centre %s in a job for %s' % (ec.codes_get(g, 'centre'), sp0['origin']))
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
                        try: nn = ec.codes_get(g, 'N')
                        except Exception: nn = None
                        idx_cache[sig] = (i, sig[0] + (' N%s' % nn if nn else ''), round(float(la[i]), 4), round(float(lo[i]), 4), round(float(d[i]), 1))
                    i, gname, gla, glo, gkm = idx_cache[sig]
                    gk = init[:6] + ' ' + gname
                    if gk not in grids[name] or init < grids[name][gk]['first_init']:
                        grids[name][gk] = {'lat': gla, 'lon': glo, 'km_from_valley': gkm, 'points_in_box': int(sig[1]), 'first_init': init}
                    v = float(ec.codes_get_array(g, 'values')[i])
                    # TIGGE marks a missing value with a bitmap: such a point reads as the file's `missingValue`, never as a forecast
                    if ec.codes_get(g, 'bitmapPresent') and v == float(ec.codes_get(g, 'missingValue')):
                        missing[name] += 1; continue
                    if sn == 'tp':
                        if ec.codes_get(g, 'units') not in ('kg m**-2', 'mm'): raise ValueError('precipitation unit %s' % ec.codes_get(g, 'units'))
                        if int(ec.codes_get(g, 'startStep')) != 0: raise ValueError('precipitation is not a running total from hour 0')
                        tot[(init, mem, step)] = v
                    elif sn == 't' and int(ec.codes_get(g, 'level')) == 850:
                        if ec.codes_get(g, 'units') != 'K': raise ValueError('temperature unit %s' % ec.codes_get(g, 'units'))
                        trow[(init, mem, step)] = v
                    else:
                        raise ValueError('unexpected field %s' % sn)
                    seen[name].add(mem)
                finally:
                    ec.codes_release(g)
    tps, ts = sp0['steps']['sfc'], sp0['steps']['pl']; dstep = tps[1] - tps[0] if len(tps) > 1 else tps[0]
    rows = {}
    for (init, mem, step), v in trow.items():
        if step in ts: rows.setdefault(init, []).append((0, step, mem, 't', v))
    for (init, mem, step), v in tot.items():
        if step not in tps: continue
        prev = 0.0 if step - dstep <= 0 else tot.get((init, mem, step - dstep))      # the total starts at 0 at hour 0
        if prev is not None: rows.setdefault(init, []).append((1, mem, step, 'p', max(0.0, v - prev)))
    res = {}
    for name in names:
        sp = sps[name]; nmem = sp['members'] + 1; short = []; n = 0
        out = sp['out']; tmp = out + '.tmp'
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with gzip.open(tmp, 'wt') as f:
            f.write('init,member,kind,hour,value\n')
            for init in sorted(allwant[name]):
                rs = sorted(rows.get(init, []))
                full = nmem * ((len(tps) if init in want[name]['sfc'] else 0) + (len(ts) if init in want[name]['pl'] else 0))
                if len(rs) != full: short.append('%s:%d' % (init, len(rs)))
                for r in rs:
                    mem, step = (r[2], r[1]) if r[3] == 't' else (r[1], r[2])
                    f.write('%s,%d,%s,%d,%.2f\n' % (init, mem, r[3], step, r[4])); n += 1
        os.replace(tmp, out)
        res[name] = {'file': os.path.relpath(out, HERE), 'rows': n, 'days': len([i for i in allwant[name] if rows.get(i)]), 'short_days': short, 'grid_points': grids[name],
                     'members_seen': len(seen[name]), 'member_max': max(seen[name]) if seen[name] else None, 'members_expected': nmem, 'missing_values': missing[name]}
    return res


def cmd_status(st, live=True):
    ms = months(st); cnt = {}
    for name in old_names(st):
        ss = [st['requests'][name + '/' + p]['status'] for p in PARTS]
        m = st['months'][name]
        for s in ss: cnt[s] = cnt.get(s, 0) + 1
        line = 'DONE %6d rows %2d days' % (m['rows'], m['days']) if m.get('done') else ' '.join('%s=%s' % (p, s) for p, s in zip(PARTS, ss))
        if m.get('done') and m.get('short_days'): line += '  short: ' + ','.join(m['short_days'][:6])
        if m.get('done') and m.get('members_seen') not in (None, m.get('members_expected')): line += '  MEMBERS: %s seen, %s expected' % (m['members_seen'], m['members_expected'])
        if m.get('error'): line += '  decode error: ' + m['error'][:100]
        if m.get('done') or any(s not in ('planned', 'nodata') for s in ss): print('%-16s %s' % (name, line))
    jobs = {}
    for key in plan_keys(st):
        r = st['requests'][key]; cnt[r['status']] = cnt.get(r['status'], 0) + 1
        jobs.setdefault(r['job'], []).append(r)
    for job, rs in jobs.items():                      # the requests under way: sent, downloaded and not yet written, failed
        if any(r['status'] not in ('planned', 'nodata') for r in rs) and not all(st['months'].get(n, {}).get('done') for r in rs for n in covers(r)):
            print('%-16s %s   (%s)' % (job, ' '.join('%s=%s' % (r['part'], r['status']) for r in rs), span(rs[0])))
    for name in ms:
        m = st['months'].get(name, {})
        if not m.get('done') and not m.get('error'): continue
        line = 'DONE %6d rows %2d days' % (m['rows'], m['days']) if m.get('done') else 'not written'
        if m.get('done') and m.get('short_days'): line += '  short: ' + ','.join(m['short_days'][:6])
        if m.get('done') and m.get('members_seen') not in (None, m.get('members_expected')): line += '  MEMBERS: %s seen, %s expected' % (m['members_seen'], m['members_expected'])
        if m.get('error'): line += '  decode error: ' + m['error'][:100]
        print('%-16s %s' % (name, line))
    nsplit = sum(1 for r in st['requests'].values() if r.get('status') == 'split')
    if nsplit: print('%d requests the service would not take were cut into smaller ones' % nsplit)
    stuck = sorted(k for k, r in st['requests'].items() if r.get('status') in ('planned', 'failed', 'expired') and not sendable(r))
    if stuck: print('GIVEN UP after %d tries, look at these in state.json: %s' % (MAX_TRIES, ', '.join(stuck[:12]) + (' ...' if len(stuck) > 12 else '')))
    for p in st['plans']:
        mine = [n for n in ms if n.startswith(p['origin'] + '/') and n in st['months'] and n.split('/')[1] in plan_months(p)]
        w = winters_done(st, p)
        print('%s %d-%02d..%d-%02d: months done %d of %d; complete winters %d of %d%s' % (
            p['origin'], p['winters'][0], (p['winters'][0] + 1) % 100, p['winters'][1], (p['winters'][1] + 1) % 100,
            sum(1 for n in mine if st['months'][n].get('done')), len(plan_months(p)), len(w), p['winters'][1] - p['winters'][0] + 1,
            ': ' + ', '.join('%d-%02d' % (x, (x + 1) % 100) for x in w) if w else ''))
    done = sum(1 for n in ms if st['months'].get(n, {}).get('done'))
    print('months done %d of %d; requests: %s' % (done, len(ms), ', '.join('%s %d' % kv for kv in sorted(cnt.items())) or 'none'))
    if live:
        act, notes = active_at_service()
        print('ours queued or running at the service: %s' % act)
        for s in (notes if isinstance(notes, list) else [notes]): print('  queue:', s)


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('plan', 'request', 'cost', 'submit', 'collect', 'status', 'test', 'decode', 'rechunk'):
        print(__doc__); return 2
    st = load()
    if st.get('_migrated'): save(st)
    if a[0] == 'plan': cmd_plan(st)
    elif a[0] == 'request': cmd_request(st, a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'cost': cmd_cost(st, a[1], a[2] if len(a) > 2 else None)
    elif a[0] == 'submit': cmd_submit(st, int(a[1]) if len(a) > 1 else None)
    elif a[0] == 'collect': cmd_collect(st)
    elif a[0] == 'status': cmd_status(st)
    elif a[0] == 'rechunk':
        dropped, made = rechunk(st)
        st['notes'].append({'at': now(), 'note': 'requests re-cut by hand: %d never-sent requests replaced by %d' % (dropped, made)})
        save(st); print('%d never-sent requests replaced by %d' % (dropped, made)); cmd_plan(st)
    elif a[0] == 'test':
        name = 'test_' + (a[2] + '_' if len(a) > 2 else '') + a[1]; ensure(st, name); save(st); cmd_submit(st, names=[name])
    elif a[0] == 'decode':
        name = a[1]; os.makedirs(OUT, exist_ok=True); ensure_plans(st); cov = cover_map(st)
        ks = [cov[(name, p)] for p in PARTS if st['requests'][cov[(name, p)]]['status'] != 'nodata']
        info = decode_many(st, [name], [(os.path.join(HERE, st['requests'][k]['raw']), covers(st['requests'][k])) for k in ks])[name]
        st['months'][name].update(done=True, written_at=now(), **info); save(st); print(json.dumps(info, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
