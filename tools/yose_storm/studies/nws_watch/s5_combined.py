#!/usr/bin/env python3
"""Question 5: NWS products as a second trigger. Simulated over the big forecasts (Jan 2017 - Mar 2026) with the
project's travel logic (simlib = arrive.simulate 'last' with plug-in points), graded on strict prizes, park-open prizes
and camera shot mornings. The stored A0 and B are reproduced first (exit 1 if not).

NWS state on morning i = what had been SENT by 4 AM Pacific (7 AM Eastern) that morning:
   watch   a Winter Storm Watch for the valley's zone in effect whose hazard has not started yet
   ww      that, or a Winter Storm Warning already sent for a hazard that has not started yet (a watch upgraded early)
   low     the newest text of that product names a height at or under 4,500 ft (the valley floor is 4,000 ft)
Variants (all with the stored travel test unless marked 'NWS timing'):
   A0, B, E5 (count >= 5 in 10 alone)                                  references
   C5a / C5al    count >= 5 in 10 AND watch (/ AND low)                  the rule in the brief
   C5w / C5wl    count >= 5 in 10 AND ww (/ AND low)
   C6w / C6wl    count >= 6 in 10 AND ww (/ low)                         which lower-bar calls a watch would keep
   S6w / S6wl    9 in 10, OR 6 in 10 with ww (/ low)                     'ensemble 6 in 10 + watch = strong'
   S5w / S5wl    9 in 10, OR 5 in 10 with ww (/ low)
   C3wl          count >= 3 in 10 AND ww AND low                         exploratory
   T5w / T5wl / T6w / T3wl   as C.., but the travel test is the NWS hazard start (a product out whose hazard starts
                 between 6 PM tomorrow and 6 PM the day after, and no product in effect whose hazard covers any time
                 before 6 PM tomorrow) instead of the forecast's 'tomorrow dry, snow the day after'
   U..           either travel test: the stored one OR the NWS hazard start (U9, U9a, U6: the count alone decides,
                 the watch only supplies the second travel test)
   WA / WAl / WAl4  the watch alone (no ensemble): fly tomorrow on the morning a watch (or early warning) is out whose
                 hazard starts between 6 PM tomorrow and 6 PM the day after; stay to the day after the first day the
                 hazard is over (+1, then up to 3 more as every trip here). l = text <= 4,500 ft, l4 = <= 4,000 ft.
                 Also run on winters 2009-2016 (no ensemble needed; no closure record there).
Writes results_combined.json and out_s5_combined.txt (stdout)."""
import sys, os, json, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import simlib as S
W = S.W; N = S.N; AR = S.AR; C = S.C; day = S.day
W.setup()
EV = N.events(); ST = N.storms()
ENS = {r['sid']: r for r in json.load(open(os.path.join(HERE, 'out_s0_storms.json')))}

STRICT_START = True      # the NWS travel test also needs no earlier floor-level hazard between now and tomorrow evening (hazard_before)
# ------------------------------------------------------------------ NWS state at 4 AM Pacific on morning i
def afd45(i, cap=4500):
    """the newest forecast discussion sent before 4 AM Pacific on i names a snow level at or under cap"""
    a = N.afd_before(N.at4(i))
    if a is None: return False
    f = N.afd_facts(a[1])
    return f['sl_min'] is not None and f['sl_min'] <= cap
def state(i, kinds, low=None, L=None, which='point', afd=False):
    """events of `kinds` sent by 4 AM Pacific on i, still in effect, hazard not yet started (and starting no later than
    the aimed clear day if L is given). low: the newest text sent by then speaks for the valley floor (names a height
    <= low, or is a product of the valley's own zone that names no height: nwlib.floor_ok). afd=True: the low test may
    also be met by the newest forecast discussion naming a snow level <= low."""
    t = N.at4(i); out = []
    for e in N.events(which):
        if (e['ph'], e['sig']) not in kinds or not N.in_effect(e, t) or e['begin'] <= t: continue
        if L is not None and e['begin'] > N.at4(i + (L + 1) * day): continue
        f, p = N.facts_at(e, t)
        if low is not None:
            ok = N.floor_ok(e, f, low) if which == 'point' else (f is not None and f['min_elev'] is not None and f['min_elev'] <= low)
            if not ok and not (afd and afd45(i, low)): continue
        out.append((e, f))
    return out
