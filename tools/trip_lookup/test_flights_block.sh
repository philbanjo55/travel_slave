#!/bin/bash
# Checks for flights_block.py.  Usage: bash test_flights_block.sh   (prints PASS/FAIL per check)
# Needs only the files next to it: flights_block.py, test_A/, test_B/, expected/example_{A,B}.json
cd "$(dirname "$0")" || exit 1
rm -rf _tmp; mkdir _tmp
python3 -I - <<'PY'
import json, os, re, shutil, subprocess, sys
HERE = os.getcwd()
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import flights_block as fb
TOOL = os.path.join(HERE, 'flights_block.py')
EX = {'A': ('2027-01-12', '2027-01-17'), 'B': ('2026-12-26', '2026-12-31')}
fails = []

def run(*args):
    p = subprocess.run([sys.executable, '-I', TOOL] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr

def js(*args):
    rc, out, err = run(*args)
    return json.loads(out) if rc == 0 else {'_rc': rc, '_err': err}

def check(name, ok, detail=''):
    print(('PASS  ' if ok else 'FAIL  ') + name + ('' if ok or not detail else '  -> ' + str(detail)[:300]))
    if not ok:
        fails.append(name)

def dates(ex):
    return ['--out', EX[ex][0], '--home', EX[ex][1]]

def sig(build):
    return dict((k, ([(r['arrive'], r['depart'], r['airline'], r['via'], r['price']) for r in L['rows']], L['proven']))
                for k, L in build['lists'].items())

# ---- plan
plan = js('plan', *dates('A'))
want0 = {'origin': 'DCA', 'destination': 'FAT', 'departure_date': '2027-01-12', 'adult_count': 1,
         'filter_nearby_airport': True, 'airline_code': 'AA', 'number_of_stops': 1, 'limit': 50, 'offset': 0,
         'query_text': 'flights from DCA to Fresno', 'user_location': {'country': 'US'}, 'user_locale': 'en-US',
         'client_device_info': {'device_type': 'desktop', 'agent_name': 'ClaudeCode'}}
check('plan: 20 first-round searches, exact params', isinstance(plan, list) and len(plan) == 20
      and plan[0]['file'] == 'DCA-FAT_2027-01-12_AA_s1_price_o0.json' and plan[0]['params'] == want0
      and plan[-1]['file'] == 'FAT-IAD_2027-01-17_WN_s1_price_o0.json', plan[:1])
ow = js('plan', '--out', '2027-01-12', '--one-way')
check('plan --one-way: 10 searches, outbound only', isinstance(ow, list) and len(ow) == 10
      and all(x['params']['destination'] == 'FAT' for x in ow))

# ---- build equals the worked examples
LOWER = {  # flights where an all-airline search holds a cheaper offer than the airline's own search
    'A': {('out_DCA', '18:08', '10:59', 'AS'): (228.2, 189.17)},
    'B': {('out_DCA', '12:31', '05:00', 'AA'): (460.34, 380.72), ('home_DCA', '21:59', '09:56', 'AS'): (414.84, 325.29),
          ('home_IAD', '17:51', '06:00', 'AS'): (414.84, 398.36)}}
NOT_PROVEN = {'A': ['home_IAD'], 'B': ['home_IAD']}
builds = {}
for ex in 'AB':
    b = builds[ex] = js('build', '--dir', 'test_' + ex, *dates(ex))
    e = json.load(open('expected/example_%s.json' % ex))
    ok_rows, ok_price, detail = True, True, ''
    for k, (dr, ap) in {'out_DCA': ('outbound', 'DCA'), 'out_IAD': ('outbound', 'IAD'),
                        'home_DCA': ('return', 'DCA'), 'home_IAD': ('return', 'IAD')}.items():
        got, exp = b['lists'][k]['rows'], e[dr][ap]
        if [(r['arrive'], r['depart'], r['airline'], r['via']) for r in got] != \
           [(r['arrive'], r['depart'], r['airline'], r['via']) for r in exp]:
            ok_rows, detail = False, k
            continue
        for g, x in zip(got, exp):
            key = (k, g['arrive'], g['depart'], g['airline'])
            if key in LOWER[ex]:
                if (x['price'], g['price']) != LOWER[ex][key]:
                    ok_price, detail = False, key
            elif g['price'] != x['price'] or g['fare_name'] != x['fare_name']:
                ok_price, detail = False, key
            lay = fb.pdur(x['layover'])
            if g['layover_min'] != lay:
                ok_price, detail = False, (key, 'layover')
    check('build %s: same flights in the same order as example_%s.json' % (ex, ex), ok_rows, detail)
    check('build %s: same price, fare and layover (except the %d known cheaper offers)' % (ex, len(LOWER[ex])), ok_price, detail)
    np = sorted(k for k, L in b['lists'].items() if not L['proven'])
    check('build %s: only %s not proven' % (ex, ', '.join(NOT_PROVEN[ex])), np == NOT_PROVEN[ex],
          [(k, b['lists'][k]['why']) for k in np])
    check('build %s: not-proven reason names United and the cap' % ex,
          all('United has more than the search returns' in ' '.join(b['lists'][k]['why']) for k in NOT_PROVEN[ex]))
    check('build %s: text has no seat counts, uses 12-hour times' % ex,
          re.search(r'\bseats?\b', b['text'].lower()) is None and re.search(r'lands \d{1,2}:\d{2} [AP]M  leaves', b['text']) is not None)
tA = builds['A']['text'].split('\n')
check('text A: headers and first row', tA[0] == 'Flights to Fresno, Tue 12 Jan (one connection, lands the same day; lowest fare; by arrival)'
      and tA[1] == 'From National (DCA): 9 flights, list proven complete'
      and tA[2] == '  lands 12:14 PM  leaves 7:00 AM  American  via Phoenix 59m  $228  no changes'
      and 'Flights home, Sun 17 Jan' in tA and any(l.startswith('To Dulles (IAD): 16 flights, NOT proven complete (') for l in tA), tA[:3])
check('text B: unknown layover is kept and printed "layover not given"',
      '  lands 8:09 PM  leaves 12:40 PM  United  via Los Angeles layover not given  $553  free changes' in builds['B']['text'])
check('text: change fee and free changes wording', 'change fee $99' in builds['A']['text'] and 'free changes' in builds['A']['text'])

# ---- next on complete folders
for ex in 'AB':
    n = js('next', '--dir', 'test_' + ex, *dates(ex))
    check('next %s: complete folder gives []' % ex, n == [], n)

# ---- next on a folder with only the first-round files
COUNTS = {'A': {'DCA-FAT_2027-01-12': {'AA': 12, 'UA': 3, 'AS': 7}, 'IAD-FAT_2027-01-12': {'AA': 2, 'UA': 11, 'AS': 5, 'DL': 1},
                'FAT-DCA_2027-01-17': {'AA': 12, 'UA': 3, 'AS': 8, 'DL': 1, 'WN': 1}, 'FAT-IAD_2027-01-17': {'AA': 4, 'UA': 13, 'AS': 6, 'DL': 1}},
          'B': {'DCA-FAT_2026-12-26': {'AA': 14, 'UA': 2, 'WN': 1}, 'IAD-FAT_2026-12-26': {'AA': 2, 'UA': 19, 'DL': 2},
                'FAT-DCA_2026-12-31': {'AA': 15, 'UA': 4, 'AS': 9, 'DL': 1, 'WN': 1}, 'FAT-IAD_2026-12-31': {'AA': 4, 'AS': 6}}}  # UA 20 = capped
first = re.compile(r'_(AA|UA|AS|DL|WN)_s1_price_o0\.json$')
for ex in 'AB':
    d = '_tmp/first_' + ex
    os.makedirs(d)
    for f in os.listdir('test_' + ex):
        if first.search(f):
            shutil.copy(os.path.join('test_' + ex, f), d)
    exp = set()
    for lst, c in COUNTS[ex].items():
        exp |= set('%s_%s_s1_price_o%d.json' % (lst, a, n) for a, n in c.items())
        exp |= {lst + '_ALL_s1_dur_o0.json', lst + '_ALL_sany_price_o0.json'}
    n = js('next', '--dir', d, *dates(ex))
    got = set(x['file'] for x in n)
    check('next %s: first-round folder asks for the %d right follow-ups' % (ex, len(exp)), got == exp and len(n) == len(exp),
          sorted(got ^ exp))
    b = js('build', '--dir', d, *dates(ex))
    check('build %s: first-round folder proves nothing and does not crash' % ex,
          '_rc' not in b and not any(L['proven'] for L in b['lists'].values()))

# ---- whole loop with a stand-in for the search tool (answers taken from the complete folder)
def stand_in(ex, req, dst):
    src = os.path.join('test_' + ex, req['file'])
    if os.path.exists(src):
        shutil.copy(src, dst)
        return
    m = fb.NAME_RE.match(req['file'])
    o, d, date, air, st, sort, off, tag = m.groups()
    opts = []
    for f in sorted(os.listdir('test_' + ex)):
        if re.match(r'^%s-%s_%s_%s_s1_price_o\d+\.json$' % (o, d, date, air), f):
            opts += json.load(open(os.path.join('test_' + ex, f))).get('options', [])
    opts.sort(key=lambda x: fb.pdur(x['slices'][0]['flight_duration']) or 0)
    page = opts[int(off):int(off) + 20]
    ans = {'trip_type': 'OneWay', 'options': page, 'errors': []} if page else {
        'options': [], 'errors': [{'code': 'NO_RESULTS', 'description': 'No additional flights found matching the criteria.'}],
        'follow_up_instructions': 'All results have been returned.'}
    json.dump(ans, open(os.path.join(dst, req['file']), 'w'))

for ex in 'AB':
    d = '_tmp/loop_' + ex
    os.makedirs(d)
    for req in js('plan', *dates(ex)):
        stand_in(ex, req, d)
    rounds, asked = 0, 0
    while rounds < 12:
        n = js('next', '--dir', d, *dates(ex))
        if not n:
            break
        rounds += 1
        asked += len(n)
        for req in n:
            stand_in(ex, req, d)
    b = js('build', '--dir', d, *dates(ex))
    check('loop %s: plan + next rounds end by themselves (%d rounds, %d follow-up searches)' % (ex, rounds, asked), rounds < 12)
    check('loop %s: same rows and verdicts as the complete folder' % ex, sig(b) == sig(builds[ex]),
          [k for k in b['lists'] if sig(b)[k] != sig(builds[ex])[k]])

# ---- damaged input never crashes the build
def damaged(tag, fn):
    d = '_tmp/' + tag
    shutil.copytree('test_A', d)
    fn(d)
    rc, out, err = run('build', '--dir', d, *dates('A'))
    return rc, (json.loads(out) if rc == 0 else None), d
F = 'DCA-FAT_2027-01-12_AA_s1_price_o0.json'
rc, b, d = damaged('missing', lambda d: os.remove(os.path.join(d, F)))
check('missing file: no crash, out_DCA not proven and says which file', rc == 0 and not b['lists']['out_DCA']['proven']
      and any('missing: ' + F in w for w in b['lists']['out_DCA']['why']) and b['lists']['out_IAD']['proven'])
def cut(d):
    s = open(os.path.join(d, F)).read()
    open(os.path.join(d, F), 'w').write(s[:5000])
rc, b, d = damaged('cut', cut)
n = js('next', '--dir', d, *dates('A'))
check('cut-off file: no crash, not proven, next asks to run it again as -2', rc == 0 and not b['lists']['out_DCA']['proven']
      and any('unreadable: ' + F in w for w in b['lists']['out_DCA']['why'])
      and [x['file'] for x in n] == [F[:-5] + '-2.json'], n)
def preview(d):
    open(os.path.join(d, F), 'w').write('<persisted-output>\nOutput too large (68.5KB). Full output saved to: /x/y.txt\n\nPreview (first 2KB):\n{"trip_type"')
rc, b, d = damaged('preview', preview)
check('preview-only file: no crash, reason says it is only the preview', rc == 0
      and any('only the preview' in w for w in b['lists']['out_DCA']['why']))
def wrap(d):
    s = open(os.path.join(d, F)).read()
    json.dump([{'type': 'text', 'text': s}], open(os.path.join(d, F), 'w'))
rc, b, d = damaged('wrapped', wrap)
check('answer wrapped as [{"type":"text","text":...}]: read the same', rc == 0 and sig(b) == sig(builds['A']))
def junk(d):
    o = json.load(open(os.path.join(d, F)))
    del o['options'][0]['slices'][0]['arrival_time']
    json.dump(o, open(os.path.join(d, F), 'w'))
rc, b, d = damaged('badoption', junk)
check('one unreadable option inside a file: no crash, list not proven', rc == 0 and not b['lists']['out_DCA']['proven']
      and any('unreadable in' in w for w in b['lists']['out_DCA']['why']))
os.makedirs('_tmp/empty')
rc, out, err = run('build', '--dir', '_tmp/empty', *dates('A'))
b = json.loads(out) if rc == 0 else None
check('empty folder: no crash, every list "none found" and not proven', rc == 0
      and all(not L['proven'] and not L['rows'] for L in b['lists'].values()) and 'none found' in b['text'])
rc, out, err = run('build', '--dir', '_tmp/does_not_exist', *dates('A'))
check('folder that does not exist: no crash', rc == 0)
b = js('build', '--dir', 'test_A', '--out', '2027-01-12', '--one-way')
check('build --one-way: outbound lists only', sorted(b['lists']) == ['out_DCA', 'out_IAD'] and 'Flights home' not in b['text'])
t = fb.ptime
check('times: narrow no-break space, plain space, 24-hour', t('10:59\u202fAM') == 659 and t('12:05 am') == 5
      and t('12:00 PM') == 720 and t('23:15') == 1395)
print('\n%s (%d failed)' % ('ALL PASS' if not fails else 'SOME FAILED', len(fails)))
sys.exit(1 if fails else 0)
PY
rc=$?
rm -rf _tmp
exit $rc
