#!/usr/bin/env python3
"""The NBM reading of one run (record from nbm_read.read) -> days, calls, level. Definitions: PLAN_prereg.md."""
import datetime as dt
import nbm_read as N
day = dt.timedelta(days=1)
PRIMARY = dict(bar=1250.0, how='end', pm=1.0, am=2.0, sky=None)

def ap(R, m):
    p = R['p'].get(str(m))
    return None if p is None or p.get('apcp') is None else p['apcp'][4]
def cell_daily(R):
    out = {}
    for n in range(1, 10):
        v = [N.c(R['p'].get(str(m), {}).get('asnow')) for m in range(4 * n - 3, 4 * n + 1)]
        out[n] = None if None in v else sum(v)
    return out

class Reading:
    def __init__(self, R, **kw):
        o = dict(PRIMARY, **kw); self.o = o; self.R = R
        self.D = dt.date.fromisoformat(R['day'])
        self.s = N.floor_daily(R, o['bar'], o['how']); self.cell = cell_daily(R)
        self.full = R.get('mode') == 'full'
        self.am = {n: ap(R, 4 * n) for n in range(0, 10)}; self.pm = {n: ap(R, 4 * n + 1) for n in range(0, 10)}
    def dry(self, n):
        a, p = self.am.get(n), self.pm.get(n)
        if a is None or p is None: return None
        ok = a <= self.o['am'] and p <= self.o['pm']
        if ok and self.o['sky'] is not None:
            sk = [x for x in (self.R['sky'].get(str(n)) or []) if x is not None]
            if sk: ok = sum(sk) / len(sk) <= self.o['sky']
        return ok
    def wet(self, n):
        s = self.s.get(n + 1); p = self.pm.get(n)
        if p is None and s is None: return None
        return (s or 0) >= 0.1 or (p or 0) > 1.0
    def hit(self, j, k):
        if not (1 <= j <= 9): return None
        d = self.dry(j); a, b = self.s.get(j), self.s.get(j - 1)
        c = self.s.get(j - 2) if j >= 2 else 0.0
        if d is None or a is None or b is None or c is None: return None
        need = 2.99 if k == 3 else k
        return bool(d and a + b >= 0.1 and a + b + c >= need)
    def call(self, L, k):
        h = [self.hit(j, k) for j in (L, L + 1) if j <= 9]
        return any(x for x in h if x)
    def which(self, L, k):
        return L if self.hit(L, k) else L + 1
    def start(self, L):
        e = None
        for n in (L - 1, L - 2, L):
            if n < 0 or n > 8: continue
            if self.wet(n): e = n; break
        if e is None: return L
        while e - 1 >= 0 and self.wet(e - 1): e -= 1
        return e
    def total(self, a, b):
        v = [self.s.get(n) for n in range(a + 1, b + 1)]
        return None if (not v or None in v) else sum(v)
    def calls(self, k):
        """every clear day L (2..9) NBM calls at k in: [dict(L, clear_day, level, start, total)]"""
        out = []
        if not self.full: return out
        for L in range(2, 10):
            if not self.call(L, k): continue
            sf = self.start(L); w1 = self.wet(1)
            if 3 <= L <= 8 and sf == 2 and w1 is False: lv = 'FLY'
            elif L <= 8 and (sf < 2 or (sf == 2 and w1)): lv = 'LATE'
            elif L >= 3 and sf >= 3: lv = 'AHEAD'
            else: lv = 'OTHER'
            j = self.which(L, k)
            out.append(dict(L=L, clear_day=str(self.D + L * day), clear_likely=str(self.D + j * day), level=lv, start=sf, starts=str(self.D + sf * day),
                            total=None if self.total(sf, j) is None else round(self.total(sf, j), 1)))
        return out
    def level(self, k):
        c = self.calls(k); order = ['FLY', 'AHEAD', 'LATE', 'OTHER']
        for lv in order:
            x = [q for q in c if q['level'] == lv]
            if x: return lv, x[0]
        return 'none', None
    def best3(self, which='floor'):
        s = self.s if which == 'floor' else self.cell
        v = [s.get(n) for n in range(1, 10)]
        b = [sum(v[i:i + 3]) for i in range(0, 7) if None not in v[i:i + 3]]
        return max(b) if b else None

