#!/usr/bin/env python3
"""Questions 2 and 3: every storm of the camera table (128 storms, winters 2009-2026) against the watches, warnings and
advisories that covered the valley point.

Per storm: the watch(es), warning(s), advisory(ies) whose hazard period overlaps the storm; when each was SENT, how many
hours before the first snow day (lead = 4 AM Pacific of the first snow day minus the time sent: a lead of 48 h+ means
the watch was out on the last morning a next-day flight would still beat the snow); the heights the texts name; the
storm's size and whether the camera saw a shot morning.
Then the 2x2 tables (predictor x outcome) by era, precision of a watch / warning as a storm detector (counted on
episodes: products for the same weather system are one episode), the timing table, and for winters 2017-2026 the
comparison with the mornings the ensemble count first reached 5, 6 and 9 in 10 (out_s0_storms.json).
Writes results_storms.json, storms_nws.csv and out_s2_storms.txt (stdout)."""
import sys, os, json, csv, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'window_count')); sys.path.insert(0, HERE)
import nwlib as N
import wclib as W
C = W.C; day = N.day
EV = N.events(); ST = N.storms()
ENS = {r['sid']: r for r in json.load(open(os.path.join(HERE, 'out_s0_storms.json')))}
H = lambda a, b: round((a - b).total_seconds() / 3600, 1)

def era(wy): return 'A 2009-2019 CAZ096 (big zone)' if wy <= 2019 else ('B 2020-2021 CAZ192 (big zone)' if wy <= 2021 else 'C 2022-2026 CAZ324 (valley zone)')
def era2(wy): return 'big zone (2009-2021)' if wy <= 2021 else 'valley zone (2022-2026)'

SDAYS = collections.defaultdict(list)
for x in csv.DictReader(open(os.path.join(N.CAM, 'storm_days.csv'))):
    if x['role'] == 'snow': SDAYS[x['storm']].append((N.D(x['date']), max(float(x['valley_in'] or 0), float(x['hetch_in'] or 0))))
def main_day(s):
    """the first snow day of the storm that brought 3 in+ (the day before the first morning report of 3 in+ at either
    station); the first snow day if no report reached 3 in. For storms that open with a light day (S072: 1 in on 27 Feb
    2018, the 20 in from 1 March) the watch for the main snow is measured against this day too."""
    big = [d for d, v in sorted(SDAYS[s['sid']]) if v >= 2.95]
    return (big[0] - day) if big else s['S0']
