#!/usr/bin/env python3
"""The gauntlet for the storm watcher's rule (plan: docs/tests/yose_storm_ab_prereg.md): the live rule A, and A with
one day more on site (arrive a day earlier), sliced every way and stressed.   python3 gauntlet.py [--json out.json]"""
import sys, os, json, collections, statistics as st, subprocess
argv = sys.argv[:]; sys.argv = ['x', 'x']
import ab, chase as C
day = C.day; here = os.path.dirname(os.path.abspath(__file__))
A = ab.BASE; A3 = dict(A, early=1, grow=True)
RR = {r.src: r for r in ab.runs()}
OUT = {}
def tl(tr):
    n = len(tr); p = sum(t[2] == 'prize' for t in tr); g = sum(t[2] in ('prize', 'part') for t in tr); z = sum(t[2] == 'nothing' for t in tr)
    return dict(trips=n, prize=p, good=g, nothing=z)
def show(d): return f"{d['prize']:2}/{d['trips']:<2} good {d['good']:2} nothing {d['nothing']}"
def med_fc(run, i, L):
    """median over versions of: snow in three reports (in), precipitation-weighted 850 hPa temperature (C) on the trip's first day"""
    sn = []; tt = []
    for snow, am, pm, tw in run.M[i]:
        if L in snow: sn.append(snow[L] + snow.get(L - 1, 0) + snow.get(L - 2, 0))
        ts = sum(tw[j][0] for j in (L, L - 1) if j in tw); ws = sum(tw[j][1] for j in (L, L - 1) if j in tw)
        if ws > 0: tt.append(ts / ws)
    return (st.median(sn) if sn else None, st.median(tt) if tt else None)
oni = {}
for l in open(os.path.join(here, 'truth', 'oni.txt')):
    p = l.split()
    if len(p) == 4 and p[0] == 'DJF': oni[int(p[1])] = float(p[3])
def enso(w):
    o = oni.get(w)
    return 'unknown' if o is None else 'El Nino' if o >= 0.5 else 'La Nina' if o <= -0.5 else 'neutral'
# winter snowiness: loose prize days in the winter, terciles over all winters
wsnow = collections.Counter()
for d, v in ab.TR['loose'].items():
    if v and d.month in (11, 12, 1, 2, 3): wsnow[C.wyear(d)] += 1

