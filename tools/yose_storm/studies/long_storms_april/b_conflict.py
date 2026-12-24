#!/usr/bin/env python3
"""B. When the two forecasts disagree on the storm start (plan: PLAN.md).
The live watcher's own code (watch.py) on every stored morning from Nov 2023 with BOTH stored forecasts, as
recent_storms.py feeds them; per-forecast levels and storm starts rebuilt from the watcher's own printed numbers
(payoff_5in counts and wet_day_share_by_date) with the watcher's own rules, and checked against its `why` fields.
  python3 b_conflict.py [--fix04]      --fix04: European runs before 29 Feb 2024 divided by 0.89 (as chase.load_fc)"""
import sys, os, io, json, csv, gzip, glob, collections, contextlib, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'audit_src2', 'tools', 'yose_storm')
os.environ.setdefault('ARRIVE_CACHE', os.path.join(HERE, 'cache'))
sys.dont_write_bytecode = True
sys.path.insert(0, SRC)
a = sys.argv[1:]; sys.argv = ['x', 'x']
import chase as C, ab, arrive as AR, watch
day = C.day; D = C.D
FIX = '--fix04' in a
FROM = D(2023, 11, 1)
P = ab.TR['strict']
CACHE = os.path.join(HERE, 'cache', 'b_out%s.pkl' % ('_fix' if FIX else ''))

def rows(folder, fix=False):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(SRC, folder, '*.csv.gz'))):
        if os.path.basename(f)[:7] < str(FROM)[:7]: continue
        for r in csv.DictReader(gzip.open(f, 'rt')):
            v = float(r['value'])
            if fix and r['kind'] == 'p' and r['init'] < '20240229': v /= 0.89
            d[r['init']].append((r['member'], r['kind'], int(r['hour']), v))
    return d
def run_all():
    if os.path.exists(CACHE): return pickle.load(open(CACHE, 'rb'))
    G, E = rows('gefs'), rows('ecmwf', FIX)
    watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
    watch.F.gefs_day = lambda d, cyc=0: G.get(d.strftime('%Y%m%d'), []); watch.F.ecmwf_day = lambda d, cyc=0: E.get(d.strftime('%Y%m%d'), [])
    OUT = {}
    days = sorted({D(int(k[:4]), int(k[4:6]), int(k[6:])) for k in set(G) | set(E)})
    for d in days:
        if d < FROM: continue
        watch.argv = ['watch.py', '--date', str(d)]; watch.NOTES.clear(); watch.RAWP.clear(); watch.RAWT.clear()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf): watch.main()
        except SystemExit: pass
        t = buf.getvalue(); OUT[d] = json.loads(t[:t.rindex('VERDICT')])
    pickle.dump(OUT, open(CACHE, 'wb'))
    return OUT
RULE = json.load(open(os.path.join(SRC, 'rule.json'))); FLY = RULE['fly']; THR = FLY['snow_day_share']
NOM = {'ecmwf': 50, 'gefs': 31}
LV = ['none', 'HEADS-UP', 'UNDER THE BAR', 'LATE', 'POSSIBLE', 'FLY TOMORROW']

def read(o):
    """per forecast: {L: dict(c=(calling, counted), sf=storm start in days, level)} and wet shares w[n], from one watcher output"""
    d = D.fromisoformat(o['read']); R = {}
    for src in ('ecmwf', 'gefs'):
        wd = o['wet_day_share_by_date'][src]; w = [wd.get(str(d + n * day)) for n in range(9)]
        def start(L):
            e = None
            for n in (L - 1, L - 2, L):
                if n < 0 or n > 8: continue
                if w[n] is not None and w[n] + 1e-9 >= THR: e = n; break
            if e is None: return L
            while e - 1 >= 0:
                if w[e - 1] is None or w[e - 1] + 1e-9 < THR: break
                e -= 1
            return e
        def ok(x, share): return x is not None and x[0] / x[1] + 1e-9 >= share and x[0] + 1e-9 >= (share - 0.1) * NOM[src]
        dry1 = w[1] is not None and w[1] + 1e-9 < THR
        per = {}
        for row in o['days']:
            L = row['days_ahead']; c = row[src]['payoff_5in']
            if c is None or L < 2: continue
            sf = start(L); timing = sf == 2 and dry1; inwin = FLY['lead_min'] <= L <= FLY['lead_max']
            if inwin and timing and ok(c, FLY['strong']): lv = 'FLY TOMORROW'
            elif inwin and timing and ok(c, FLY['possible']): lv = 'POSSIBLE'
            elif ok(c, FLY['possible']) and (sf < 2 or (sf == 2 and not dry1)): lv = 'LATE'
            elif inwin and ok(c, FLY['heads_up']): lv = 'HEADS-UP' if sf >= 3 else 'UNDER THE BAR'
            else: lv = 'none'
            per[L] = dict(c=tuple(c), sf=sf, level=lv, ok6=ok(c, 0.6), ok9=ok(c, 0.9), inwin=inwin)
        R[src] = dict(per=per, w=w, dry1=dry1, run_old=o['run_days_old'][src])
    return d, R