rows = []
for s in ST:
    a, b = N.storm_window(s); t0 = a                      # 4 AM Pacific on the first snow day
    r = dict(sid=s['sid'], winter=s['winter'], era=era(s['winter']), first_report=str(s['F']), last_report=str(s['Lr']), first_snow_day=str(s['S0']),
             valley_in=s['val'], hetch_in=s['het'], tot=s['tot'], station=s['station'], seen=s['seen'], shot=s['shot'], yes=s['yes'],
             covA=s['covA'], covB=s['covB'], cat=s['cat'])
    for lab, kinds in (('watch', N.WATCH), ('warning', N.WARN), ('advisory', N.ADV)):
        ev = sorted(N.events_for(s, kinds), key=lambda e: e['sent'])
        r[lab + '_n'] = len(ev); r[lab + '_keys'] = [e['key'] for e in ev]
        if ev:
            e0 = ev[0]
            r[lab + '_sent'] = e0['sent']; r[lab + '_lead_h'] = H(t0, e0['sent']); r[lab + '_begin'] = e0['begin']; r[lab + '_own_lead_h'] = H(e0['begin'], e0['sent'])
            r[lab + '_before_snow'] = e0['sent'] < t0
        else:
            r[lab + '_sent'] = r[lab + '_lead_h'] = r[lab + '_begin'] = r[lab + '_own_lead_h'] = None; r[lab + '_before_snow'] = False
    ww = sorted(N.events_for(s, N.WATCH + N.WARN), key=lambda e: e['sent'])
    allev = sorted(N.events_for(s, N.WATCH + N.WARN + N.ADV), key=lambda e: e['sent'])
    r['any_ww'] = bool(ww); r['any_product'] = bool(allev)
    r['first_ww_sent'] = ww[0]['sent'] if ww else None; r['first_ww_lead_h'] = H(t0, ww[0]['sent']) if ww else None
    # the text: lowest height named in any watch / warning text for the storm, and in those sent before the snow
    def low(evs, before=None):
        v = []
        for e in evs:
            for p in e['products']:
                if not p['found'] or (before is not None and p['sent'] >= before): continue
                f = N.parse_text(p['text'])
                if f['min_elev']: v.append(f['min_elev'])
        return min(v) if v else None
    def lowsl(evs, before=None):
        v = []
        for e in evs:
            for p in e['products']:
                if not p['found'] or (before is not None and p['sent'] >= before): continue
                f = N.parse_text(p['text'])
                if f['snow_level_min']: v.append(f['snow_level_min'])
        return min(v) if v else None
    r['ww_min_elev'] = low(ww); r['ww_min_elev_before'] = low(ww, t0); r['ww_snow_level'] = lowsl(ww)
    r['any_min_elev'] = low(allev); r['watch_min_elev'] = low([e for e in ww if (e['ph'], e['sig']) in N.WATCH])
    r['names_valley'] = any(e['names_valley_any'] for e in ww)
    # speaks for the valley floor: a height <= 4,500 ft in the text, or a product of the valley's own zone with no height
    r['ww_floor_ok'] = any(N.floor_ok_any(e) for e in ww); r['ww_floor_ok_before'] = any(N.floor_ok_any(e, before=t0) for e in ww)
    r['watch_floor_ok'] = any(N.floor_ok_any(e) for e in ww if (e['ph'], e['sig']) in N.WATCH)
    # the neighbouring park zone (CAZ323, 2021 on): "Yosemite NP outside of the valley"
    pk = sorted(N.events_for(s, N.WATCH + N.WARN, which='CAZ323'), key=lambda e: e['sent']) if s['winter'] >= 2022 else []
    pkw = [e for e in pk if (e['ph'], e['sig']) in N.WATCH]
    r['park_ww'] = bool(pk); r['park_watch'] = bool(pkw); r['park_watch_lead_h'] = H(t0, pkw[0]['sent']) if pkw else None
    r['park_min_elev'] = min((e['min_elev_all'] for e in pk if e['min_elev_all']), default=None)
    r['park_watch_out_m2'] = any(e['sent'] <= N.at4(s['S0'] - 2 * day) for e in pkw); r['park_ww_out_m2'] = any(e['sent'] <= N.at4(s['S0'] - 2 * day) for e in pk)
    r['park_watch_out_m3'] = any(e['sent'] <= N.at4(s['S0'] - 3 * day) for e in pkw)
    fa = None
    for e in ww:
        for p in e['products']:
            if p['found']:
                f = N.parse_text(p['text'])
                if f['floor_amt'] and (fa is None or f['floor_amt'][1] > fa[1]): fa = (f['floor_amt'][0], f['floor_amt'][1], f['floor_clause'])
    r['floor_amt'] = fa
    # watch / warning out at 4 AM Pacific on the mornings before the first snow day
    for k in (1, 2, 3, 4, 5):
        t = N.at4(s['S0'] - k * day)
        r[f'watch_out_m{k}'] = any(e['sent'] <= t and (e['ph'], e['sig']) in N.WATCH for e in ww)          # a watch for this storm had been sent
        r[f'ww_out_m{k}'] = any(e['sent'] <= t for e in ww)                                                 # a watch or a warning for it
        lowk = low(ww, t + dt.timedelta(seconds=1))
        r[f'low_out_m{k}'] = lowk is not None and lowk <= 4500
    md_ = main_day(s); r['main_snow_day'] = str(md_); r['opens_light'] = md_ != s['S0']
    wsel = [x for x in ww if (x['ph'], x['sig']) in N.WATCH]
    r['watch_lead_main_h'] = H(N.at4(md_), wsel[0]['sent']) if wsel else None
    for k in (1, 2, 3, 4):
        t = N.at4(md_ - k * day)
        r[f'watch_out_main_m{k}'] = any(x['sent'] <= t for x in wsel); r[f'ww_out_main_m{k}'] = any(x['sent'] <= t for x in ww)
    e = ENS.get(s['sid'])
    if e:
        for key in ('first5', 'first6', 'first9'):
            r['ens_' + key] = e[key]; r['ens_' + key + '_days'] = (s['S0'] - N.D(e[key])).days if e[key] else None
        r['ens_fly6'] = e['fly6']; r['ens_fly9'] = e['fly9']; r['ens_fly5'] = e['fly5']; r['ens_work'] = e['work']; r['ens_mornings'] = len(e['per_morning'])
        # first morning (4 AM Pacific) with the watch / the watch-or-warning out, as days before the first snow day
        for lab, flt in (('watch', lambda x: (x['ph'], x['sig']) in N.WATCH), ('ww', lambda x: True)):
            c = [x for x in ww if flt(x)]
            if c:
                d = N.local_date(c[0]['sent']);
                if N.at4(d) < c[0]['sent']: d += day
                r[lab + '_first_morning'] = str(d); r[lab + '_first_morning_days'] = (s['S0'] - d).days
            else: r[lab + '_first_morning'] = None; r[lab + '_first_morning_days'] = None
    rows.append(r)

