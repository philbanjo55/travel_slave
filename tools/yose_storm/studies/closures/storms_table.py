#!/usr/bin/env python3
"""Storm table for the closure question. Reads (read-only) the station files of tools/yose_storm.
python3 storms_table.py <path to tools/yose_storm>
Valley = USC00049855 (Yosemite Park HQ, 3,970 ft), Hetch = USC00043939 (3,870 ft). Report day d = the 24 h to 8 AM of d.
A storm = a run of consecutive report days with precipitation >= 0.10 in or any new snow at the valley station
(Hetch Hetchy stands in on days the valley sent nothing). Cold season Nov-Apr, winters 2010-11 on."""
import sys, os, csv, gzip, json, datetime as dt
src = sys.argv[1]
D = dt.date; day = dt.timedelta(days=1)

def load(sid):
    out = {}
    for r in csv.reader(gzip.open(os.path.join(src, 'stations', sid + '.csv.gz'), 'rt')):
        if r[0] == 'ID' or r[4] == 'P' or r[5]: continue
        d = D(int(r[1][:4]), int(r[1][4:6]), int(r[1][6:8]))
        out.setdefault(d, {})[r[2]] = int(r[3])
    return out
VAL, HET = load('USC00049855'), load('USC00043939')
ERA = {}
for r in csv.DictReader(gzip.open(os.path.join(src, 'truth', 'era5_daily.csv.gz'), 'rt')):
    ERA[D.fromisoformat(r['date'])] = r

def snow1(S, d):
    x = S.get(d)
    if x is None: return None
    if 'SNOW' in x:
        s = x['SNOW'] / 25.4
        if s >= 2.99 and 'PRCP' in x and x['PRCP'] / 10 * 25 < x['SNOW']: return None   # typing slip, as chase.py
        return s
    if 'SNWD' in x and 'SNWD' in S.get(d - day, {}): return max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
    if x.get('PRCP') == 0: return 0.0
    return None
def prcp1(S, d):
    x = S.get(d)
    if x is None: return None
    if 'PRCP' in x: return x['PRCP'] / 254.0
    if 'MDPR' in x: return x['MDPR'] / 254.0      # multi-day total reported on its last day
    return None
def depth1(S, d):
    x = S.get(d); return None if x is None or 'SNWD' not in x else x['SNWD'] / 25.4

MD = set()      # days covered by a later valley multi-day total (MDPR with DAPR days): their rain is in that total
for _d, _x in VAL.items():
    if 'MDPR' in _x and 'PRCP' not in _x:
        for _k in range(1, _x.get('DAPR', 1)): MD.add(_d - _k * day)
def daily(d):
    """(snow in, precip in, stand-in flag) for report day d"""
    sv, pv = snow1(VAL, d), prcp1(VAL, d)
    sh, ph = snow1(HET, d), prcp1(HET, d)
    flag = ''
    s = sv
    if s is None: s = sh; flag = 'h' if sh else flag
    p = pv
    if p is None and d in MD: p = 0.0 if not ph else 0.001      # counted in the valley's multi-day total; keep the day wet
    elif p is None: p = ph; flag = flag or ('h' if ph else '')
    return s, p, flag

first, last = D(2010, 11, 1), max(d for d in VAL if 'PRCP' in VAL[d])
days = []
d = first
while d <= last:
    if d.month in (11, 12, 1, 2, 3, 4): days.append(d)
    d += day
storms = []; cur = None
for d in days:
    s, p, f = daily(d)
    wet = (p or 0) >= 0.10 or (s or 0) > 0 or (d in MD and (prcp1(HET, d) or 0) >= 0.10)
    if wet:
        if cur and (d - cur['last']).days == 1: cur['days'].append(d)
        else: cur = dict(days=[d]); storms.append(cur)
        cur['last'] = d