# ---------------------------------------------------------------- truth
def wet_t(x): return AR.wet_t(x)
def fsnow(x): return AR.fsnow(x)
def truth(d, X):
    """from the decision morning d to the clear day X: first wet day (literal), first day with 1 in+ (literal), and the start of the
    unbroken wet run that ends at the last wet day up to X (as arrive.grade); all as days after d (None = none; negative = began before)"""
    L = (X - d).days
    w0 = next((k for k in range(0, L + 2) if wet_t(d + k * day)), None)
    s1 = next((k for k in range(0, L + 2) if fsnow(d + k * day) >= 1.0), None)
    last = next((k for k in range(L, -1, -1) if wet_t(d + k * day)), None)
    st = None
    if last is not None:
        st = last
        while wet_t(d + (st - 1) * day) and st > -15: st -= 1
    # first 1 in+ day inside that run
    s1run = next((k for k in range(st, L + 2) if fsnow(d + k * day) >= 1.0), None) if st is not None else None
    return dict(wet_first=w0, snow1_first=s1, run_start=st, snow1_in_run=s1run)
def prize_near(X): return [x for x in (X + k * day for k in range(-1, 4)) if P.get(x)]
def storm_snow(d, X): return sum(fsnow(d + k * day) for k in range(0, (X - d).days + 1))
E_, G_ = 'ecmwf', 'gefs'
NAME = {'ecmwf': 'European', 'gefs': 'American'}
def f(k): return '-' if k is None else ('before' if k < 0 else f'd+{k}')