# ------------------------------------------------------------------ print the storm table
print('== every storm (lead = hours from the product being SENT to 4 AM Pacific on the first snow day; negative = sent after)')
print(f"{'storm':5} {'first..last report':17} {'val':>5} {'het':>5} shot | watch: n lead_h  low_ft | warning: n lead_h | adv n | lowest height any text / snow level | floor amount in text | covered")
for r in rows:
    fa = r['floor_amt']
    print(f"{r['sid']:5} {r['first_report']}..{r['last_report'][5:]} {r['valley_in']:5.1f} {r['hetch_in']:5.1f} {'Y' if r['shot'] else ('-' if r['seen'] == 0 else '.'):>4} | "
          f"{r['watch_n']:8} {str(r['watch_lead_h']):>6} {str(r['watch_min_elev']):>7} | {r['warning_n']:10} {str(r['warning_lead_h']):>6} | {r['advisory_n']:5} | "
          f"{str(r['ww_min_elev']):>12} / {str(r['ww_snow_level']):>6} | {(f'{fa[0]:.0f}-{fa[1]:.0f} in' if fa else ''):>10} | {'strong' if r['covA'] else ('6in10' if r['covB'] else ''):6} | {('park zone: watch lead ' + str(r['park_watch_lead_h']) + ' h, low ' + str(r['park_min_elev'])) if r['park_ww'] else ''}")
print()

# ------------------------------------------------------------------ 2x2 tables
def two(sel, pred, outc):
    a = sum(1 for r in sel if pred(r) and outc(r)); b = sum(1 for r in sel if pred(r) and not outc(r))
    c = sum(1 for r in sel if not pred(r) and outc(r)); d = sum(1 for r in sel if not pred(r) and not outc(r))
    return dict(yes_yes=a, yes_no=b, no_yes=c, no_no=d, n=a + b + c + d,
                precision=round(a / (a + b), 2) if a + b else None, recall=round(a / (a + c), 2) if a + c else None,
                base_rate=round((a + c) / (a + b + c + d), 2) if a + b + c + d else None)
