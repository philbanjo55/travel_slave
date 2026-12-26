#!/usr/bin/env python3
"""Checks for fly_dates.py and lookup_block.py.   python3 test_lookups.py TMPDIR   (TMPDIR holds test_B/ raw flight files)
PASS / FAIL per check; exit 1 on any failure."""
import sys, os, json, glob, subprocess, re, datetime as dt, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); STORM = os.path.join(HERE, '..', 'yose_storm')
sys.path.insert(0, HERE); sys.path.insert(0, STORM); sys.dont_write_bytecode = True
import fly_dates as F, lookup_block as B, message as M
D = dt.date.fromisoformat; DAY = dt.timedelta(days=1); fails = 0
def check(name, ok, detail=''):
    global fails
    print(('PASS  ' if ok else 'FAIL  ') + name + ('' if ok or not detail else '  -> ' + str(detail)[:300]))
    if not ok: fails += 1
fmt = lambda x: f"{x:%a} {x.day} {x:%b}"
tmp = sys.argv[1]

# ---- fly dates: on every stored message case, lookups exactly for a fly call or a fly-today option, with the message's own dates
dump = tempfile.mkdtemp()
subprocess.run([sys.executable, os.path.join(STORM, 'test_message.py'), '--dump', dump], capture_output=True, cwd=STORM)
cases = sorted(glob.glob(os.path.join(dump, 'cases', '*.json'))); wrong = []; n_look = 0
for f in cases:
    c = json.load(open(f)); aw = c.get('away'); away = (D(aw[0]), D(aw[1])) if aw else None
    try: m = M.build(c['out'], c['earlier_rows'], c['park'], c.get('park_text') or '', away); real = m['kind']
    except Exception: m = None; real = 'raises'
    r = F.decide(c['out'], c['earlier_rows'], away)
    if r['lookups'] != (real in ('fly', 'late_fly_today')): wrong.append((os.path.basename(f), real, r)); continue
    if r['lookups']:
        n_look += 1; msg = m['message']
        if not (fmt(D(r['home'])) in msg and fmt(D(r['room_out']) - DAY) in msg and (r['kind'] != 'fly' or fmt(D(r['out'])) in msg)
                and D(r['out']) < D(r['home']) and D(r['room_in']) < D(r['room_out']) <= D(r['home'])): wrong.append((os.path.basename(f), 'dates', r))
check(f'fly dates: {len(cases)} message cases, lookups only on fly calls and fly-today options ({n_look}), dates as in the message', len(cases) >= 60 and n_look >= 15 and not wrong, wrong[:2])
t = json.loads(subprocess.run([sys.executable, os.path.join(HERE, 'fly_dates.py'), '--test-dates'], capture_output=True, text=True).stdout)
check('fly dates: a practice run gives made-up dates from tomorrow and says it is a test', t['lookups'] and t['test'] and D(t['out']) == dt.date.today() + DAY and D(t['home']) == D(t['out']) + 5 * DAY)
r = subprocess.run([sys.executable, os.path.join(HERE, 'fly_dates.py'), '/nonexistent.json'], capture_output=True, text=True)
check('fly dates: an unreadable input never asks for lookups', json.loads(r.stdout)['lookups'] is False)

# ---- the email
fl = json.loads(subprocess.run([sys.executable, '-I', os.path.join(HERE, 'flights_block.py'), 'build', '--dir', os.path.join(tmp, 'test_B'), '--out', '2026-12-26', '--home', '2026-12-31'], capture_output=True, text=True).stdout)
d = dict(lookups=True, kind='fly', out='2026-12-26', home='2026-12-31', room_in='2026-12-26', room_out='2026-12-31', first_night_outside=False)
car = dict(host_url='https://turo.com/us/en/drivers/000?startDate=12%2F26%2F2026', page_text='Vehicles (3) Ram 1500 2023 5 4 5.0 (156) $365$354 total Mazda CX-9 2022 6 2 4.94 (73) $264$237 total', two_wheel_drive_left_out=7,
           snow_list=[dict(drive='4WD', car='2023 Ram 1500', daily=65.4, trips=156, id=1), dict(drive='AWD', car='2022 Mazda CX-9', daily=42.4, trips=73, id=2), dict(drive='AWD', car='2022 Jeep Compass', daily=43.7, trips=199, id=3)])
stay = dict(expedia_valley=[dict(name='Curry Village', nightly=120, total=545, url='https://www.expedia.com/.h1.Hotel-Information?chkin=2026-12-26')], tripadvisor_lodge_lowest=0, tripadvisor_url='https://www.tripadvisor.com/Hotel_Review-x',
            el_portal=[dict(name='Cedar Lodge', nightly=239, total=1085, url='javascript:alert(1)')],
            lodge_site=dict(checked='Fri 25 Dec, 6:20 PM ET', checked_date='2026-12-25', nights=[dict(date='2026-12-26', lodge='No', ahwahnee='Limited', curry='Open'), dict(date='2026-12-30', lodge='Open', ahwahnee='Open', curry='Open')]))
