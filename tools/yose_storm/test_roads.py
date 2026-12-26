#!/usr/bin/env python3
"""roads.py on the state's real feed of 25 Dec 2026 5 PM Pacific (studies/roads_fixture.json.gz) and on edited copies of it,
and what message.py does with the answer. No network.   python3 test_roads.py [DIR of test_message.py --dump]"""
import sys, os, json, gzip, copy, glob, datetime as dt
import roads as R, message as M, email_html as H
HERE = os.path.dirname(os.path.abspath(__file__)); bad = 0
def check(n, ok, info=''):
    global bad; bad += not ok; print(('PASS ' if ok else 'FAIL ') + n + ('' if ok else '  | ' + str(info)[:300]))
FX = json.loads(gzip.open(os.path.join(HERE, 'studies/roads_fixture.json.gz')).read()); NOW = dt.datetime(2026, 12, 25, 17, 6)
def rd(F=None, now=NOW): return R.read(copy.deepcopy(FX) if F is None else F, now)
def st(r): return {k: v['state'] for k, v in r['roads'].items()}
def full(road, lat, lon, work='Slide Removal', begun='true', ended='false', off='false', kind='Full', fac='Conventional Hwy', a='Briceburg', b='El Portal'):
    x = copy.deepcopy(next(v for v in FX['lcs10'] if v['lcs']['closure']['typeOfWork'] == 'Winter Closure')); v = x['lcs']
    for e, p in (('begin', a), ('end', b)): v['location'][e].update({e + 'Route': 'SR-' + road, e + 'Latitude': str(lat), e + 'Longitude': str(lon), e + 'NearbyPlace': p})
    v['closure'].update(typeOfClosure=kind, typeOfWork=work, facility=fac); v['closure']['code1097']['isCode1097'] = begun; v['closure']['code1098']['isCode1098'] = ended; v['closure']['code1022']['isCode1022'] = off
    return x
def withx(key, x): F = copy.deepcopy(FX); F[key].append(x); return F
def chain(road, near, s, key='cc10'):
    F = copy.deepcopy(FX); n = 0
    for x in F[key]:
        if x['cc']['location']['route'] == 'SR-' + road and x['cc']['location']['nearbyPlace'] == near: x['cc']['statusData']['status'] = s; n += 1
    assert n; return F
r = rd(); w, last = R.lines(r)
check('the real evening: 140 and 41 open, 120 with chain control, the winter closure of Tioga Road is not a closed 120', st(r) == {'140': 'open', '41': 'open', '120': 'chains', '49': 'open'} and not w, r)
check('49 is only named when something is wrong on it', 'Highway 49' not in last and last.startswith("Roads right now (the state's feed, 5:06 PM Pacific): Highway 140 open"), last)
r = rd(withx('lcs10', full('140', 37.6, -119.95))); w, last = R.lines(r)
check('a slide on 140: closed, the warning names the place and the reason', r['roads']['140']['state'] == 'closed' and len(w) == 1 and 'Highway 140 is closed right now, between Briceburg and El Portal (slide removal)' in w[0], w)
for n, kw in (('not begun', dict(begun='false')), ('already over', dict(ended='true')), ('called off', dict(off='true')), ('one lane only', dict(kind='Lane')), ('a ramp', dict(fac='Off Ramp')), ('a side street', dict(fac='Surface Street'))):
    check(f'a 140 closure that is {n} does not close the road', rd(withx('lcs10', full('140', 37.6, -119.95, **kw)))['roads']['140']['state'] == 'open')
check('a closure on 140 far west of Merced is not his road', rd(withx('lcs10', full('140', 37.3, -121.0)))['roads']['140']['state'] == 'open')
check('41 shut in Fresno city south does not count, north of Fresno does', rd(withx('lcs6', full('41', 36.4, -119.8)))['roads']['41']['state'] == 'open' and rd(withx('lcs6', full('41', 37.4, -119.63)))['roads']['41']['state'] == 'closed')
check('chain sign saying ROAD CLOSED closes the road', rd(chain('140', 'Mariposa', 'ROAD CLOSED'))['roads']['140']['state'] == 'closed')
for s, t in (('R-1', 'snow tires or chains'), ('R-2', '4WD / AWD with snow tires may pass'), ('R-3', 'chains on EVERY vehicle')):
    x = rd(chain('140', 'Mariposa', s))['roads']['140']; check(f'{s} on 140 in plain words', x['state'] == 'chains' and t in x['text'], x)
check('a status the script does not know is never "open"', rd(chain('140', 'Mariposa', 'R-9'))['roads']['140']['state'] == 'unread')
F = copy.deepcopy(FX); del F['lcs10']; r = rd(F)
check('closures feed missing: 140 and 120 "not read", 41 still read', st(r)['140'] == 'unread' and st(r)['41'] == 'open' and 'Highway 140 not read' in R.lines(r)[1], r)
r = rd(now=NOW + dt.timedelta(hours=9)); check('a feed that stopped nine hours ago is not a read', not r['read'] and set(st(r).values()) == {'unread'}, r)
check('nothing read at all: says so and where to look', not rd({})['read'] and 'could not read' in R.lines(rd({}))[1] and R.lines(None) == R.lines({'read': False}))
F = chain('140', 'Mariposa', 'R-3'); F['lcs10'].append(full('140', 37.6, -119.95)); check('closed beats chains', rd(F)['roads']['140']['state'] == 'closed')
# ------- the message
D = sys.argv[1] if len(sys.argv) > 1 else None
if D:
    cases = sorted(glob.glob(D + '/cases/*.json')); seen = {}; N = dict(open=rd(), shut=rd(withx('lcs10', full('140', 37.6, -119.95))), dead={'read': False}); miss = []; html = []
    for c in cases:
        k = json.load(open(c)); away = [M.D(x) for x in k['away']]
        try: base = M.build(k['out'], k['earlier_rows'], k['park'], k['park_text'], away)
        except Exception: continue
        for n, x in N.items():
            m = M.build(k['out'], k['earlier_rows'], k['park'], k['park_text'], away, x); w, last = R.lines(x); on = base['kind'] in M.ROAD_KINDS
            rest = m['message'].split('\n')
            if on:
                for y in w: rest.remove(y)
                rest = rest[:-2] if rest[-2:] == ['', last] else ['?']
            if '\n'.join(rest) != base['message'] or any(m[z] != base[z] for z in ('email', 'subject', 'kind')): miss.append((os.path.basename(c), n))
            h = H.render(m['message'], m['kind'], m['subject'])
            html.append((os.path.basename(c), n, H.words(h) == ' '.join(m['message'].split())))
        seen[base['kind']] = seen.get(base['kind'], 0) + 1
    print('kinds:', seen)
    check(f'{len(html)} messages: the road lines are the only words added, only on days with a call; subject and email unchanged', len(html) > 100 and not miss, miss)
    check('the email layout keeps every word of them', all(x[2] for x in html), [x[:2] for x in html if not x[2]])
sys.exit(1 if bad else 0)