def hazard_before(i, kinds, low, hour, which='point'):
    """a product of `kinds` in effect at 4 AM Pacific on i (started or not) whose hazard covers some time between now
    and `hour` tomorrow, and (if low is given) speaks for the valley floor: then NWS itself has the snow starting
    before the traveller could be in, and the NWS travel test fails. (Without this, 14 Mar 2020 passed on a watch for
    Monday while a warning for that same evening was in effect.)"""
    t = N.at4(i); a = N.at_local(i + day, hour)
    for e in N.events(which):
        if (e['ph'], e['sig']) not in kinds or not N.in_effect(e, t): continue
        end = max(e['init_end'] or e['end'], e['end'])
        if not (e['begin'] < a and end > t): continue
        if low is not None:
            f, p = N.facts_at(e, t)
            ok = N.floor_ok(e, f, low) if which == 'point' else (f is not None and f['min_elev'] is not None and f['min_elev'] <= low)
            if not ok: continue
        return True
    return False
WW = N.WATCH + N.WARN
def g(kinds, low=None, afd=False, park=False):
    """gate on the trigger. park=True: a product of the neighbouring park zone CAZ323 also counts (2021 on)"""
    def f(i, L):
        if state(i, kinds, low, L, afd=afd): return True
        return park and bool(state(i, kinds, low, L, which='CAZ323', afd=afd))
    return f
def nws_timing(kinds, low=None, hour=18, afd=False, park=False):
    """travel test from the NWS hazard start: a product out whose hazard starts between `hour` tomorrow and `hour`
    the day after (Pacific). hour 18 = he is in by the evening before; 12 = a looser reading"""
    def f(run, i, L):
        a, b = N.at_local(i + day, hour), N.at_local(i + 2 * day, hour)
        if STRICT_START and (hazard_before(i, WW, low, hour) or (park and hazard_before(i, WW, low, hour, 'CAZ323'))): return None
        st = state(i, kinds, low, afd=afd) + (state(i, kinds, low, which='CAZ323', afd=afd) if park else [])
        return 2 if any(a <= e['begin'] < b for e, _ in st) else None
    return f
def watch_alone(kinds, low=None, hour=18, afd=False, park=False):
    def cand(run, i):
        a, b = N.at_local(i + day, hour), N.at_local(i + 2 * day, hour); out = []
        if STRICT_START and (hazard_before(i, WW, low, hour) or (park and hazard_before(i, WW, low, hour, 'CAZ323'))): return out
        for e, f in state(i, kinds, low, afd=afd) + (state(i, kinds, low, which='CAZ323', afd=afd) if park else []):
            if not (a <= e['begin'] < b): continue
            end = max(e['init_end'] or e['end'], e['begin']); le = end.astimezone(N.PT)
            X = le.date() if le.hour < 10 else le.date() + day
            L = max((X - i).days, 2)
            out.append((1.0, L, 1, 2))
        return out
    return cand

# ------------------------------------------------------------------ reproduce
A0 = S.run_big(S.stored_cand(0.9)); B = S.run_big(S.stored_cand(0.6))
refA = AR.trips(W.BIG, 0.9, (3, 8), 'last'); refB = AR.trips(W.BIG, 0.6, (3, 8), 'last')
def same(a, b):
    return [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in a] == [(t['src'], t['i'], t['X'], t['A'], t['out'], t['nights']) for t in b]
okA, okB = same(A0, refA), same(B, refB)
tA, tB = S.tally(A0), S.tally(B)
print(f"reproduce A0: {tA['trips']} trips / {tA['prize']} prizes / park open {tA['park_open']} / camera {tA['camera_shot']} | same as arrive.py trip for trip: {okA}")
print(f"reproduce B : {tB['trips']} trips / {tB['prize']} prizes / park open {tB['park_open']} / camera {tB['camera_shot']} | same as arrive.py trip for trip: {okB}")
if not (okA and okB and (tA['trips'], tA['prize'], tA['park_open'], tA['camera_shot']) == (8, 8, 7, 7) and (tB['trips'], tB['prize'], tB['park_open'], tB['camera_shot']) == (15, 12, 9, 13)):
    print('NOT REPRODUCED'); sys.exit(1)