m = B.build(d, fl, car, stay, '7:31 AM ET'); h = B.build_html(d, fl, car, stay, '7:31 AM ET'); body = m['body']
check('email: subject names the fly day', m['subject'] == 'Storm watch lookups: room, flights, car for Sat 26 Dec', m['subject'])
check('email: the order to book and the no-room rule', 'room, then flight, then car' in body and 'No room that works: no trip' in body and 'room, then flight, then car' in h)
check("email: the Lodge's own page and the dates to pick", B.LODGE_URL in body and B.LODGE_URL in h and 'arrive Sat 26 Dec, leave Thu 31 Dec' in body)
check("email: the Lodge's own calendar copy is shown with its age and the nights it lacks", 'Sat 26 Dec: Lodge no rooms; Ahwahnee few left; Curry Village open' in body and 'Not in that read: Sun 27 Dec, Mon 28 Dec, Tue 29 Dec' in body and 'not live' in body and 'few left' in h)
check('email: booking sites are labelled as a share of the rooms; a place not showing is said', 'empty here does not mean full' in body and 'Yosemite Valley Lodge: not showing' in body and 'Curry Village: $120 a night, $545 total' in body and 'no price showing' in body)
check('email: El Portal with prices', 'Cedar Lodge: $239 a night, $1,085 total' in body and 'Cedar Lodge' in h)
go, ngo, sgo = B.best_flights(fl, False); bk, nbk, sbk = B.best_flights(fl, True); al = fl['lists']
check('flights: three each way, best first, from every flight of both airports', len(go) == len(bk) == 3 and ngo == len(al['out_DCA']['rows']) + len(al['out_IAD']['rows']) and nbk == len(al['home_DCA']['rows']) + len(al['home_IAD']['rows'])
      and all([B.flight_cost(r, b) for r in x] == sorted(B.flight_cost(r, b) for r in x) for x, b in ((go, False), (bk, True))), (go, bk))
check('flights: no flight that was left out beats a pick, and a pick never hides a better way to the same last flight', all(B.flight_cost(dict(r, port=k[-3:]), k[0] == 'h') >= B.flight_cost((bk if k[0] == 'h' else go)[-1], k[0] == 'h')
      or any((r['airline'], r['via'], r['arrive'], k[-3:]) == (q['airline'], q['via'], q['arrive'], q['port']) for q in (bk if k[0] == 'h' else go)) for k in al for r in al[k]['rows']))
check('flights: the email shows the six picks, how many were found, and which search may have missed some', h.count('nowrap><b>') >= 6 and f'best 3 of {ngo} found' in body and f'best 3 of {ngo} found' in h and sbk == ['IAD'] and 'the Dulles search may have missed some' in body and 'the Dulles search may have missed some' in h and all(B.t12(r['depart']) in h and B.t12(r['arrive']) in body for r in go + bk))
tgo = B.best_flights(fl, False, not_before=B.TODAY_FROM)[0]
check('flights: a fly-today option never offers one that left already', any(B.mins(r['depart']) < B.TODAY_FROM for r in go) and all(B.mins(r['depart']) >= B.TODAY_FROM for r in tgo) and len(tgo) == 3 and B.t12(tgo[0]['depart']) in B.build_html(dict(d, first_night_outside=True, room_in='2026-12-27'), fl, car, stay, None))
one = {'lists': {'out_DCA': {'rows': [dict(airline='AA', via='DFW', arrive='12:31', depart='07:10', price=381, change='no', layover_min=58), dict(airline='AA', via='DFW', arrive='bad', depart=None, price=None)], 'proven': True}}}
check('flights: one flight, a broken row and missing lists do not crash', len(B.best_flights(one, False)[0]) == 1 and B.best_flights(one, True) is None and B.best_flights({'lists': 'x'}, False) is None and B.best_flights({'lists': {'out_DCA': {'rows': [], 'proven': True}, 'out_IAD': {'rows': [], 'proven': True}}}, False)[0] == [])
check('email: car order 4WD then AWD, totals from her page, a price fallback, chains and hours', body.index('4WD  2023 Ram 1500  $354 total') < body.index('AWD  2022 Mazda CX-9  $237 total') < body.index('AWD  2022 Jeep Compass  about $44 a day') and '$25' in body and 'Any pickup or return hour' in body and 'Not listed: 7 two-wheel-drive cars' in body)
OK = ('DCA', 'FAT', '2027-01-12')          # the four links exactly as Phil tapped them on 25 Dec 2026
check('links: each format is byte for byte the one Phil tested', B.google_url(*OK) == 'https://www.google.com/travel/flights/search?tfs=CBwQAhogEgoyMDI3LTAxLTEyKAFqBwgBEgNEQ0FyBwgBEgNGQVRAAUgBcAGCAQsI____________AZgBAg&hl=en&curr=USD'
      and B.united_url(*OK) == 'https://www.united.com/en/us/fsr/choose-flights?f=DCA&t=FAT&d=2027-01-12&tt=1&sc=7&px=1&taxng=1&idx=1'
      and B.american_url(*OK) == 'https://www.aa.com/booking/search?locale=en_US&pax=1&adult=1&type=OneWay&searchType=Revenue&cabin=&carriers=ALL&slices=%5B%7B%22orig%22%3A%22DCA%22%2C%22origNearby%22%3Afalse%2C%22dest%22%3A%22FAT%22%2C%22destNearby%22%3Afalse%2C%22date%22%3A%222027-01-12%22%7D%5D'
      and B.kayak_url(*OK) == 'https://www.kayak.com/flights/DCA-FAT/2027-01-12?sort=bestflight_a')