PRED = collections.OrderedDict([
    ('watch issued for the storm (any time)', lambda r: r['watch_n'] > 0),
    ('watch sent before the first snow day', lambda r: r['watch_before_snow']),
    ('watch out 48 h+ ahead (last workable morning)', lambda r: r['watch_out_m2']),
    ('warning issued for the storm', lambda r: r['warning_n'] > 0),
    ('watch or warning', lambda r: r['any_ww']),
    ('watch, warning or advisory', lambda r: r['any_product']),
    ('watch / warning text names a height <= 4,500 ft', lambda r: r['ww_min_elev'] is not None and r['ww_min_elev'] <= 4500),
    ('watch / warning text names a height <= 4,000 ft', lambda r: r['ww_min_elev'] is not None and r['ww_min_elev'] <= 4000),
    ('watch / warning text <= 4,500 ft, sent before the snow', lambda r: r['ww_min_elev_before'] is not None and r['ww_min_elev_before'] <= 4500),
    ('any product text (incl. advisory) <= 4,500 ft', lambda r: r['any_min_elev'] is not None and r['any_min_elev'] <= 4500),
    ('watch / warning text snow level <= 4,500 ft', lambda r: r['ww_snow_level'] is not None and r['ww_snow_level'] <= 4500),
    ('watch / warning that speaks for the floor (<= 4,500 ft, or the valley zone with no height)', lambda r: r['ww_floor_ok']),
    ('... sent before the first snow day', lambda r: r['ww_floor_ok_before']),
    ('watch or warning for the valley OR the park zone CAZ323 (2022 on)', lambda r: r['any_ww'] or r['park_ww']),
    ('watch for the valley OR the park zone, out 48 h+ ahead', lambda r: r['watch_out_m2'] or r['park_watch_out_m2']),
])
OUTC = collections.OrderedDict([
    ('shot storm (camera)', (lambda r: r['shot'], lambda r: r['seen'] > 0)),
    ('5 in+ (larger station total)', (lambda r: r['tot'] >= 5, lambda r: True)),
    ('5 in+ at the valley station', (lambda r: r['valley_in'] >= 5, lambda r: True)),
    ('shot storm of 5 in+', (lambda r: r['shot'] and r['tot'] >= 5, lambda r: r['seen'] > 0)),
])
SETS = collections.OrderedDict([
    ('all winters 2009-2026', lambda r: True),
    ('A 2009-2019 CAZ096 (big zone)', lambda r: r['winter'] <= 2019),
    ('B 2020-2021 CAZ192 (big zone)', lambda r: 2020 <= r['winter'] <= 2021),
    ('A+B big zone 2009-2021', lambda r: r['winter'] <= 2021),
    ('C 2022-2026 CAZ324 (valley zone)', lambda r: r['winter'] >= 2022),
    ('ensemble winters 2017-2026', lambda r: r['winter'] >= 2017),
])
TWO = {}
for sname, sf in SETS.items():
    print(f'== 2x2: {sname}')
    for oname, (of, valid) in OUTC.items():
        sel = [r for r in rows if sf(r) and valid(r)]
        print(f'   outcome: {oname}   ({sum(1 for r in sel if of(r))} of {len(sel)} storms)')
        print(f"      {'predictor':86} | pred+out+  pred+out-  pred-out+  pred-out- | precision  recall")
        for pname, pf in PRED.items():
            t = two(sel, pf, of); TWO[f'{sname}|{oname}|{pname}'] = t
            mark = '  (under 10 cases with the predictor)' if t['yes_yes'] + t['yes_no'] < 10 else ''
            print(f"      {pname:86} | {t['yes_yes']:9}  {t['yes_no']:9}  {t['no_yes']:9}  {t['no_no']:9} | {str(t['precision']):>9}  {str(t['recall']):>6}{mark}")
    # storms of 5 in+ only: does the predictor tell the shot ones from the others
    sel = [r for r in rows if sf(r) and r['seen'] > 0 and r['tot'] >= 5]
    print(f'   among storms of 5 in+ only ({len(sel)}): predictor x shot storm')
    for pname, pf in PRED.items():
        t = two(sel, pf, lambda r: r['shot']); TWO[f'{sname}|shot among 5 in+|{pname}'] = t
        print(f"      {pname:86} | {t['yes_yes']:9}  {t['yes_no']:9}  {t['no_yes']:9}  {t['no_no']:9} | {str(t['precision']):>9}  {str(t['recall']):>6}")
    print()

