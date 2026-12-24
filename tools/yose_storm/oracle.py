#!/usr/bin/env python3
"""An independent rebuild of the watcher's level logic (reviewer 5). It shares NO code with chase.py / watch.py / ab.py /
arrive.py: its own file reader, its own temperature fill, its own snow table (typed from the doc), its own counting.
Compared with watch.py on every stored day with BOTH forecasts given together (which no existing test does)."""
import sys, os, json, datetime as dt, collections
import test_synth_lib as hx
from test_synth_lib import run, stored, day
SCALE = {'ecmwf': 0.907, 'gefs': 0.725}; NOM = {'ecmwf': 50, 'gefs': 31}
ORDER = ['none', 'WATCHING', 'UNDER THE BAR', 'LATE', 'HEADS-UP', 'POSSIBLE', 'FLY TOMORROW']
TABLE = [(-2, 7.0), (-1, 5.5), (0, 5.3), (1, 3.7), (2, 1.5), (3, 1.0), (4, 0.67), (5, 0.0)]

def inches_per_inch(c):
    if c <= -2: return 7.0
    if c >= 5: return 0.0
    for i in range(len(TABLE) - 1):
        (x0, y0), (x1, y1) = TABLE[i], TABLE[i + 1]
        if x0 <= c <= x1: return y0 + (y1 - y0) * (c - x0) / (x1 - x0)

class V:      # one version of one run
    def __init__(self, P, T, scale):
        self.P = P; self.rep = {}; self.dry = {}
        for n in range(1, 10):
            tot = 0.0; good = True
            for h in range(n * 24, n * 24 + 24, 6):
                if h not in P: good = False; break
                if h in T: k = T[h]
                elif (h - 6) in T and (h + 6) in T: k = 0.5 * (T[h - 6] + T[h + 6])
                elif (h - 6) in T: k = T[h - 6]
                elif (h + 6) in T: k = T[h + 6]
                else: good = False; break
                tot += P[h] / 25.4 * inches_per_inch(k - 273.15)
            if good: self.rep[n] = tot * scale
            if (n * 24 + 18) in P and (n * 24 + 24) in P: self.dry[n] = P[n * 24 + 18] <= 2.0 and P[n * 24 + 24] <= 0.3
    def whole(self): return all(n in self.rep and n in self.dry for n in range(1, 9))
    def hit(self, j, need):
        if j not in self.rep or j not in self.dry: return None
        if (j > 1 and (j - 1) not in self.rep) or (j > 2 and (j - 2) not in self.rep): return None
        a, b, c = self.rep[j], self.rep.get(j - 1, 0.0), self.rep.get(j - 2, 0.0)
        return self.dry[j] and a + b >= 0.1 and a + b + c >= need

def load(src, rowsfn, today):
    """-> (versions, days old) or (None, None)"""
    for old in (0, 1):
        raw = collections.defaultdict(lambda: ({}, {}))
        for m, kind, h, v in rowsfn(today - old * day):
            raw[str(m)][0 if kind == 'p' else 1][int(h)] = round(float(v), 2)
        vs = [V(P, T, SCALE[src]) for P, T in raw.values()]; vs = [x for x in vs if x.whole()]
        if len(vs) >= 0.8 * NOM[src]: return vs, old
    return None, None

def read(today, gefs, ecmwf):
    S = {}
    for src, fn in (('ecmwf', ecmwf), ('gefs', gefs)): S[src] = load(src, fn, today)
    if S['ecmwf'][0] is None and S['gefs'][0] is None: return dict(verdict='ERROR', rows={})
    def count(src, L, need):
        vs, old = S[src]
        if vs is None or L + old > 8: return None
        k = n = 0
        for x in vs:
            a, b = x.hit(L + old, need), x.hit(L + old + 1, need)
            if a is None or b is None: continue
            n += 1; k += bool(a or b)
        return (k, n) if n >= 0.8 * NOM[src] else None
    def clears(src, x, share): return x is not None and x[0] / x[1] >= share - 1e-9 and x[0] >= (share - 0.1) * NOM[src] - 1e-9
    def wetshare(src, n):
        vs, old = S[src]
        if vs is None: return None
        m = n + old; k = t = 0
        for x in vs:
            if (m + 1) not in x.rep or (m * 24 + 24) not in x.P: continue
            t += 1; k += (x.rep[m + 1] >= 0.1 or x.P[m * 24 + 24] > 1.0)
        return k / t if t else None
    def is_wet(src, n):
        w = wetshare(src, n); return w is not None and w >= 0.5 - 1e-9
    def start(src, L):
        last = None
        for n in (L - 1, L - 2, L):
            if 0 <= n <= 8 and is_wet(src, n): last = n; break
        if last is None: return L
        while last >= 1 and is_wet(src, last - 1): last -= 1
        return last
    rows = {}; head = ('none', None, (0, 0.0))
    for L in range(1, 9):
        c5 = {s: count(s, L, 5.0) for s in S}; c3 = {s: count(s, L, 2.99) for s in S}
        weak = False
        if 2 <= L <= 7 and (clears('ecmwf', c5['ecmwf'], 0.9) or clears('gefs', c5['gefs'], 0.9) or clears('ecmwf', c5['ecmwf'], 0.6) or clears('gefs', c5['gefs'], 0.6) or clears('ecmwf', c3['ecmwf'], 0.8)): weak = True
        if 3 <= L <= 8 and (clears('ecmwf', c3['ecmwf'], 0.3) or clears('gefs', c3['gefs'], 0.5)): weak = True
        best = ('WATCHING' if weak else 'none', None, None); key = (ORDER.index(best[0]), 0.0)
        per = {}
        for s in ('ecmwf', 'gefs'):
            c = c5[s]
            if c is None or L < 2: continue
            sf = start(s, L); w1 = wetshare(s, 1); dry1 = w1 is not None and w1 < 0.5 - 1e-9; inw = 3 <= L <= 8
            if inw and sf == 2 and dry1 and clears(s, c, 0.9): lv = 'FLY TOMORROW'
            elif inw and sf == 2 and dry1 and clears(s, c, 0.6): lv = 'POSSIBLE'
            elif clears(s, c, 0.6) and (sf < 2 or (sf == 2 and not dry1)): lv = 'LATE'   # (my first version had `sf < 2 or not dry1`: the comparison found MY slip)
            elif inw and clears(s, c, 0.5): lv = 'HEADS-UP' if sf >= 3 else 'UNDER THE BAR'
            else: continue
            per[s] = (lv, sf, dry1, c)
            k2 = (ORDER.index(lv), c[0] / c[1])
            if k2 > key: best = (lv, s, sf); key = k2
        rows[L] = dict(level=best[0], src=best[1], sf=best[2], c5=c5, per=per, wet1={s: wetshare(s, 1) for s in S})
        if best[0] != 'none' and key > head[2]: head = (best[0], L, key)
    return dict(verdict=head[0], L=head[1], rows=rows, old={s: S[s][1] for s in S})