def main():
    OUT = run_all()
    known = [d for d in sorted(OUT) if d + 10 * day <= C.TRUTH_END or True]
    # --- check my per-forecast rebuild against the watcher's own `why` (storm start, level) wherever it prints one
    chk = bad = 0
    for d in sorted(OUT):
        _, R = read(OUT[d])
        for row in OUT[d]['days']:
            w = row.get('why')
            if not w: continue
            mine = R[w['source']]['per'].get(row['days_ahead'])
            chk += 1
            if mine is None or mine['sf'] != w['storm_starts_in_days'] or mine['level'] != row['level']: bad += 1
    print(f'check: my per-forecast levels and storm starts equal the watcher\'s printed call on {chk - bad} of {chk} cells (it prints one forecast per cell)')
    both = [d for d in sorted(OUT) if OUT[d]['versions']['ecmwf'] and OUT[d]['versions']['gefs']]
    print(f'stored mornings read: {len(OUT)}; with both forecasts: {len(both)} ({both[0]} .. {both[-1]}); European 0.4-degree fix {"ON" if FIX else "off (as recent_storms.py)"}')
    print('verdicts:', dict(collections.Counter(OUT[d]['verdict'] for d in both)))

    # =============== Case 1: same storm at 6 in 10+ in both, different start day
    print('\n=== CASE 1: both forecasts call the same clear day (within a day) at 6 in 10+ (5 in+), different storm start')
    c1 = []; agree = 0
    for d in both:
        _, R = read(OUT[d]); seen = set()
        for Le, pe in R[E_]['per'].items():
            if not pe['ok6'] or Le < 3: continue
            # the American cell for the same clear day, else a day either side
            for Lg in (Le, Le - 1, Le + 1):
                pg = R[G_]['per'].get(Lg)
                if pg and pg['ok6'] and Lg >= 3: break
            else: continue
            key = (pe['sf'], pg['sf'])
            if key in seen: continue
            seen.add(key)
            if pe['sf'] == pg['sf']: agree += 1; continue
            X = d + Le * day
            c1.append(dict(d=d, X=X, Le=Le, Lg=Lg, e=pe, g=pg, R=R))
    print(f'  mornings x storms where both call it: agree on the start {agree}, differ {len(c1)}')
    stats = collections.Counter(); storms = collections.defaultdict(list)
    for c in c1:
        d, X = c['d'], c['X']; T = truth(d, X); se, sg = c['e']['sf'], c['g']['sf']
        early = E_ if se < sg else G_; s_early, s_late = min(se, sg), max(se, sg)
        res = {}
        for name, tv in (('wet', T['run_start']), ('snow1', T['snow1_in_run'])):
            tv0 = None if tv is None else max(tv, 0)       # a storm already under way counts as "today"
            if tv0 is None: res[name] = 'no such day'
            elif tv0 == s_early: res[name] = 'earlier right'
            elif tv0 == s_late: res[name] = 'later right'
            elif tv0 < s_early: res[name] = 'both late (earlier closer)'
            elif tv0 > s_late: res[name] = 'both early (later closer)'
            else: res[name] = 'between'
            stats[(name, res[name])] += 1
        storms[X - ((X - D(2000, 1, 1)).days % 1) * day].append(c)
        c['T'] = T; c['res'] = res; c['early'] = early
        print(f"  {d} clear day {X} | European {c['e']['c'][0]}/{c['e']['c'][1]} start {f(se)} ({c['e']['level']}) | American {c['g']['c'][0]}/{c['g']['c'][1]} start {f(sg)} ({c['g']['level']}) | "
              f"truth: wet run starts {f(T['run_start'])}, first 1 in+ {f(T['snow1_in_run'])} (literal first wet {f(T['wet_first'])}, first 1 in+ {f(T['snow1_first'])}) | earlier = {NAME[early]} | wet: {res['wet']}; 1 in+: {res['snow1']} | watcher that morning: {OUT[d]['verdict']} | prize {[str(x) for x in prize_near(X)]}")
    print('  tallies by morning:', {f'{k[0]}: {k[1]}': v for k, v in sorted(stats.items())})
    # by storm (group mornings whose clear days are within 3 days)
    groups = []
    for c in sorted(c1, key=lambda c: c['X']):
        if groups and (c['X'] - groups[-1][-1]['X']).days <= 3: groups[-1].append(c)
        else: groups.append([c])
    print(f'  separate storms with a start conflict: {len(groups)}')
    for g in groups:
        print(f"    storm clear {g[0]['X']}..{g[-1]['X']}: mornings {[str(c['d']) for c in g]} | earlier forecast {[NAME[c['early']][:2] for c in g]} | wet {[c['res']['wet'] for c in g]} | 1 in+ {[c['res']['snow1'] for c in g]}")

    # =============== Case 2: one says FLY TOMORROW / POSSIBLE, the other has the snow starting today or tomorrow
    print('\n=== CASE 2: one forecast alone says FLY TOMORROW or POSSIBLE; the other has half its versions with a snow day today or tomorrow')
    c2 = []; flymorn = []
    for d in both:
        _, R = read(OUT[d])
        for src, oth in ((E_, G_), (G_, E_)):
            calls = [(L, p) for L, p in R[src]['per'].items() if p['level'] in ('FLY TOMORROW', 'POSSIBLE')]
            if not calls: continue
            L, p = max(calls, key=lambda x: (LV.index(x[1]['level']), x[1]['c'][0] / x[1]['c'][1]))
            w = R[oth]['w']; po = R[oth]['per'].get(L)
            rec = dict(d=d, src=src, oth=oth, L=L, p=p, w_oth=w[:4], w_src=R[src]['w'][:4], po=po, X=d + L * day)
            flymorn.append(rec)
            if (w[0] is not None and w[0] + 1e-9 >= THR) or (w[1] is not None and w[1] + 1e-9 >= THR): c2.append(rec)
    def line(r):
        d, X = r['d'], r['X']; T = truth(d, X); po = r['po']
        g = lambda v: '-' if v is None else f'{v:.2f}'
        t1 = d + day
        return (f"  {d} {NAME[r['src']]} {r['p']['level']} {r['p']['c'][0]}/{r['p']['c'][1]} (clear day {X}, its start d+{r['p']['sf']}; its wet share today/tomorrow/d+2 {g(r['w_src'][0])}/{g(r['w_src'][1])}/{g(r['w_src'][2])}) | "
                f"{NAME[r['oth']]}: wet share today/tomorrow/d+2 {g(r['w_oth'][0])}/{g(r['w_oth'][1])}/{g(r['w_oth'][2])}, same clear day " + (f"{po['c'][0]}/{po['c'][1]} start {f(po['sf'])} ({po['level']})" if po else 'not judged') +
                f" | truth: today {'wet' if wet_t(d) else 'dry'} {fsnow(d):.1f} in, tomorrow (travel day) {'wet' if wet_t(t1) else 'dry'} {fsnow(t1):.1f} in, d+2 {'wet' if wet_t(d + 2 * day) else 'dry'} {fsnow(d + 2 * day):.1f} in; wet run starts {f(T['run_start'])}, first 1 in+ {f(T['snow1_in_run'])} | watcher verdict {OUT[d]['verdict']} | prize {[str(x) for x in prize_near(X)]}")
    print(f'  mornings where one forecast alone gives FLY TOMORROW / POSSIBLE: {len(flymorn)}; of them the other forecast has snow today or tomorrow: {len(c2)}')
    for r in c2: print(line(r))
    print('\n  ALL FLY TOMORROW / POSSIBLE mornings (either forecast) with the other forecast\'s timing, for reference:')
    for r in flymorn: print(line(r))

    # =============== European alone at 9 in 10
    print('\n=== EUROPEAN at 9 in 10+ (5 in+, clear day 3-8 days ahead): every stored morning')
    eu = []
    for d in sorted(OUT):
        _, R = read(OUT[d])
        hits = [(L, p) for L, p in R[E_]['per'].items() if p['ok9'] and p['inwin']]
        if not hits: continue
        L, p = max(hits, key=lambda x: x[1]['c'][0] / x[1]['c'][1]); X = d + L * day
        pg = R[G_]['per'].get(L); T = truth(d, X)
        eu.append((d, L, p, X, pg, R, T))
    print(f'  {len(eu)} mornings')
    for d, L, p, X, pg, R, T in eu:
        g = lambda v: '-' if v is None else f'{v:.2f}'
        own = 'ITS OWN DECISION MORNING' if p['sf'] == 2 and R[E_]['dry1'] else ('snow 3+ days off: before its decision morning' if p['sf'] >= 3 else 'after it: snow today or tomorrow')
        print(f"  {d} European {p['c'][0]}/{p['c'][1]} clear day {X} (d+{L}); its storm start {f(p['sf'])}, wet share today/tomorrow/d+2 {g(R[E_]['w'][0])}/{g(R[E_]['w'][1])}/{g(R[E_]['w'][2])} -> {p['level']} ({own}) | "
              f"American same day " + (f"{pg['c'][0]}/{pg['c'][1]} start {f(pg['sf'])} ({pg['level']})" if pg else 'n/a') + f" | watcher: {OUT[d]['verdict']} | truth: wet run starts {f(T['run_start'])}, first 1 in+ {f(T['snow1_in_run'])}, snow d..clear {storm_snow(d, X):.0f} in | prize {[str(x) for x in prize_near(X)]}")
    # for each of those storms: the European count on ITS decision morning (sf == 2 and tomorrow dry) for the same clear day
    print('\n  the same storms on the European\'s own decision morning (its start = d+2 and its tomorrow dry), any count:')
    seenX = []
    for d, L, p, X, pg, R, T in eu:
        if any(abs((X - x).days) <= 2 for x in seenX): continue
        seenX.append(X); found = []
        for back in range(-3, 9):
            m = d - back * day
            if m not in OUT: continue
            _, R2 = read(OUT[m])
            for L2, p2 in R2[E_]['per'].items():
                if abs((m + L2 * day - X).days) <= 1 and p2['sf'] == 2 and R2[E_]['dry1'] and 3 <= L2 <= 8:
                    pg2 = R2[G_]['per'].get(L2)
                    found.append(f"{m}: European {p2['c'][0]}/{p2['c'][1]} ({p2['level'] if p2['level'] != 'none' else 'under 5 in 10'}), American " + (f"{pg2['c'][0]}/{pg2['c'][1]} start {f(pg2['sf'])} ({pg2['level']})" if pg2 else 'n/a') + f", watcher {OUT[m]['verdict']}")
        print(f"    storm with clear day ~{X}: " + (' ; '.join(sorted(set(found))) if found else 'the European never had a morning with tomorrow dry and the snow the day after for it'))

if __name__ == '__main__':
    main()
