#!/usr/bin/env python3
"""Step 6: the heads-up and "possible" levels by camera.
Every morning's level comes from the LIVE watcher's own code (watch.py, untouched) run on every stored start day, the
way replay_fly.py does it: only the download is replaced by the stored files. American forecast only (gefs11 Jan 2017 -
Mar 2020, gefs Nov 2020 - Mar 2026): the forecast every test is on. A second pass reads both forecasts where the stored
European files exist (Nov 2023 on).
For a morning D at a level:  shot = a camera shot morning on any of D+1 .. D+8.
A morning with no shot morning found counts 'unknown' only when a day of that window was never looked at AND could be a
storm day: it is listed in the camera file with its movie not fetched (those are storm days), or it is not in the file
and has no station report (the station list is what the camera set was built from). Otherwise 'no'.
Episodes = runs of mornings at the level (or higher) no more than 2 days apart; an episode is graded from its first
morning + 1 to its last morning + 8."""
import sys, os, io, json, csv, gzip, glob, collections, contextlib
import crlib as L
C, ab, AR, day = L.C, L.ab, L.AR, L.day
sys.path.insert(0, L.SRC)
_a = sys.argv[:]; sys.argv = ['x', 'x']
import watch
sys.argv = _a
here = L.SRC
def rows(src):
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(os.path.join(here, src, '*.csv.gz'))):
        for r in csv.DictReader(gzip.open(f, 'rt')):
            d[r['init']].append((r['member'], r['kind'], int(r['hour']), float(r['value'])))
    return d
watch.setup(); watch.PROBE = False; watch.nws = lambda: {}; watch.alerts = lambda: []
def _nonet(*a, **k): raise RuntimeError('no network in a replay')
watch.http_json = _nonet; watch.sql = _nonet
L.setup()
ORDER = ['none', 'WATCHING', 'UNDER THE BAR', 'LATE', 'HEADS-UP', 'POSSIBLE', 'FLY TOMORROW']

def replay(sources, inits_of):
    """sources = [(stored folder, watcher slot, versions)]; returns {morning: dict(verdict, best first day, storm start, share)}"""
    R = {src: rows(src) for src, slot, n in sources}
    def feed(slot):
        srcs = [(src, n) for src, s, n in sources if s == slot]
        def f(d):
            k = d.strftime('%Y%m%d')
            for src, n in srcs:
                if k in R[src]:
                    watch.NOMINAL[slot] = n; watch.NEED_N[slot] = int(n * 0.8); watch.RULE['scale'][slot] = ab.SCALE[src]
                    return R[src][k]
            return []
        return f
    watch.F.gefs_day = feed('gefs'); watch.F.ecmwf_day = feed('ecmwf')
    out = {}
    for i in inits_of:
        # the versions and the scale of the set that holds this morning (set before the read: the bar uses them)
        for src, slot, n in sources:
            if i.strftime('%Y%m%d') in R[src]: watch.NOMINAL[slot] = n; watch.NEED_N[slot] = int(n * 0.8); watch.RULE['scale'][slot] = ab.SCALE[src]
        watch.argv = ['watch.py', '--date', str(i)]; watch.NOTES.clear(); watch.RAWP.clear()
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf): watch.main()
        except SystemExit: pass
        t = buf.getvalue(); o = json.loads(t[:t.rindex('VERDICT')])
        b = o.get('best') or {}; why = b.get('why') or {}
        out[i] = dict(verdict=o['verdict'], first_day=b.get('first_day'), source=why.get('source'), share=why.get('share'), storm_starts=why.get('storm_starts'),
                      stale=o['run_days_old'], levels={r['days_ahead']: r['level'] for r in o['days'] if r['level'] not in ('none',)})
    return out

def shot_window(i, a=1, b=8):
    ds = [i + k * day for k in range(a, b + 1)]
    ys = [d for d in ds if L.is_yes(d)]
    if ys: return 'yes', ys
    unk = [d for d in ds if L.unfetched(d) or (L.lab(d) is None and C.snow(d) is None)]
    return ('unknown' if unk else 'no'), []