def sliced(name, R):
    res = {}
    T = {'R5': [(t, RR['reforecast']) for t in ab.sim(RR['reforecast'], R)], 'Big': [(t, RR[s]) for s in ab.BIG for t in ab.sim(RR[s], R)]}
    for grp, items in T.items():
        feats = []
        firsts = set(); seen = set()
        for t, run in sorted(items, key=lambda x: x[0][0]):
            X, L, o, i = t; w = C.wyear(X)
            sn, tm = med_fc(run, i, L)
            Xn = X + R['early'] * day                      # the day the forecast named
            nxt = i + day
            still = None
            if nxt in run.M and L - 1 >= 2: still = ab.fires(run, nxt, L - 1, R) is not None
            first = (run.src, w) not in seen; seen.add((run.src, w))
            feats.append(dict(o=o, month=Xn.strftime('%b'), lead=L, snow=sn, temp=tm, enso=enso(w), wsnow=wsnow[w], first=first, still=still, src=run.src))
        def cut(key, fn, order=None):
            g = collections.defaultdict(list)
            for f in feats:
                k = fn(f)
                if k is not None: g[k].append((0, 0, f['o']))
            res[f'{grp} | {key}'] = {str(k): tl(g[k]) for k in (order or sorted(g)) if k in g}
        def terc(field):
            v = sorted(f[field] for f in feats if f[field] is not None)
            if len(v) < 6: return lambda f: None
            a, b = v[len(v) // 3], v[2 * len(v) // 3]
            return lambda f: None if f[field] is None else ('low' if f[field] < a else 'high' if f[field] >= b else 'mid')
        cut('month', lambda f: f['month'], ['Nov', 'Dec', 'Jan', 'Feb', 'Mar', 'Apr'])
        cut('days ahead when booked', lambda f: f['lead'])
        cut('storm temperature (forecast, terciles: low = coldest)', terc('temp'), ['low', 'mid', 'high'])
        cut('storm size (forecast median snow, terciles)', terc('snow'), ['low', 'mid', 'high'])
        cut('winter', lambda f: f['enso'], ['La Nina', 'neutral', 'El Nino'])
        wv = sorted(wsnow[w] for w in range(2001, 2027)); wa, wb = wv[len(wv) // 3], wv[2 * len(wv) // 3]   # cut over winters, not trips
        cut('snowy vs dry winter (prize days that winter, thirds of winters)', lambda f: 'low' if f['wsnow'] < wa else 'high' if f['wsnow'] >= wb else 'mid', ['low', 'mid', 'high'])
        cut('first GO of the winter', lambda f: 'first' if f['first'] else 'later', ['first', 'later'])
        cut('still GO the next morning', lambda f: None if f['still'] is None else ('yes' if f['still'] else 'no'), ['yes', 'no'])
        if grp == 'Big': cut('forecast set', lambda f: f['src'])
        res[f'{grp} | all'] = {'all': tl([(0, 0, f['o']) for f in feats])}
    OUT[name] = res
    print(f'===== {name}')
    for k, v in res.items():
        print(' ', k); [print(f'      {kk:8} {show(d)}') for kk, d in v.items()]

def stress():
    S = {}
    def both(label, fn):
        row = {}
        for nm, R in (('A', A), ('A3', A3)):
            r5 = tl(fn(RR['reforecast'], R)); bg = tl([t for s in ab.BIG for t in fn(RR[s], R)])
            row[nm] = dict(r5=r5, big=bg)
        S[label] = row
        print(f"  {label:52} A: R5 {show(row['A']['r5'])} | Big {show(row['A']['big'])}   A+1 day: R5 {show(row['A3']['r5'])} | Big {show(row['A3']['big'])}")
    print('===== stress')
    both('as tested (strict prize)', lambda run, R: ab.sim(run, R))
    both('as the live watcher calls GO: 2-7 days ahead', lambda run, R: ab.sim(run, dict(R, win=(2, 7))))
    both('looser prize (first report)', lambda run, R: ab.sim(run, R, reading='loose'))
    both('floor (Hetch Hetchy stands in only at 6 in+)', lambda run, R: ab.sim(run, R, reading='floor'))
    for f in (0.85, 1.15):
        alt = {s: ab.load(s, ab.SCALE[s] * f) for s in RR}
        both(f'snow scale x {f}', lambda run, R, alt=alt: ab.sim(alt[run.src], R))
    # lost versions: see lost_versions.py (many seeds, big forecasts only; 10% of 5 versions is none, so R5 says nothing here)
    both('a day-old run (today\'s run late)', lambda run, R: ab.sim(run, R, stale=1))
    OUT['stress'] = S
    # truth variants need a fresh process (station choice and cameras are read at import)
    for label, env in (('valley station only', {'TRUTH': 'valley'}), ('Hetch Hetchy only', {'TRUTH': 'hetch'}), ('no cameras', {'NO_CAM': '1'})):
        r = subprocess.run([sys.executable, os.path.join(here, 'gauntlet.py'), '--truth-only'], capture_output=True, text=True, env=dict(os.environ, **env))
        S[label] = json.loads(r.stdout.strip().split('\n')[-1])
        row = S[label]
        print(f"  {label:52} A: R5 {show(row['A']['r5'])} | Big {show(row['A']['big'])}   A+1 day: R5 {show(row['A3']['r5'])} | Big {show(row['A3']['big'])}")

def ready():
    """GET READY (6 in 10 at 5 in, 2-7 days ahead) before GO: how often, how much earlier; and get-readys that never became a GO"""
    L_R = dict(A, share=0.6)
    out = {}
    print('===== get ready before go (big forecasts)')
    for s in ab.BIG:
        run = RR[s]; go = ab.sim(run, A); gained = []; none = 0
        for X, L, o, i in go:
            first = None
            for back in range(1, 7):
                j = i - back * day
                if j not in run.M: continue
                for n in range(2, 8):                       # the live get-ready looks 2-7 days ahead (checker, 23 Dec)
                    if abs((j + n * day - X).days) <= 1 and ab.fires(run, j, n, L_R) is not None: first = back
            if first is not None: gained.append(first)
            none += first is None
        # get-ready episodes: days with any LIKELY (lead 2-7), grouped by target within 2 days
        tg = sorted({i + n * day for i in run.inits for n in range(2, 8) if ab.fires(run, i, n, L_R) is not None})
        eps = []
        for d in tg:
            if eps and (d - eps[-1][-1]).days <= 2: eps[-1].append(d)
            else: eps.append([d])
        gos = {X for X, L, o, i in go}
        became = sum(1 for e in eps if any(abs((X - d).days) <= 1 for X in gos for d in e))
        w = ab.winters_of(run)
        out[s] = dict(go_trips=len(go), with_get_ready_first=len(go) - none, days_earlier=gained, get_ready_spells=len(eps), per_winter=round(len(eps) / w, 1), became_go=became)
        print(f"  {s}: {len(go)} GO trips; a get-ready came first for {len(go) - none}, earlier by {sorted(gained)} days (largest gap, broken runs included); get-ready spells {len(eps)} ({len(eps) / w:.1f} a winter), {became} became a GO")
    OUT['get_ready'] = out

def misses():
    print('===== every strict miss of A')
    rows = []
    for s, run in RR.items():
        for X, L, o, i in ab.sim(run, A):
            if o == 'prize': continue
            d = [(str(X + k * day), ab.TR['clear'].get(X + k * day), None if ab.TR['fresh'].get(X + k * day) is None else round(ab.TR['fresh'][X + k * day], 1), ab.TR['strict'].get(X + k * day)) for k in (-2, -1, 0, 1, 2)]
            why = {'part': 'clear day, but the snow was a day old or under 3 in', 'day off': 'the first clear day fell just outside the two days', 'snow no view': 'it snowed, the cliffs stayed hidden', 'nothing': 'no snow to speak of'}[o]
            before = any(x[3] for x in d[:2]); after = any(x[3] for x in d[3:])
            rows.append(dict(set=s, first_day=str(X), booked_days_ahead=L, outcome=o, why=why, prize_day_before=before, prize_day_after=d[4][3] or False, days=d))
            print(f"  {s:10} {X} booked {L}d ahead: {o:12} | prize the day before the trip: {'yes' if d[1][3] else 'no'}, two days before: {'yes' if d[0][3] else 'no'}, the day after it: {'yes' if d[4][3] else 'no'}")
    OUT['misses'] = rows
    c = collections.Counter((r['set'] in ab.BIG, r['outcome']) for r in rows); print('  count (big?, outcome):', dict(c))
    print('  a prize the day BEFORE the trip:', sum(1 for r in rows if r['days'][1][3]), 'of', len(rows), '| the day AFTER:', sum(1 for r in rows if r['days'][4][3]))

if '--truth-only' in argv:
    row = {}
    for nm, R in (('A', A), ('A3', A3)):
        row[nm] = dict(r5=tl(ab.sim(RR['reforecast'], R)), big=tl([t for s in ab.BIG for t in ab.sim(RR[s], R)]))
    print(json.dumps(row)); sys.exit(0)
sliced('A: the live rule, 2 days on site', A)
sliced('A + arrive a day earlier, 3 days on site', A3)
stress(); ready(); misses()
if '--json' in argv: json.dump(OUT, open(argv[argv.index('--json') + 1], 'w'), indent=1, default=str)