# ------------------------------------------------------------------ episodes: precision of the watch / warning itself
def episodes(kinds, gap_h=12):
    """products of the same weather system as one episode: events whose hazard periods overlap or lie within gap_h"""
    ev = sorted([e for e in EV if (e['ph'], e['sig']) in kinds], key=lambda e: e['begin'])
    out = []
    for e in ev:
        end = max(e['init_end'] or e['end'], e['begin'])
        if out and e['begin'] <= out[-1]['end'] + dt.timedelta(hours=gap_h):
            out[-1]['end'] = max(out[-1]['end'], end); out[-1]['events'].append(e); out[-1]['sent'] = min(out[-1]['sent'], e['sent'])
        else: out.append(dict(begin=e['begin'], end=end, events=[e], sent=e['sent']))
    return out
def floor_snow(a, b):
    """test reading of new snow (valley station, Hetch Hetchy where missing) in the morning reports from the first
    local day of the period to the day after its end; and the valley station alone"""
    d = N.local_date(a); e = N.local_date(b) + day; tot = 0.0; vt = 0.0; miss = 0
    while d <= e:
        s = C.snow(d); v = C.snow1(C.VAL, d)
        if s is None: miss += 1
        else: tot += s
        vt += v or 0
        d += day
    return tot, vt, miss
EP = {}
print('== the watch / warning as a storm detector, by episode (an episode = products for one weather system; Nov-Apr only)')
for lab, kinds in (('watch', N.WATCH), ('warning', N.WARN), ('watch or warning', N.WATCH + N.WARN), ('advisory', N.ADV)):
    eps = [x for x in episodes(kinds) if N.local_date(x['begin']).month in (11, 12, 1, 2, 3, 4)]
    for x in eps:
        x['winter'] = N.wyear(N.local_date(x['begin']))
        x['snow'], x['valley_snow'], x['miss'] = floor_snow(x['begin'], x['end'])
        pad = dt.timedelta(hours=12)
        x['storms'] = [s for s in ST if N.storm_window(s)[0] - pad <= x['end'] and N.storm_window(s)[1] + pad >= x['begin']]
        x['shot'] = any(s['shot'] for s in x['storms']); x['seen'] = any(s['seen'] for s in x['storms'])
        x['min_elev'] = min((e['min_elev_all'] for e in x['events'] if e['min_elev_all']), default=None)
    EP[lab] = {}
    for ename, lo, hi in (('2006-2008 (before the camera table)', 2006, 2008), ('2009-2019 CAZ096', 2009, 2019), ('2020-2021 CAZ192', 2020, 2021), ('2022-2026 CAZ324', 2022, 2026), ('2017-2026', 2017, 2026)):
        v = [x for x in eps if lo <= x['winter'] <= hi]
        if not v: continue
        d = dict(episodes=len(v), with_1in=sum(x['snow'] >= 0.98 for x in v), with_5in=sum(x['snow'] >= 5 for x in v), under_1in=sum(x['snow'] < 0.98 for x in v),
                 with_shot_storm=sum(x['shot'] for x in v), with_storm_in_table=sum(bool(x['storms']) for x in v),
                 low_text=sum(1 for x in v if x['min_elev'] is not None and x['min_elev'] <= 4500),
                 low_text_with_5in=sum(1 for x in v if x['min_elev'] is not None and x['min_elev'] <= 4500 and x['snow'] >= 5),
                 low_text_with_1in=sum(1 for x in v if x['min_elev'] is not None and x['min_elev'] <= 4500 and x['snow'] >= 0.98),
                 low_text_with_shot=sum(1 for x in v if x['min_elev'] is not None and x['min_elev'] <= 4500 and x['shot']))
        EP[lab][ename] = d
        print(f"   {lab:16} {ename:36}: {d['episodes']:3} episodes | 1 in+ on the floor {d['with_1in']:3} | 5 in+ {d['with_5in']:3} | under 1 in (false alarm for the floor) {d['under_1in']:3} | shot storm {d['with_shot_storm']:3}"
              f" || text <= 4,500 ft: {d['low_text']:3}, of them 1 in+ {d['low_text_with_1in']:3}, 5 in+ {d['low_text_with_5in']:3}, shot {d['low_text_with_shot']:3}")
    if lab == 'watch':
        print('   watch episodes with under 1 in on the valley floor, per winter (episodes / under 1 in / under 5 in):')
        per = collections.OrderedDict()
        for wy in range(2006, 2027):
            v = [x for x in eps if x['winter'] == wy]
            per[wy] = dict(episodes=len(v), under_1in=sum(x['snow'] < 0.98 for x in v), under_5in=sum(x['snow'] < 5 for x in v), no_shot=sum(not x['shot'] for x in v) if wy >= 2009 else None)
        print('     ' + '  '.join(f"{wy}: {p['episodes']}/{p['under_1in']}/{p['under_5in']}" for wy, p in per.items()))
        EP['watch_per_winter'] = per