def test_level(run, i):
    """the level from the TEST's own functions (replay_fly's expectation), highest over the target days 3-8"""
    best = 'none'
    dry = AR.fdry(run, i, 1)
    for Ld in range(3, 9):
        s = {x: AR.fires(run, i, Ld, AR.rule(x, (3, 8))) is not None for x in (0.9, 0.6, 0.5)}
        sf = AR.fstart(run, i, Ld); sf = Ld if sf is None else sf
        e = 'FLY TOMORROW' if s[0.9] and sf == 2 and dry else 'POSSIBLE' if s[0.6] and sf == 2 and dry else 'LATE' if s[0.6] and (sf < 2 or (sf == 2 and not dry)) else ('HEADS-UP' if sf >= 3 else 'UNDER THE BAR') if s[0.5] else 'none'
        if ORDER.index(e) > ORDER.index(best): best = e
    return best

def analyse(LV, name):
    mornings = sorted(LV)
    res = dict(mornings=len(mornings), by_level={}, episodes={})
    allw = collections.Counter(shot_window(i)[0] for i in mornings)
    res['base_rate'] = dict(allw)
    print(f"== {name}: {len(mornings)} mornings | any morning: a shot morning within 8 days on {allw['yes']} ({allw['yes'] / len(mornings):.0%}), unknown {allw['unknown']}")
    for lv in ('FLY TOMORROW', 'POSSIBLE', 'HEADS-UP', 'LATE', 'UNDER THE BAR', 'WATCHING', 'none'):
        ms = [i for i in mornings if LV[i]['verdict'] == lv]
        c = collections.Counter(shot_window(i)[0] for i in ms)
        h = {k: collections.Counter(shot_window(i)[0] for i in ms if (C.wyear(i) <= 2021) == (k == 'h1')) for k in ('h1', 'h2')}
        res['by_level'][lv] = dict(mornings=len(ms), shot=c['yes'], no=c['no'], unknown=c['unknown'], h1=dict(h['h1']), h2=dict(h['h2']), list=[(str(i), shot_window(i)[0]) for i in ms] if len(ms) <= 80 else None)
        if ms: print(f"   {lv:14} {len(ms):4} mornings | shot within 8 days {c['yes']:3} | no {c['no']:3} | unknown {c['unknown']:2} | 2017-21 {h['h1']['yes']}/{sum(h['h1'].values())} 2022-26 {h['h2']['yes']}/{sum(h['h2'].values())}")
    # episodes
    def episodes(test):
        eps = []; cur = []
        for i in mornings:
            if test(LV[i]['verdict']):
                if cur and (i - cur[-1]).days > 2: eps.append(cur); cur = []
                cur.append(i)
        if cur: eps.append(cur)
        return eps
    def later(ep, levels, within=8, strictly_after=True):
        """a morning at one of `levels` from the episode's first morning (+1) to its last morning + within"""
        lo = ep[0] + (day if strictly_after else 0 * day); hi = ep[-1] + within * day
        return [i for i in mornings if lo <= i <= hi and LV[i]['verdict'] in levels]
    for lv, test in (('HEADS-UP', lambda v: v == 'HEADS-UP'), ('POSSIBLE', lambda v: v == 'POSSIBLE'), ('FLY TOMORROW', lambda v: v == 'FLY TOMORROW'), ('LATE', lambda v: v == 'LATE')):
        eps = episodes(test); rowsE = []
        for ep in eps:
            ds = [ep[0] + k * day for k in range(1, (ep[-1] - ep[0]).days + 9)]
            ys = [d for d in ds if L.is_yes(d)]
            unk = [d for d in ds if L.unfetched(d) or (L.lab(d) is None and C.snow(d) is None)]
            cl = L.W.closures()
            rowsE.append(dict(first=str(ep[0]), last=str(ep[-1]), mornings=len(ep), shot='yes' if ys else ('unknown' if unk else 'no'), shot_mornings=[str(d) for d in ys],
                              shot_park_open=bool([d for d in ys if not cl.closed(d)]),
                              to_fly=bool(later(ep, ('FLY TOMORROW',))), to_fly_or_possible=bool(later(ep, ('FLY TOMORROW', 'POSSIBLE'))),
                              to_late=bool(later(ep, ('LATE',))), winter=C.wyear(ep[0])))
        n = len(rowsE)
        t = dict(episodes=n, shot=sum(r['shot'] == 'yes' for r in rowsE), unknown=sum(r['shot'] == 'unknown' for r in rowsE), shot_park_open=sum(r['shot_park_open'] for r in rowsE),
                 became_fly=sum(r['to_fly'] for r in rowsE), became_fly_or_possible=sum(r['to_fly_or_possible'] for r in rowsE),
                 became_late_only=sum(r['to_late'] and not r['to_fly_or_possible'] for r in rowsE),
                 h1=dict(n=sum(r['winter'] <= 2021 for r in rowsE), shot=sum(r['shot'] == 'yes' and r['winter'] <= 2021 for r in rowsE)),
                 h2=dict(n=sum(r['winter'] > 2021 for r in rowsE), shot=sum(r['shot'] == 'yes' and r['winter'] > 2021 for r in rowsE)), rows=rowsE)
        res['episodes'][lv] = t
        print(f"   {lv} episodes: {n} | a shot morning within 8 days of the episode {t['shot']} (unknown {t['unknown']}; with the park open {t['shot_park_open']}) | went on to FLY TOMORROW {t['became_fly']}, to FLY or POSSIBLE {t['became_fly_or_possible']}, only to LATE {t['became_late_only']} | 2017-21 {t['h1']['shot']}/{t['h1']['n']} 2022-26 {t['h2']['shot']}/{t['h2']['n']}")
    # POSSIBLE that never became a strong call (the grade the message quotes "about half on paper, one in four with closures")
    pe = [r for r in res['episodes']['POSSIBLE']['rows'] if not r['to_fly']]
    res['possible_never_strong'] = dict(episodes=len(pe), shot=sum(r['shot'] == 'yes' for r in pe), shot_park_open=sum(r['shot_park_open'] for r in pe), rows=pe)
    print(f"   POSSIBLE episodes that never became FLY TOMORROW: {len(pe)} | shot morning within 8 days {res['possible_never_strong']['shot']} | with the park open {res['possible_never_strong']['shot_park_open']}")
    for r in pe: print(f"        {r['first']}..{r['last']} shot {r['shot']} {r['shot_mornings']} park open {r['shot_park_open']}")
    return res

