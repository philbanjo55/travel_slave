#!/usr/bin/env python3
"""How many snow storms reach the Yosemite Valley floor in a winter, and does El Nino change it? (Phil, 23 Dec 2026:
"How many storms are they gonna be calling for".)   python3 season.py [--json out.json]
Record: GHCN daily, Yosemite Park Headquarters (USC00049855), Hetch Hetchy (USC00043939) where the valley has no usable
value, winters 1950-51 on (season/*.csv.gz: SNOW, SNWD, PRCP rows of the NOAA by-station files, to 31 Oct 2026).
A storm = consecutive reports with snow, 3 in+ in all, dated by its first day. A winter counts if 90% of its Nov-Mar
days have a usable value. El Nino index: NOAA ONI, Dec-Feb value (truth/oni.txt).
Two independent checkers reran this from the raw files (23 Dec 2026): "about 3 in Jan-Mar, usually 2 to 5, El Nino
makes no difference" holds on every definition tried; a single winter's count is only good to +/- 1 or 2."""
import csv, gzip, os, sys, json, datetime as dt, statistics as st
here = os.path.dirname(os.path.abspath(__file__)); D = dt.date; day = dt.timedelta(days=1)
def load(sid):
    out = {}
    for r in csv.reader(gzip.open(os.path.join(here, 'season', sid + '.csv.gz'), 'rt')):
        if r[0] == 'ID' or r[4] == 'P' or r[5]: continue          # P = "missing, presumed zero"; Q flag = failed checks
        out.setdefault(D(int(r[1][:4]), int(r[1][4:6]), int(r[1][6:8])), {})[r[2]] = int(r[3])
    return out
VAL, HET = load('USC00049855'), load('USC00043939')
def snow1(S, d):
    x = S.get(d)
    if x is None: return None
    if 'SNOW' in x:
        s = x['SNOW'] / 25.4
        if s >= 2.99 and 'PRCP' in x and x['PRCP'] / 10 * 25 < x['SNOW']: return None      # more than 25:1 = a typing slip
        if s == 0 and 'SNWD' in x and 'SNWD' in S.get(d - day, {}): s = max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
        return s
    if 'SNWD' in x and 'SNWD' in S.get(d - day, {}): return max(0.0, (x['SNWD'] - S[d - day]['SNWD']) / 25.4)
    return 0.0 if x.get('PRCP') == 0 else None
def snow(d):
    v = snow1(VAL, d); return v if v is not None else snow1(HET, d)
oni = {}
for l in open(os.path.join(here, 'truth', 'oni.txt')):
    p = l.split()
    if len(p) == 4 and p[0] == 'DJF': oni[int(p[1])] = float(p[3])
res = {}
for w in range(1951, 2027):
    days = [D(w - 1, 11, 1) + k * day for k in range((D(w, 3, 31) - D(w - 1, 11, 1)).days + 1)]
    storms = []; cur = None
    for d in days:
        s = snow(d)
        if s:
            if cur and (d - cur['last']).days <= 1: cur['last'] = d; cur['in'] += s
            else: cur = dict(first=d, last=d); cur['in'] = s; storms.append(cur)
    big = [x for x in storms if x['in'] >= 2.99]
    res[w] = dict(cov=round(sum(1 for d in days if snow(d) is not None) / len(days), 2), all=len(big),
                  jan_mar=sum(1 for x in big if x['first'] >= D(w, 1, 1)), by_dec31=sum(1 for x in big if x['first'] < D(w, 1, 1)),
                  march=sum(1 for x in big if x['first'].month == 3), oni=oni.get(w))
good = [w for w in res if res[w]['cov'] >= 0.9]
def summ(ws, k='jan_mar'):
    v = [res[w][k] for w in ws]
    return dict(winters=len(v), median=st.median(v), mean=round(st.mean(v), 1), low=min(v), high=max(v), none=sum(1 for x in v if x == 0), one_or_none=sum(1 for x in v if x <= 1))
out = dict(winters=res, good=good, jan_mar=summ(good), nov_mar=summ(good, 'all'),
           quartiles=st.quantiles([res[w]['jan_mar'] for w in good], n=4),
           hist={str(n): sum(1 for w in good if res[w]['jan_mar'] == n) for n in range(0, 10)},
           la_nina=summ([w for w in good if (oni.get(w) or 0) <= -0.5]), neutral=summ([w for w in good if -0.5 < (oni.get(w) or 0) < 0.5]),
           el_nino=summ([w for w in good if (oni.get(w) or 0) >= 0.5]), strong=summ([w for w in good if (oni.get(w) or 0) >= 1.0]),
           very_strong={str(w): res[w]['jan_mar'] for w in res if (oni.get(w) or 0) >= 1.5},
           since_2012=summ([w for w in good if w >= 2012]), march_any=sum(1 for w in good if res[w]['march'] > 0),
           slow_start=summ([w for w in good if res[w]['by_dec31'] <= 1]), busy_start=summ([w for w in good if res[w]['by_dec31'] >= 2]))
for k in ('jan_mar', 'nov_mar', 'quartiles', 'hist', 'la_nina', 'neutral', 'el_nino', 'strong', 'very_strong', 'since_2012', 'march_any', 'slow_start', 'busy_start'): print(k, out[k])
if '--json' in sys.argv: json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