print()

# ------------------------------------------------------------------ timing
def dist(v):
    v = sorted(v); n = len(v)
    if not n: return None
    q = lambda p: v[min(n - 1, int(p * n))]
    return dict(n=n, min=v[0], q25=q(0.25), median=q(0.5), q75=q(0.75), max=v[-1])
TIM = {}
print('== timing: was a watch (or a watch / warning) for the storm already SENT at 4 AM Pacific, k mornings before the first snow day')
print('   (2 mornings before = the last morning a next-day flight is in before the snow; 3 = one day of slack; 1 = too late to be in first)')
for sname, sf in (('all storms', lambda r: True), ('storms of 5 in+', lambda r: r['tot'] >= 5), ('shot storms of 5 in+', lambda r: r['tot'] >= 5 and r['shot']), ('shot storms', lambda r: r['shot'])):
    for ename, ef in SETS.items():
        sel = [r for r in rows if sf(r) and ef(r)]
        if not sel: continue
        d = dict(n=len(sel), watch_any=sum(r['watch_n'] > 0 for r in sel), ww_any=sum(r['any_ww'] for r in sel))
        for k in (1, 2, 3, 4, 5):
            d[f'watch_m{k}'] = sum(r[f'watch_out_m{k}'] for r in sel); d[f'ww_m{k}'] = sum(r[f'ww_out_m{k}'] for r in sel); d[f'low_m{k}'] = sum(r[f'low_out_m{k}'] for r in sel)
        for k in (1, 2, 3, 4):
            d[f'watch_main_m{k}'] = sum(r[f'watch_out_main_m{k}'] for r in sel); d[f'ww_main_m{k}'] = sum(r[f'ww_out_main_m{k}'] for r in sel)
        d['opens_light'] = sum(r['opens_light'] for r in sel)
        d['watch_lead_main_h'] = dist([r['watch_lead_main_h'] for r in sel if r['watch_lead_main_h'] is not None])
        d['park_watch_m2'] = sum(r['park_watch_out_m2'] for r in sel); d['park_watch_m3'] = sum(r['park_watch_out_m3'] for r in sel); d['valley_or_park_watch_m2'] = sum(r['watch_out_m2'] or r['park_watch_out_m2'] for r in sel)
        d['watch_lead_h'] = dist([r['watch_lead_h'] for r in sel if r['watch_lead_h'] is not None])
        d['warning_lead_h'] = dist([r['warning_lead_h'] for r in sel if r['warning_lead_h'] is not None])
        d['watch_own_lead_h'] = dist([r['watch_own_lead_h'] for r in sel if r['watch_own_lead_h'] is not None])
        TIM[f'{sname}|{ename}'] = d
        wl = d['watch_lead_h']
        print(f"   {sname:20} {ename:34} n {d['n']:3} | watch ever {d['watch_any']:3} | watch out at 4 AM: 1 morning before {d['watch_m1']:3}, 2 before {d['watch_m2']:3}, 3 before {d['watch_m3']:3}, 4 before {d['watch_m4']:3}"
              f" | watch or warning: {d['ww_m1']:3} {d['ww_m2']:3} {d['ww_m3']:3} {d['ww_m4']:3} | with text <= 4,500 ft: {d['low_m1']:3} {d['low_m2']:3} {d['low_m3']:3} | watch lead h: " + (f"median {wl['median']}, quartiles {wl['q25']} to {wl['q75']}, range {wl['min']} to {wl['max']}" if wl else '-')
              + f" || measured to the first 3 in+ day instead ({d['opens_light']} storms open with a light day): watch out 1 / 2 / 3 / 4 mornings before {d['watch_main_m1']} {d['watch_main_m2']} {d['watch_main_m3']} {d['watch_main_m4']}"
              + (f" | valley or park-zone watch 2 mornings before: {d['valley_or_park_watch_m2']}" if 'C 2022' in ename else ''))
