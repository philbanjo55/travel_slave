#!/usr/bin/env python3
"""Truth for the NBM study, from the read-only source (chase.py): station snow, the strict prize, snow days, closures,
and the watcher's own calls on stored mornings (out/watcher_calls.json). Grading as arrive.py / ab.py."""
import sys, os, json, csv, datetime as dt
sys.dont_write_bytecode = True
SRC = '/tmp/claude-0/s/812067163339/scratchpad/audit_src2/tools/yose_storm'
_a = sys.argv[:]; sys.argv = ['x', 'x']; sys.path.insert(0, SRC)
import chase as C
sys.argv = _a
HERE = os.path.dirname(os.path.abspath(__file__)); day = dt.timedelta(days=1); D = dt.date
W = json.load(open(HERE + '/out/watcher_calls.json'))
MORN = json.load(open(HERE + '/out/mornings.json'))
PRIZE = [D.fromisoformat(x) for x in MORN['PRIZE']]
CAM_PRIZE = {D(2026, 12, 22)}                    # after the station record ends: graded on the cameras (scoreboard)
RV3 = {D.fromisoformat(r['X']): r for r in json.load(open(SRC + '/studies/reviews/rv3_final_table.json'))}
CL = [(D.fromisoformat(r['from']), D.fromisoformat(r['to']), r['what']) for r in csv.DictReader(open(SRC + '/truth/closures.csv'))]
def closed(d): return any(a <= d <= b for a, b, _ in CL)
def wyear(d): return d.year + (d.month >= 7)
def strict(d):
    if d in CAM_PRIZE: return True
    return C.payoff_strict(d)
def snow(d): return C.snow(d)                    # in, the report of the morning of d (about 10 AM d-1 to 10 AM d)
def fresh(d): return C.fresh(d)
def wet_t(d):
    """a snow day: next morning's report has 0.1 in+ of new snow, or over 1 mm 9 AM-4 PM"""
    s = C.snow(d + day); e = C.ERA.get(d)
    return (s or 0) >= 0.1 or (e is not None and e[3] > C.DRY_TRUTH)
def fsnow(d): return C.snow(d + day) or 0.0     # snow that fell on day d

def outcome(first, n):
    """as ab.outcome on the strict prize, over the n days starting `first`"""
    v = [strict(first + k * day) for k in range(n)]
    if any(x for x in v if x): return 'prize'
    if any(x is None for x in v): return None
    if any(C.clear(first + k * day) and (C.fresh(first + k * day) or 0) >= 1 for k in range(n)): return 'part'
    if any(strict(first + k * day) for k in (-1, n)): return 'day off'
    s = [C.fresh(first + k * day) for k in range(n)]; s = [x for x in s if x is not None]
    return 'snow no view' if s and max(s) >= C.MIN_IN else 'nothing'

def grade_trip(Dm, L, cap=3):
    """fly Dm+1, on site Dm+2 .. Dm+L+1, up to `cap` more days if no prize yet (arrive.stay).
    -> dict(out, nights, prize_days, in_first, closed_days, reach)"""
    a = Dm + day; first = Dm + 2 * day; n = L
    o = outcome(first, n)
    if o not in ('prize', None):
        for extra in range(1, cap + 1):
            o2 = outcome(first, n + extra)
            if o2 is None: break
            if o2 == 'prize': o, n = o2, n + extra; break
        else: n = n + cap
    pd = [first + k * day for k in range(n) if strict(first + k * day)]
    # in first (floor reading): under 1 in fell on the travel day and on the unbroken snow days right before it
    inf = fsnow(a) < 1.0; k = 1
    while inf and k < 10 and wet_t(a - k * day):
        if fsnow(a - k * day) >= 1.0: inf = False
        k += 1
    if C.snow(a + day) is None and a > C.TRUTH_END - day: inf = None
    stay = [a] + [first + k * day for k in range(n)]
    shut = [d for d in stay if closed(d)]
    return dict(fly=str(a), last=str(first + (n - 1) * day), out=o, nights=n, prize_days=[str(d) for d in pd], in_first=inf,
                closed_days=len(shut), reach=bool([d for d in pd if not closed(d)]))

def storms(since=D(2020, 11, 1), until=None, min_in=2.99):
    """wet spells on the station record: unbroken runs of days with 0.1 in+ of new snow in the next morning's report
    (a one-day gap is bridged); [dict(S first snow day, E last snow day, total in, top one-report in)]"""
    until = until or C.TRUTH_END - day
    out = []; cur = None; d = since
    while d <= until:
        s = C.snow(d + day)
        if (s or 0) >= 0.1:
            if cur and (d - cur['E']).days <= 2: cur['E'] = d; cur['v'].append(s)
            else:
                if cur: out.append(cur)
                cur = dict(S=d, E=d, v=[s])
        d += day
    if cur: out.append(cur)
    for c in out: c['total'] = sum(c['v']); c['top'] = max(c['v'])
    return [c for c in out if c['total'] >= min_in]