if __name__ == '__main__':
    G = stored('gefs'); E = stored('ecmwf')
    def fn(R): return lambda d, cyc=0: R.get(d.strftime('%Y%m%d'), [])
    out = {}
    for name, days, g, e in (('both forecasts together (Nov 2023 on)', sorted(set(E) & set(G)), fn(G), fn(E)),
                             ('American alone (Nov 2020 on)', sorted(G), fn(G), None),
                             ('European alone (Nov 2023 on)', sorted(E), None, fn(E))):
        if os.environ.get('ORACLE_QUICK') and not name.startswith('both'): continue
        n = same = cells = csame = 0; lv = collections.Counter(); diffs = []; clash = []; stat = collections.Counter(); srcs = collections.Counter(); datebad = []
        for ds in days:
            today = dt.date(int(ds[:4]), int(ds[4:6]), int(ds[6:]))
            o, v, c = run(str(today), g, e); r = read(today, g or (lambda d: []), e or (lambda d: []))
            n += 1; same += o['verdict'] == r['verdict']; lv[o['verdict']] += 1; stat[o['status']] += 1
            if o['verdict'] != r['verdict']: diffs.append((ds, 'watcher ' + o['verdict'], 'rebuild ' + r['verdict']))
            for row in o.get('days', []):
                L = row['days_ahead']; cells += 1; rr = r['rows'][L]
                okc = row['level'] == rr['level'] and all((row[s]['payoff_5in'] is None) == (rr['c5'][s] is None) and (row[s]['payoff_5in'] is None or tuple(row[s]['payoff_5in']) == rr['c5'][s]) for s in ('ecmwf', 'gefs'))
                w = row.get('why')
                if w and okc:
                    okc = w['source'] == rr['src'] and w['storm_starts_in_days'] == rr['sf']
                    # dates against plain arithmetic
                    X = today + L * day; sf = rr['sf']
                    exp = dict(clear_day_window=[str(X), str(X + day)], stay_through=str(X + day), fly_home_from=str(X + 2 * day), storm_starts=None if sf == 0 else str(today + sf * day),
                               fly_on=str(today + day) if row['level'] in ('FLY TOMORROW', 'POSSIBLE') else (str(today + (sf - 1) * day) if sf >= 3 else None))
                    bad = {k: (w[k], x) for k, x in exp.items() if w[k] != x}
                    if bad: datebad.append((ds, L, bad))
                csame += okc
                if not okc and len(diffs) < 40: diffs.append((ds, L, 'watcher', row['level'], [row[s]['payoff_5in'] for s in ('ecmwf', 'gefs')], (w or {}).get('source'), 'rebuild', rr['level'], rr['c5'], rr['src']))
            if o['best'] and o['best'].get('why'): srcs[(o['verdict'], o['best']['why']['source'])] += 1
            if o['verdict'] in ('FLY TOMORROW', 'POSSIBLE') and g and e:
                L = o['best']['days_ahead']; rr = r['rows'][L]; oth = 'gefs' if rr['src'] == 'ecmwf' else 'ecmwf'
                clash.append((ds, o['verdict'], rr['src'], rr['c5'][rr['src']], 'other:', oth, rr['c5'][oth], rr['per'].get(oth, ('no level',))[0], 'other start', rr['per'].get(oth, (0, None))[1], 'other wet tomorrow', None if rr['wet1'][oth] is None else round(rr['wet1'][oth], 2)))
        out[name] = dict(days=n, verdict_same=same, cells=cells, cells_same=csame, verdicts=dict(lv), status=dict(stat), headline_source={f'{k[0]} by {k[1]}': v for k, v in srcs.items()}, date_errors=len(datebad), diffs=diffs[:12])
        print(name, json.dumps({k: v for k, v in out[name].items() if k != 'diffs'})); [print('   DIFF', x) for x in diffs[:12]]
        [print('   CALL DAY', x) for x in clash]
    json.dump(out, open(os.environ.get('ORACLE_OUT', os.path.join(hx.RV, 'results', 'oracle.json')), 'w'), indent=1, default=str)
    bad = [k for k, v in out.items() if v['verdict_same'] != v['days'] or v['cells_same'] != v['cells'] or v['date_errors']]
    print('ORACLE', 'FAIL: ' + '; '.join(bad) if bad else 'PASS: the independent rebuild agrees on every stored day')
    sys.exit(1 if bad else 0)
