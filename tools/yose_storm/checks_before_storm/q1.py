"""Q1-Q3: recount days to get in, by what fell on the floor (own code)."""
from common import *
import collections
T = big_trips()
def rep(S, d, k):
    return S.get(d + day, {}).get(k)          # report dated d+1 = 8 AM d -> 8 AM d+1
def sn(S, d):                                 # own reading of new snow (in) on day d at one station; None = unknown
    x = S.get(d + day)
    if x is None: return None
    if 'SNOW' in x: 
        s = x['SNOW'] / 25.4
        if s == 0 and 'SNWD' in x and 'SNWD' in S.get(d, {}): s = max(0.0, (x['SNWD'] - S[d]['SNWD']) / 25.4)
        return s
    if 'SNWD' in x and 'SNWD' in S.get(d, {}): return max(0.0, (x['SNWD'] - S[d]['SNWD']) / 25.4)
    if x.get('PRCP') == 0: return 0.0
    return None
def floor_snow(d, mode):
    v, h = sn(C.VAL, d), sn(C.HET, d)
    if mode == 'valley_first': return v if v is not None else h
    if mode == 'either':       return None if v is None and h is None else max(x for x in (v, h) if x is not None)
    if mode == 'valley_only':  return v
def a_wet(d):
    s = C.snow(d + day); e = C.ERA.get(d)
    return (s or 0) > 0.1 or (e is not None and e[3] > C.DRY_TRUTH)
def a_start(X):
    k = 1
    while k < 12 and a_wet(X - k * day): k += 1
    return X - (k - 1) * day
def anchor(X, o):
    for k in (0, 1):
        if ab.TR['strict'].get(X + k * day): return X + k * day
    return X
def acc(d, thr, mode, unk=True):
    f = floor_snow(d, mode)
    if f is None: 
        e = C.ERA.get(d); return unk and e is not None and e[3] > C.DRY_TRUTH      # unknown + wet in reanalysis: assume snow
    return f * 25.4 >= round(thr * 25.4) - 0.6     # NOAA stores 1 in as 25 mm, 0.5 in as 13 mm
def final_ep(P, thr, mode):
    """first day of the unbroken run of accumulating days that ends just before the first clear day (up to 2 non-accumulating days skipped)"""
    d = P - day; skip = 0
    while not acc(d, thr, mode) and skip < 3: d -= day; skip += 1
    if not acc(d, thr, mode): return None
    while acc(d - day, thr, mode): d -= day
    return d
def first_in_spell(P, S, thr, mode):
    d = min(S, P - 6 * day)
    d = S
    while d < P:
        if acc(d, thr, mode): return d
        d += day
    return None
def bucket(v):
    c = collections.Counter('late' if x < 0 else 'same day' if x == 0 else 'full day+' for x in v)
    return f"snowing by GO day {c['late']:2d} | starts next day {c['same day']:2d} | full day or more {c['full day+']:2d}"
rows = []
print('GO morning  lead out      | author: start spare | floor snow >=1in (valley, else Hetch): first in wet spell, spare | final snow episode start, spare, daytime dry? | rain days before snow')
for s, X, L, o, i in T:
    P = anchor(X, o); S = a_start(X)
    r = dict(src=s, i=i, L=L, X=X, P=P, o=o, S=S, sp_auth=((S - day) - i).days)
    for thr in (0.5, 1.0, 2.0):
        for mode in ('valley_first', 'either', 'valley_only'):
            A1 = first_in_spell(P, S, thr, mode); A2 = final_ep(P, thr, mode)
            r[('first', thr, mode)] = A1; r[('final', thr, mode)] = A2
    A1 = r[('first', 1.0, 'valley_first')]; A2 = r[('final', 1.0, 'valley_first')]
    e = C.ERA.get(A2)
    r['dayt_dry'] = e[3] <= 1.0
    rain = sum(1 for k in range((A1 - S).days) if a_wet(S + k * day)) if A1 else None
    r['rain_days'] = rain
    rows.append(r)
    print(f"{i} L{L} {o[:8]:8s} | {S} {r['sp_auth']:+d} | {A1} {((A1-day)-i).days:+d} | {A2} {((A2-day)-i).days:+d} {'night' if r['dayt_dry'] else 'day  '} | {rain}")
print()
print('author (wet-day start)                      :', bucket([r['sp_auth'] for r in rows]))
for thr in (0.5, 1.0, 2.0):
    for mode in ('valley_first', 'either', 'valley_only'):
        for kind in ('first', 'final'):
            v = [((r[(kind, thr, mode)] - day) - r['i']).days for r in rows if r[(kind, thr, mode)] is not None]
            print(f'{kind:5s} accumulating day >= {thr} in, {mode:12s} ({len(v)} trips):', bucket(v))
# headline definitions
def sp(r, kind): return ((r[(kind, 1.0, 'valley_first')] - day) - r['i']).days
print('\nBy notice (floor snow >= 1 in, valley else Hetch):')
for lab, f in (('GO first seen 2-3 days ahead', lambda r: r['L'] <= 3), ('GO first seen 4+ days ahead', lambda r: r['L'] >= 4)):
    g = [r for r in rows if f(r)]
    print(f' {lab}: {len(g)} trips, strict prize {sum(r["o"] == "prize" for r in g)}')
    print('    author             :', bucket([r['sp_auth'] for r in g]))
    print('    any snow in spell  :', bucket([sp(r, 'first') for r in g]))
    print('    final snow episode :', bucket([sp(r, 'final') for r in g]))
    print('    final episode, snow on GO day began after 4 PM counted as reachable:', sum(1 for r in g if sp(r, 'final') >= 0 or (sp(r, 'final') == -1 and r['dayt_dry'])), 'of', len(g))
print('\nrain-first storms: author wet spell began with >=1 wet day without 1 in of floor snow:', sum(1 for r in rows if r['rain_days']), 'of 23; days of rain/trace first:', collections.Counter(r['rain_days'] for r in rows))
print('author "already on" trips (spare<0):', [(str(r['i']), r['sp_auth'], sp(r,'first'), sp(r,'final')) for r in rows if r['sp_auth'] < 0])
import pickle; pickle.dump(rows, open('rows.pkl', 'wb'))