print()

# ------------------------------------------------------------------ against the ensemble (2017-2026, storms of 5 in+)
print('== winters 2017-2026, storms of 5 in+: the morning a watch was first out vs the morning the ensemble count first reached 5 / 6 / 9 in 10 for that storm')
print('   (days = mornings before the first snow day; 2 = the last workable morning. "fly" = mornings on which the count AND the travel timing both worked)')
print(f"{'storm':5} {'first report':12} {'val':>5} {'het':>5} shot cov   | watch first out (days before) | watch/warning | ens 5in10 6in10 9in10 (days before, any timing) | fly mornings 5/6/9 in 10 | watch vs 6in10 | reason not flown")
CMP = []
for r in rows:
    if r['winter'] < 2017 or r['tot'] < 5: continue
    wd, wwd = r.get('watch_first_morning_days'), r.get('ww_first_morning_days')
    e5, e6, e9 = r.get('ens_first5_days'), r.get('ens_first6_days'), r.get('ens_first9_days')
    cmpv = None if (wd is None or e6 is None) else wd - e6
    c = dict(sid=r['sid'], first_report=r['first_report'], valley_in=r['valley_in'], hetch_in=r['hetch_in'], shot=r['shot'], covA=r['covA'], covB=r['covB'], cat=r['cat'],
             watch_days=wd, ww_days=wwd, ens5_days=e5, ens6_days=e6, ens9_days=e9, fly5=r.get('ens_fly5'), fly6=r.get('ens_fly6'), fly9=r.get('ens_fly9'),
             watch_minus_ens6=cmpv, watch_lead_h=r['watch_lead_h'], ww_min_elev=r['ww_min_elev'], ens_mornings=r.get('ens_mornings'))
    CMP.append(c)
    print(f"{r['sid']:5} {r['first_report']:12} {r['valley_in']:5.1f} {r['hetch_in']:5.1f} {'Y' if r['shot'] else '.':>4} {'A' if r['covA'] else ('B' if r['covB'] else '-'):>3}   | {str(wd):>29} | {str(wwd):>13} | "
          f"{str(e5):>9} {str(e6):>5} {str(e9):>5} {'':24} | {len(r.get('ens_fly5') or []):>8}/{len(r.get('ens_fly6') or [])}/{len(r.get('ens_fly9') or []):<12} | {('watch %+d d' % cmpv) if cmpv is not None else ('no watch' if wd is None else 'no 6in10'):>14} | {r['cat'] if not r['covB'] else ''}")