def summary(R, **kw):
    r = Reading(R, **kw); D = r.D; days = []
    for n in range(0, 10):
        ms = [0] if n == 0 else list(range(4 * n - 3, 4 * n + 1))
        pr = [ap(R, m) for m in ms]; lv = [N.lvl(R, m) for m in ms if (ap(R, m) or 0) >= 0.25 or (N.c(R['p'].get(str(m), {}).get('asnow')) or 0) >= 0.005]
        lv = [x for x in lv if x is not None]
        days.append(dict(day=str(D + n * day), n=n, floor_snow_in=None if r.s.get(n) is None else round(r.s[n], 1),
                         cell_snow_in=None if n == 0 or r.cell.get(n) is None else round(r.cell[n], 1),
                         precip_mm=None if None in pr else round(sum(pr), 1),
                         snow_level_ft=None if not lv else [int(round(min(lv) * 3.2808, -2)), int(round(max(lv) * 3.2808, -2))],
                         am_mm=r.am.get(n), pm_mm=r.pm.get(n), dry=r.dry(n), snow_day=r.wet(n), sky=R['sky'].get(str(n)), snow24_pct=R['s24'].get(str(n))))
    return dict(morning=str(D), cycle='07 UTC', mode=R.get('mode'), missing_hours=R.get('missing'), snow_level_source='grid' if any((p or {}).get('slv') for p in R['p'].values()) else ('Wawona text' if R.get('text') else 'none'),
                level_5in=r.level(5)[0], level_3in=r.level(3)[0], calls_5in=r.calls(5), calls_3in=r.calls(3),
                best3_floor_in=None if r.best3() is None else round(r.best3(), 1), best3_cell_in=None if r.best3('cell') is None else round(r.best3('cell'), 1), days=days)

def lines(R, **kw):
    """the few plain lines a morning message would carry (information only)"""
    r = Reading(R, **kw); D = r.D; f = lambda d: d.strftime('%a %d %b'); out = []
    src = 'the 07 UTC run' if R.get('cyc', 7) == 7 else f"the {R.get('cyc')} UTC run of the day before (the 07 UTC one is missing)"
    if not r.full:
        return [f"Weather Service blend (NBM, {src}): under 2 in of snow on the valley floor in any three days of the next nine (largest {R.get('screen_best3_in', 0):.1f} in)."]
    c5, c3 = r.calls(5), r.calls(3); c = (c5 or c3)
    b3f, b3c = r.best3() or 0, r.best3('cell') or 0
    if c:
        c = sorted(c, key=lambda x: ['FLY', 'AHEAD', 'LATE', 'OTHER'].index(x['level']))[0]; j = (dt.date.fromisoformat(c['clear_likely']) - D).days
        lv = [N.lvl(R, m) for n in range(max(1, c['start']), j + 1) for m in range(4 * n - 3, 4 * n + 1) if (ap(R, m) or 0) >= 1.0]; lv = [x for x in lv if x is not None]
        sk = [x for x in (R['sky'].get(str(j)) or []) if x is not None]
        word = {'FLY': 'tomorrow is dry and the snow starts the day after (its own fly-tomorrow reading)', 'AHEAD': f"the snow starts {f(D + c['start'] * day)}, {c['start']} days off", 'LATE': 'the snow starts today or tomorrow', 'OTHER': 'timing unclear'}[c['level']]
        out.append(f"Weather Service blend (NBM, {src}): {c['total']} in on the valley floor ({'5 in+' if c5 else '3 in+'}), then a dry day {f(D + j * day)}"
                   + (f" (sky cover {sum(sk) / len(sk):.0f}%)" if sk else '') + f"; {word}." + (f" Snow level while it is wet: {min(lv) * 3.2808:,.0f} to {max(lv) * 3.2808:,.0f} ft (floor 4,000 ft)." if lv else ''))
    else:
        out.append(f"Weather Service blend (NBM, {src}): no 3 in+ snow followed by a dry day in the next nine days (largest three-day snow on the floor {b3f:.1f} in).")
    out.append(f"NBM largest three-day snow in the next nine days: {b3f:.0f} in on the floor, {b3c:.0f} in for its grid cell (about 800 ft higher).")
    return out