if __name__ == '__main__':
    OUT = {}
    inits = sorted(set(AR.RUNS['gefs11'].inits) | set(AR.RUNS['gefs'].inits))
    LV = replay([('gefs11', 'gefs', 21), ('gefs', 'gefs', 31)], inits)
    # cross-check against the test's own functions (as replay_fly.py): the two must give the same level every morning
    diff = []
    for i in inits:
        run = AR.RUNS['gefs11'] if i in AR.RUNS['gefs11'].M else AR.RUNS['gefs']
        e = test_level(run, i); g = LV[i]['verdict']; g2 = 'none' if g == 'WATCHING' else g
        if g2 != e and not LV[i]['stale'].get('gefs'): diff.append((str(i), g, e))
    print(f'watcher replay vs the test functions: {len(inits)} mornings, {len(diff)} differ', diff[:10])
    OUT['american'] = analyse(LV, 'American forecast only, Jan 2017 - Mar 2026'); OUT['american']['replay_vs_test_differences'] = diff
    OUT['american']['levels'] = {str(i): v['verdict'] for i, v in LV.items()}
    # both forecasts where the European files are stored (Nov 2023 on)
    AR.RUNS['ecmwf'], AR.PM0['ecmwf'] = AR.load('ecmwf')
    both = sorted(i for i in AR.RUNS['gefs'].inits if i in AR.RUNS['ecmwf'].M)
    LV2 = replay([('gefs', 'gefs', 31), ('ecmwf', 'ecmwf', 50)], both)
    OUT['both'] = analyse(LV2, 'both forecasts as live, Nov 2023 - Mar 2026 (stored European files)')
    OUT['both']['levels'] = {str(i): dict(verdict=v['verdict'], source=v['source']) for i, v in LV2.items()}
    L.jdump(OUT, 'results_levels.json')