def cnt(f): return sum(1 for c in CMP if f(c))
SUMC = dict(n=len(CMP), watch=cnt(lambda c: c['watch_days'] is not None), ens6=cnt(lambda c: c['ens6_days'] is not None), ens9=cnt(lambda c: c['ens9_days'] is not None),
            watch_ge2=cnt(lambda c: (c['watch_days'] or -9) >= 2), watch_ge3=cnt(lambda c: (c['watch_days'] or -9) >= 3), watch_ge4=cnt(lambda c: (c['watch_days'] or -9) >= 4),
            ww_ge2=cnt(lambda c: (c['ww_days'] or -9) >= 2),
            ens5_ge2=cnt(lambda c: (c['ens5_days'] or -9) >= 2), ens6_ge2=cnt(lambda c: (c['ens6_days'] or -9) >= 2), ens9_ge2=cnt(lambda c: (c['ens9_days'] or -9) >= 2),
            ens6_ge3=cnt(lambda c: (c['ens6_days'] or -9) >= 3), ens9_ge3=cnt(lambda c: (c['ens9_days'] or -9) >= 3),
            watch_earlier_than_ens6=cnt(lambda c: c['watch_minus_ens6'] is not None and c['watch_minus_ens6'] > 0), same=cnt(lambda c: c['watch_minus_ens6'] == 0),
            watch_later_than_ens6=cnt(lambda c: c['watch_minus_ens6'] is not None and c['watch_minus_ens6'] < 0),
            watch_no_ens6=cnt(lambda c: c['watch_days'] is not None and c['ens6_days'] is None), ens6_no_watch=cnt(lambda c: c['watch_days'] is None and c['ens6_days'] is not None))
print('   summary:', json.dumps(SUMC))
for name, f in (('not flown by the 6-in-10 rule', lambda c: not c['covB']), ('flown', lambda c: c['covB'])):
    v = [c for c in CMP if f(c)]
    print(f"   {name}: n {len(v)} | watch out 2+ mornings before the snow {sum((c['watch_days'] or -9) >= 2 for c in v)} | 3+ {sum((c['watch_days'] or -9) >= 3 for c in v)} | ensemble at 6 in 10 2+ mornings before {sum((c['ens6_days'] or -9) >= 2 for c in v)} | at 5 in 10 {sum((c['ens5_days'] or -9) >= 2 for c in v)}")

N.jdump(dict(storms=rows, two_by_two=TWO, episodes=EP, timing=TIM, vs_ensemble=CMP, vs_ensemble_summary=SUMC), 'results_storms.json')
with open(os.path.join(HERE, 'storms_nws.csv'), 'w', newline='') as f:
    cols = ['sid', 'winter', 'era', 'first_report', 'last_report', 'first_snow_day', 'valley_in', 'hetch_in', 'tot', 'seen', 'shot', 'covA', 'covB', 'cat',
            'watch_n', 'watch_sent', 'watch_lead_h', 'watch_own_lead_h', 'watch_before_snow', 'watch_out_m1', 'watch_out_m2', 'watch_out_m3', 'watch_out_m4',
            'warning_n', 'warning_sent', 'warning_lead_h', 'advisory_n', 'advisory_lead_h', 'ww_min_elev', 'ww_min_elev_before', 'ww_snow_level', 'watch_min_elev', 'any_min_elev', 'names_valley', 'floor_amt',
            'main_snow_day', 'opens_light', 'watch_lead_main_h', 'watch_out_main_m2', 'ww_floor_ok', 'ww_floor_ok_before', 'park_ww', 'park_watch', 'park_watch_lead_h', 'park_min_elev',
            'ens_first5', 'ens_first6', 'ens_first9', 'watch_first_morning', 'ww_first_morning']
    w = csv.DictWriter(f, cols, extrasaction='ignore'); w.writeheader()
    for r in rows: w.writerow({k: r.get(k) for k in cols})