print('REPRODUCED\n')

# ------------------------------------------------------------------ the variants
V = collections.OrderedDict()
V['A0  9 in 10 (stored strong rule)'] = A0
V['B   6 in 10 (stored lower bar)'] = B
V['E5  5 in 10 alone'] = S.run_big(S.stored_cand(0.5))
V['E3  3 in 10 alone'] = S.run_big(S.stored_cand(0.3))
V['C5a  5 in 10 + watch'] = S.run_big(S.stored_cand(0.5, g(N.WATCH)))
V['C5al 5 in 10 + watch + text <= 4,500 ft  (the brief\'s rule)'] = S.run_big(S.stored_cand(0.5, g(N.WATCH, 4500)))
V['C5w  5 in 10 + watch or early warning'] = S.run_big(S.stored_cand(0.5, g(WW)))
V['C5wl 5 in 10 + watch or early warning + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.5, g(WW, 4500)))
V['C6w  6 in 10 + watch or early warning'] = S.run_big(S.stored_cand(0.6, g(WW)))
V['C6wl 6 in 10 + watch or early warning + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.6, g(WW, 4500)))
V['S6w  9 in 10, or 6 in 10 + watch or early warning'] = S.run_big(S.stored_cand(0.9, lo_share=0.6, lo_gate=g(WW)))
V['S6wl 9 in 10, or 6 in 10 + watch or early warning + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.9, lo_share=0.6, lo_gate=g(WW, 4500)))
V['S5w  9 in 10, or 5 in 10 + watch or early warning'] = S.run_big(S.stored_cand(0.9, lo_share=0.5, lo_gate=g(WW)))
V['S5wl 9 in 10, or 5 in 10 + watch or early warning + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.9, lo_share=0.5, lo_gate=g(WW, 4500)))
V['C3wl 3 in 10 + watch or early warning + text <= 4,500 ft (exploratory)'] = S.run_big(S.stored_cand(0.3, g(WW, 4500)))
V['C5wA 5 in 10 + watch or early warning + (text <= 4,500 ft or discussion snow level <= 4,500 ft)'] = S.run_big(S.stored_cand(0.5, g(WW, 4500, afd=True)))
V['C5pA 5 in 10 + watch / early warning for the valley OR the park zone + (text or discussion <= 4,500 ft)'] = S.run_big(S.stored_cand(0.5, g(WW, 4500, afd=True, park=True)))
V['C5p  5 in 10 + watch / early warning for the valley OR the park zone + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.5, g(WW, 4500, park=True)))
V['C6p  6 in 10 + watch / early warning for the valley OR the park zone + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.6, g(WW, 4500, park=True)))
V['S5p  9 in 10, or 5 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.9, lo_share=0.5, lo_gate=g(WW, 4500, park=True)))
V['SB5p 6 in 10, or 5 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft'] = S.run_big(S.stored_cand(0.6, lo_share=0.5, lo_gate=g(WW, 4500, park=True)))
V['SB3p 6 in 10, or 3 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft (exploratory)'] = S.run_big(S.stored_cand(0.6, lo_share=0.3, lo_gate=g(WW, 4500, park=True)))
V['SB5d 6 in 10, or 5 in 10 + discussion snow level <= 4,500 ft'] = S.run_big(S.stored_cand(0.6, lo_share=0.5, lo_gate=lambda i, L: afd45(i)))
V['C5d  5 in 10 + discussion names a snow level <= 4,500 ft (no watch needed)'] = S.run_big(S.stored_cand(0.5, lambda i, L: afd45(i)))
V['S5d  9 in 10, or 5 in 10 + discussion snow level <= 4,500 ft'] = S.run_big(S.stored_cand(0.9, lo_share=0.5, lo_gate=lambda i, L: afd45(i)))
V['T6w  6 in 10 + watch or early warning, NWS timing (hazard starts after 6 PM tomorrow)'] = S.run_big(S.stored_cand(0.6, g(WW), timing=nws_timing(WW)))
V['T5w  5 in 10 + watch or early warning, NWS timing'] = S.run_big(S.stored_cand(0.5, g(WW), timing=nws_timing(WW)))
V['T5wl 5 in 10 + watch or early warning + text <= 4,500 ft, NWS timing'] = S.run_big(S.stored_cand(0.5, g(WW, 4500), timing=nws_timing(WW, 4500)))
V['T5wl12 as T5wl, hazard starts after NOON tomorrow'] = S.run_big(S.stored_cand(0.5, g(WW, 4500), timing=nws_timing(WW, 4500, hour=12)))
V['T5wA 5 in 10 + watch or early warning + (text or discussion <= 4,500 ft), NWS timing'] = S.run_big(S.stored_cand(0.5, g(WW, 4500, afd=True), timing=nws_timing(WW, 4500, afd=True)))
V['T5p  5 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft, NWS timing'] = S.run_big(S.stored_cand(0.5, g(WW, 4500, park=True), timing=nws_timing(WW, 4500, park=True)))
V['T5p12 as T5p, hazard starts after NOON tomorrow'] = S.run_big(S.stored_cand(0.5, g(WW, 4500, park=True), timing=nws_timing(WW, 4500, hour=12, park=True)))
V['T3p  3 in 10 + watch / early warning (valley or park zone) + text <= 4,500 ft, NWS timing (exploratory)'] = S.run_big(S.stored_cand(0.3, g(WW, 4500, park=True), timing=nws_timing(WW, 4500, park=True)))
V['T3wl 3 in 10 + watch or early warning + text <= 4,500 ft, NWS timing (exploratory)'] = S.run_big(S.stored_cand(0.3, g(WW, 4500), timing=nws_timing(WW, 4500)))
V['WA   watch (or early warning) alone, NWS timing'] = S.run_big(watch_alone(WW))
V['WAl  watch alone + text <= 4,500 ft'] = S.run_big(watch_alone(WW, 4500))
V['WAl4 watch alone + text <= 4,000 ft'] = S.run_big(watch_alone(WW, 4000))
V['WAlA watch alone + (text or discussion <= 4,500 ft)'] = S.run_big(watch_alone(WW, 4500, afd=True))
V['WAl12 watch alone + text <= 4,500 ft, hazard starts after NOON tomorrow'] = S.run_big(watch_alone(WW, 4500, hour=12))
V['WAp  watch alone (valley or park zone) + text <= 4,500 ft'] = S.run_big(watch_alone(WW, 4500, park=True))
V['WAp12 watch alone (valley or park zone) + text <= 4,500 ft, hazard starts after NOON tomorrow'] = S.run_big(watch_alone(WW, 4500, hour=12, park=True))
V['WAa  Winter Storm Watch only (no early warning) alone'] = S.run_big(watch_alone(N.WATCH))
# either timing: the stored test OR the NWS hazard start
def either(kinds, low=None):
    nt = nws_timing(kinds, low)
    return lambda run, i, L: S.ens_timing(run, i, L) or nt(run, i, L)
V['U5wl 5 in 10 + watch or early warning + text <= 4,500 ft, either timing'] = S.run_big(S.stored_cand(0.5, g(WW, 4500), timing=either(WW, 4500)))
def cand_U9B(run, i):
    a = S.stored_cand(0.9)(run, i)
    b = S.stored_cand(0.5, g(WW, 4500), timing=either(WW, 4500))(run, i)
    seen = {x[1] for x in a}
    return a + [x for x in b if x[1] not in seen]
V['U9B  9 in 10 with the stored timing, or 5 in 10 + watch (<= 4,500 ft) with either timing'] = S.run_big(cand_U9B)
V['U9   9 in 10, stored timing OR a floor-level watch / early warning whose hazard starts after 6 PM tomorrow'] = S.run_big(S.stored_cand(0.9, timing=either(WW, 4500)))
V['U9a  9 in 10, stored timing OR any watch / early warning whose hazard starts after 6 PM tomorrow'] = S.run_big(S.stored_cand(0.9, timing=either(WW)))
def _loose(f):
    def run(*a, **k):
        global STRICT_START
        STRICT_START = False
        try: return f(*a, **k)
        finally: STRICT_START = True
    return run
V['U9x  as U9, but NOT asking that no earlier floor-level hazard is in effect (first version of the NWS travel test)'] = _loose(S.run_big)(S.stored_cand(0.9, timing=either(WW, 4500)))
V['U6   6 in 10, stored timing OR a floor-level watch / early warning whose hazard starts after 6 PM tomorrow'] = S.run_big(S.stored_cand(0.6, timing=either(WW, 4500)))

# the watch alone on the winters before the ensemble record (no run needed): every usable Nov-Mar morning 2008-11 .. 2016-12
early = []
d = dt.date(2008, 11, 1)
while d < dt.date(2017, 1, 1):
    if C.usable(d): early.append(d)
    d += day
def run_early(cand): return [S.as_dict(t) for t in S.simulate(early, cand, run=None, src='nws')]
VE = collections.OrderedDict()
VE['WA   watch (or early warning) alone, winters 2009-2016 (old big zone)'] = run_early(watch_alone(WW))
VE['WAl  watch alone + text <= 4,500 ft, winters 2009-2016'] = run_early(watch_alone(WW, 4500))
VE['WAl4 watch alone + text <= 4,000 ft, winters 2009-2016'] = run_early(watch_alone(WW, 4000))

# ------------------------------------------------------------------ tables
def storm_of(f):
    """storms whose snow days (first snow day .. last report + 2) overlap the stay"""
    a, b = N.D(f['stay_from']), N.D(f['stay_to'])
    return [s for s in ST if s['S0'] <= b and s['Lr'] + 2 * day >= a]
keyA = {S.key(t) for t in A0}; keyB = {S.key(t) for t in B}
staysB = [(W.stay_days(t)[0], W.stay_days(t)[-1]) for t in B]; staysA = [(W.stay_days(t)[0], W.stay_days(t)[-1]) for t in A0]
def overlaps(f, stays):
    a, b = N.D(f['stay_from']), N.D(f['stay_to'])
    return any(x <= b and y >= a for x, y in stays)
MISSED16 = [s for s in ST if 2017 <= s['winter'] <= 2026 and s['tot'] >= 5 and not s['covB'] and s['cat'] != 'no_forecast' and not (s['F'].month == 4)]
print('the storms of 5 in+ the rules did not fly (winters 2017-2026, forecast in the test, not April):', len(MISSED16), [s['sid'] for s in MISSED16])
RES = {}
print()
print(f"{'variant':104} | trips | strict prize | park open | camera shot / none / cannot say | nothing | in first | days | new vs A0 | new vs B | A0 trips lost | of the {len(MISSED16)} missed storms covered (shot morning inside)")
for name, tr in list(V.items()) + list(VE.items()):
    cl = name in V
    tl = S.tally(tr, closures=cl); F = [S.facts(t, cl) for t in tr]
    for f in F:
        st = storm_of(f); f['storms'] = [s['sid'] for s in st]; f['storm_in'] = [(s['val'], s['het']) for s in st]
        f['new_vs_A0'] = not overlaps(f, staysA); f['new_vs_B'] = not overlaps(f, staysB)
    lostA = [k for k in keyA if not any(overlaps(dict(stay_from=str(W.stay_days(t)[0]), stay_to=str(W.stay_days(t)[-1])), [(N.D(f['stay_from']), N.D(f['stay_to']))]) for f in F for t in A0 if S.key(t) == k)] if cl else []
    cov = []; covshot = []
    for s in MISSED16:
        for f in F:
            a, b = N.D(f['stay_from']), N.D(f['stay_to'])
            if s['S0'] <= b and s['Lr'] + 2 * day >= a:
                if s['sid'] not in cov: cov.append(s['sid'])
                if any(a <= N.D(y) <= b for y in s['yes']) and s['sid'] not in covshot: covshot.append(s['sid'])
    RES[name] = dict(tally=tl, trips=F, a0_lost=lostA, missed_covered=cov, missed_covered_with_shot=covshot)
    nA = sum(f['new_vs_A0'] for f in F); nB = sum(f['new_vs_B'] for f in F)
    mark = '  (under 10 trips)' if tl['trips'] < 10 else ''
    print(f"{name:104} | {tl['trips']:5} | {tl['prize']:12} | {str(tl['park_open']):>9} | {tl['camera_shot']:11} / {tl['camera_no']} / {tl['camera_unseen']}          | {tl['nothing']:7} | {tl['in_first']:8} | {tl['days']:4} | {nA:9} | {nB:8} | {len(lostA):13} | {len(cov)} ({len(covshot)}) {','.join(cov)}{mark}")
print()
for name, r in RES.items():
    print('==', name)
    for f in r['trips']:
        tag = 'A0' if f['decided'] in keyA else ('B' if f['decided'] in keyB else ('new' if f['new_vs_B'] else 'in a B stay'))
        print(f"   decided {f['decided']} fly {f['fly']} aimed {f['aimed_clear_day']} stay {f['stay_from']}..{f['stay_to'][5:]} ({f['days_on_site']} d) share {f['share']:.2f} | {f['out']:12} | park-open prize {str(f['park_open_prize']):5} | camera yes {len(f['camera_yes'])} of {f['camera_seen']} seen | in first {f['in_first']} | storms {','.join(f['storms']) or '-'} {f['storm_in']} | {tag}")
print()

# ------------------------------------------------------------------ the missed storms, morning by morning
print('== the missed storms of 5 in+, the four mornings before the first snow day (4 AM Pacific): count for that storm | level | forecast start (days ahead) / tomorrow dry | watch out | early warning out | lowest height in the newest text | NWS hazard start (Pacific)')
MS = []
for s in MISSED16:
    e = ENS[s['sid']]
    print(f"{s['sid']} first report {s['F']} (first snow day {s['S0']}), valley {s['val']} in, Hetch Hetchy {s['het']} in, shot {s['shot']}, reason in the camera check: {s['cat']}")
    row = dict(sid=s['sid'], first_report=str(s['F']), first_snow_day=str(s['S0']), valley_in=s['val'], hetch_in=s['het'], shot=s['shot'], cat=s['cat'], mornings=[])
    for k in (5, 4, 3, 2, 1):
        i = s['S0'] - k * day; pm = e['per_morning'].get(str(i))
        wa = state(i, N.WATCH); wr = state(i, N.WARN)
        allp = wa + wr
        pk = state(i, WW, which='CAZ323') if s['winter'] >= 2022 else []
        ad = N.afd_before(N.at4(i)); af = N.afd_facts(ad[1]) if ad else None
        low = min((f['min_elev'] for ev, f in allp if f and f['min_elev']), default=None)
        beg = min((ev['begin'] for ev, f in allp), default=None)
        nt = any(N.at_local(i + day, 18) <= ev['begin'] < N.at_local(i + 2 * day, 18) for ev, f in allp)
        m = dict(morning=str(i), days_before=k, count=(f"{pm['k']} of {pm['tot']}" if pm else None), level=pm['level'] if pm else None, sf=pm['sf'] if pm else None, dry=pm['dry'] if pm else None,
                 watch=[ev['key'] for ev, f in wa], warning=[ev['key'] for ev, f in wr], low=low, hazard_start=beg.astimezone(N.PT).strftime('%a %d %b %H:%M') if beg else None, nws_timing=nt,
                 park_zone=[ev['key'] for ev, f in pk], park_low=min((f['min_elev'] for ev, f in pk if f and f['min_elev']), default=None), afd_snow_level=af['sl_min'] if af else None, afd_big=af['big'] if af else None)
        row['mornings'].append(m)
        print(f"    {k} before ({i}): {str(m['count']):>9} {str(m['level']):12} start +{m['sf']} dry {m['dry']} | watch {'YES' if wa else 'no ':3} | early warning {'YES' if wr else 'no ':3} | {str(low):>5} ft | hazard starts {m['hazard_start']} | NWS timing says fly tomorrow: {nt}"
              + (f" | park zone product {'YES' if pk else 'no'} ({m['park_low']} ft)" if s['winter'] >= 2022 else '') + f" | discussion snow level {m['afd_snow_level']}, heavy-snow words {m['afd_big']}")
    MS.append(row)
N.jdump(dict(variants=RES, missed_storms=MS, missed16=[s['sid'] for s in MISSED16]), 'results_combined.json')