import html as HH
hrefs = [HH.unescape(x) for x in re.findall(r'<a href="([^"]+)"', h)]; bad = []
for r, back in [(r, False) for r in go] + [(r, True) for r in bk]:
    o, d2, day = ('FAT', r['port'], d['home']) if back else (r['port'], 'FAT', d['out']); u = B.airline_url(r['airline'], o, d2, day)
    if u not in hrefs or u not in body: bad.append((r['airline'], o, d2))
for o, d2, day in (('DCA', 'FAT', d['out']), ('IAD', 'FAT', d['out']), ('FAT', 'DCA', d['home']), ('FAT', 'IAD', d['home'])):
    for u in (B.google_url(o, d2, day), B.kayak_url(o, d2, day)):
        if u not in hrefs or u not in body: bad.append((o, d2, u[:30]))
check('email: links: each pick opens its own route and day; all flights on Google and Kayak for both airports, both ways', not bad, bad)
check('email: links: her cars for the dates, Expedia and Tripadvisor; a bad link is dropped', 'https://turo.com/us/en/drivers/000' in h and 'https://turo.com/us/en/drivers/000' in body and '<a href="https://www.expedia.com/.h1.Hotel-Information?chkin=2026-12-26">Curry Village</a>' in h and '<a href="https://www.tripadvisor.com/Hotel_Review-x">' in h and 'javascript:' not in h)
check('email: no seat counts, no script, balanced tables, small enough to pass on exactly', 'seats' not in h.lower() and '<script' not in h and h.count('<table') == h.count('</table>') and h.count('<div') == h.count('</div>') and len(h) < 20000, len(h))
m2 = B.build(d, None, None, None, None, dict(flights='not given', car='node failed')); h2 = B.build_html(d, None, None, None, None, dict(flights='not given', car='node failed'))
check('email: with nothing read, every part says so and the email is still built', 'flight lists could not be read' in m2['body'] and 'Her cars could not be read (node failed)' in m2['body'] and m2['body'].count('could not be read') >= 5 and 'could not be read' in h2 and B.LODGE_URL in m2['body'])
m3 = B.build(d, {'lists': 'x'}, {'snow_list': 'junk'}, {'expedia_valley': 'junk', 'el_portal': 5, 'lodge_site': {'nights': 'x'}}, None)
h3 = None
try: h3 = B.build_html(d, {'lists': 'x'}, {'snow_list': []}, {'expedia_valley': 'junk', 'el_portal': 5, 'lodge_site': {'nights': 'x'}}, None)
except Exception as e: h3 = None
check('email: junk inputs do not crash the plain text', isinstance(m3['body'], str) and B.LODGE_URL in m3['body'])
dl = dict(d, first_night_outside=True, room_in='2026-12-27', kind='late_fly_today')
m4 = B.build(dl, fl, car, dict(stay, el_portal_tonight=[dict(name='Cedar Lodge', nightly=150, total=150)]), None)
check('email: a fly-today option says tonight is outside the park and gives tonight in El Portal', 'Fly today (Sat 26 Dec)' in m4['body'] and 'Tonight (Sat 26 Dec) you sleep outside the park' in m4['body'] and 'Valley room Sun 27 Dec to Thu 31 Dec (4 nights)' in m4['body'])
mt = B.build(dict(d, test=True), fl, car, stay, None)
check('email: a practice email says so at the top, at the end and in the subject', mt['subject'].startswith('TEST: ') and mt['body'].startswith('THIS IS A TEST') and mt['body'].rstrip().endswith('Nothing here is a call to fly.'))
r = subprocess.run([sys.executable, os.path.join(HERE, 'lookup_block.py'), '--dates', '/nonexistent'], capture_output=True, text=True)
check('email: no dates, no email', r.returncode == 1 and json.loads(r.stdout)['body'] is None)
print(f"{'ALL PASS' if not fails else 'FAILED'} ({fails} failed)")
sys.exit(1 if fails else 0)