for st in storms:
    ds = st['days']; st['first'] = ds[0]
    vals = [daily(x) for x in ds]
    st['snow'] = sum(v[0] or 0 for v in vals)
    st['snow_val'] = sum(snow1(VAL, x) or 0 for x in ds)            # valley station only
    st['snow_het'] = sum(snow1(HET, x) or 0 for x in ds)
    st['max1'] = max(v[0] or 0 for v in vals)
    sn = [v[0] or 0 for v in vals]
    st['max2'] = max(sum(sn[i:i + 2]) for i in range(len(sn)))
    st['max3'] = max(sum(sn[i:i + 3]) for i in range(len(sn)))
    st['prcp'] = sum(v[1] or 0 for v in vals)
    st['prcp_val'] = sum(prcp1(VAL, x) or 0 for x in ds)
    st['prcp_het'] = sum(prcp1(HET, x) or 0 for x in ds)
    st['max1p'] = max(v[1] or 0 for v in vals)
    st['standin'] = sum(1 for v in vals if v[2])
    st['val_missing'] = sum(1 for x in ds if snow1(VAL, x) is None)
    # depth: valley at the end (last reading within the storm or the two days after), and the largest in the storm
    dv = [depth1(VAL, x) for x in ds + [ds[-1] + day, ds[-1] + 2 * day]]
    dh = [depth1(HET, x) for x in ds + [ds[-1] + day]]
    end = next((depth1(VAL, x) for x in (ds[-1], ds[-1] + day, ds[-1] + 2 * day) if depth1(VAL, x) is not None), None)
    st['depth_end'] = end; st['depth_max'] = max([x for x in dv if x is not None], default=None)
    st['depth_end_het'] = depth1(HET, ds[-1])
    st['depth_before'] = next((depth1(VAL, ds[0] - k * day) for k in (1, 2, 3) if depth1(VAL, ds[0] - k * day) is not None), None)
    st['depth_before_het'] = depth1(HET, ds[0] - day)
    st['era_p'] = sum(float(ERA[x]['era_precip_mm']) for x in ds if x in ERA) / 25.4
    st['era_s'] = sum(float(ERA[x]['era_snow_cm']) for x in ds if x in ERA) / 2.54
    st['tmax'] = max((float(ERA[x]['tmax_c']) for x in ds if x in ERA and ERA[x]['tmax_c']), default=None)

# closures (weather part): (label, kind, first weather day, last weather day)  kind: closed = park or valley shut to the public
CLOSURES = [
    ('2011-03 all roads shut + power out (20-24 Mar)', D(2011, 3, 18), D(2011, 3, 27)),
    ('2017-01 valley flood closure (6-10 Jan)', D(2017, 1, 7), D(2017, 1, 10)),
    ('2018-04 valley flood closure (6-8 Apr)', D(2018, 4, 6), D(2018, 4, 8)),
    ('2019-02 all roads shut ~1.5 d (5-6 Feb)', D(2019, 2, 2), D(2019, 2, 6)),
    ('2021-01 Mono wind + snow (19 Jan-1 Feb)', D(2021, 1, 19), D(2021, 1, 30)),
    ('2023-02 record snow (25 Feb-17 Mar)', D(2023, 2, 22), D(2023, 3, 17)),
    ('2024-03 blizzard warning (1-3 Mar)', D(2024, 3, 1), D(2024, 3, 4)),
    ('2023-04 snowmelt flood, east valley (28 Apr-1 May)', D(2023, 4, 28), D(2023, 5, 1)),
    ('2026-02 snow load, trees (19-20 Feb)', D(2026, 2, 16), D(2026, 2, 21)),
]
def tag(st):
    for lab, a, b in CLOSURES:
        if st['first'] <= b and st['last'] >= a: return lab
    return ''
for st in storms: st['closure'] = tag(st)
f = lambda v, n=1: '   -' if v is None else f'{v:.{n}f}'
def row(st):
    return (f"{st['first']}..{st['last'].strftime('%m-%d')} | {len(st['days']):2d} d | snow {st['snow']:5.1f} (valley {st['snow_val']:5.1f}, hetch {st['snow_het']:5.1f}; valley silent {st['val_missing']} d)"
            f" | max 1-day {st['max1']:4.1f} 2-day {st['max2']:4.1f} 3-day {st['max3']:4.1f} | depth before {f(st['depth_before'], 0):>3} end {f(st['depth_end'], 0):>3} max {f(st['depth_max'], 0):>3}"
            f" | precip {st['prcp']:5.2f} (max day {st['max1p']:4.2f}; era5 {st['era_p']:5.2f}) | {st['closure']}")
if __name__ == '__main__':
    print('== storms that overlap a closure')
    for st in storms:
        if st['closure']: print(row(st))
    open_ = [s for s in storms if not s['closure']]
    print('\n== 30 biggest by floor snow that did NOT close the park')
    for st in sorted(open_, key=lambda s: -s['snow'])[:30]: print(row(st))
    print('\n== biggest by precipitation (3.5 in+) that did NOT close the park')
    for st in sorted(open_, key=lambda s: -s['prcp']):
        if st['prcp'] >= 3.5: print(row(st))
    json.dump([{k: (str(v) if isinstance(v, D) else v) for k, v in s.items() if k != 'days'} | {'n': len(s['days'])} for s in storms], open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'storms_all.json'), 'w'), indent=0)
    print('\nstorms in all:', len(storms), 'record to', last)
