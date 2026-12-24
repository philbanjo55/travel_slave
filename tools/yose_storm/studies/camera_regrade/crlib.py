#!/usr/bin/env python3
"""Camera regrade study library (24 Dec 2026). BACKTEST ONLY: nothing outside this folder is written.

Everything that decides a trip is IMPORTED from the project, unchanged: the forecast reading and the trigger
(arrive.fires -> ab.share -> ab.hit), the travel timing of policy 'last' (arrive.fstart, arrive.fdry: the forecast has
tomorrow dry and the first snow day the day after; fly tomorrow), the merge of a later call into a stay, the station
grading (arrive.grade, ab.outcome) and the stay (arrive.stay: through the aimed clear day + 1, then up to 3 more days
while no strict prize has come). `run_cell` below calls arrive.simulate itself; the only thing wrapped is
arrive.grade, to COUNT the mornings the station truth cannot grade (arrive.simulate drops them silently).

What is new here is the second grade: what the webcams showed on each full day of the stay
(studies/camera_truth/merged_all.csv, majority of three labellers).
  shot morning         a day labelled prize = yes
  trip grade           'yes'      at least one shot morning in the stay
                       'unknown'  no shot morning on the days that were looked at, and at least one stay day was never
                                  looked at: it is not in the file, or it is listed there with its movie not fetched (cap)
                       'no'       every stay day is in the file and none is a shot morning (days on which the camera was
                                  down, usable = no, are counted and listed: they cannot be fetched)
Stays for the camera grade:
  S  the stored stay (arrive.stay; the extension is decided by the STATION prize). Reproduces the earlier counts.
  P  the planned stay only: the day after the flight through the aimed clear day + 1
  C  camera stay: P, then up to 3 more days while no shot morning has been seen (a missing day counts as not seen)
"""
import sys, os, csv, json, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
STUDIES = os.path.dirname(HERE)
SRC = os.path.dirname(STUDIES)
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(STUDIES, 'window_count'))
import wclib as W            # sets ARRIVE_CACHE (read-only pickles of the stored forecasts); imports chase / ab / arrive
C, ab, AR = W.C, W.ab, W.AR
day = C.day; D = C.D
BIG = W.BIG
CT = os.path.join(STUDIES, 'camera_truth')
P_STRICT = ab.TR['strict']

def setup():
    return W.setup()

# ------------------------------------------------------------------ the camera file
CAM = {}
for _r in csv.DictReader(open(os.path.join(CT, 'merged_all.csv'))):
    CAM[D.fromisoformat(_r['date'])] = _r
def _unfetched():
    """days that ARE listed in the camera file but whose valley-floor movie was never fetched (round 2 stopped at a cap of
    120 movies: camera_truth/PICTURES_README.md, 'Not fetched (cap): 67 days'). They are storm days; a picture exists."""
    out = set(); on = False
    for line in open(os.path.join(CT, 'PICTURES_README.md')):
        if line.startswith('### Not fetched (cap)'): on = True; continue
        if on and line.startswith('###'): break
        if on:
            for x in line.replace(',', ' ').split():
                try: out.add(D.fromisoformat(x))
                except ValueError: pass
    return out
UNFETCHED = _unfetched()
def unfetched(d):
    """in the file, no usable valley picture, and the reason is that the movie was not fetched (not that the camera was down)"""
    r = CAM.get(d)
    return r is not None and r['usable'] not in ('yes', 'late') and d in UNFETCHED
def lab(d):
    """'yes' / 'near' / 'no' / 'split' = the majority prize label; 'nopic' = in the file but the valley camera was down;
    None = nobody has looked at the day: it is not in the file, or it is listed there but its movie was never fetched"""
    r = CAM.get(d)
    if r is None or unfetched(d): return None
    if r['usable'] not in ('yes', 'late'): return 'nopic'
    return r['prize'] if r['prize'] in ('yes', 'near', 'no', 'split') else 'nopic'
def is_yes(d): return lab(d) == 'yes'

# ------------------------------------------------------------------ storms (camera_truth/storms.csv, storm_days.csv)
def storms():
    """every storm of the camera set with its days, as storm_analysis.py builds them (same fields, same rules)"""
    SD = list(csv.DictReader(open(os.path.join(CT, 'storm_days.csv'))))
    byst = collections.defaultdict(list)
    for r in SD: byst[r['storm']].append(r)
    out = []
    for s in csv.DictReader(open(os.path.join(CT, 'storms.csv'))):
        rows = sorted(byst.get(s['storm'], []), key=lambda r: r['date'])
        ds = [D.fromisoformat(r['date']) for r in rows]
        seen = [d for d in ds if d in CAM and CAM[d]['usable'] in ('yes', 'late')]
        out.append(dict(sid=s['storm'], winter=int(s['winter']), first=D.fromisoformat(s['first_snow_report']), last=D.fromisoformat(s['last_snow_report']),
                        days=ds, roles={D.fromisoformat(r['date']): r['role'] for r in rows}, seen=seen,
                        yes=[d for d in ds if is_yes(d)], near=[d for d in ds if lab(d) == 'near'],
                        valley=float(s['valley_in'] or 0), hetch=float(s['hetch_in'] or 0),
                        tot=max(float(s['valley_in'] or 0), float(s['hetch_in'] or 0)), max_day=float(s['max_day_in'] or 0), station=s['station']))
    return out
STORMS = storms()
def storm_of_day():
    m = {}
    for s in STORMS:
        for d in s['days']: m.setdefault(d, s['sid'])
    return m
STORM_DAY = storm_of_day()

# ------------------------------------------------------------------ trips for one grid cell (arrive.simulate, untouched)
def run_cell(srcs, share, win, need):
    """trips (dicts in wclib's shape) of the stored rule at this bar, and the mornings the station truth could not grade"""
    R = AR.rule(share, win, need); ungraded = []; out = []
    orig = AR.grade
    def grade(i, L, A):
        r = orig(i, L, A)
        if r[0] is None or r[1] is None: ungraded.append((str(i), L, A))
        return r
    AR.grade = grade
    try:
        for s in srcs:
            for t in AR.simulate(AR.RUNS[s], R, 'last', thr=0.5):
                o, n = AR.stay(t)
                out.append(dict(src=s, i=t.i, X=t.X, L=t.L, A=t.A, wy=t.wy, out=o, out2=t.out, nights=n, base_nights=t.L - t.A + 1,
                                inb=t.inb, inf=AR.in_first_floor(t), share=round(t.share, 3), merged=t.merged))
    finally:
        AR.grade = orig
    return sorted(out, key=lambda t: t['i']), ungraded

def fly_day(t): return t['i'] + t['A'] * day
def first_day(t): return t['i'] + (t['A'] + 1) * day
def stay_days(t, stay='S'):
    f = first_day(t)
    if stay == 'S': return [f + k * day for k in range(t['nights'])]
    base = [f + k * day for k in range(t['base_nights'])]
    if stay == 'P': return base
    if stay == 'C':
        if any(is_yes(d) for d in base): return base
        out = list(base)
        for k in range(1, 4):
            d = base[-1] + k * day; out.append(d)
            if is_yes(d): break
        return out
    raise ValueError(stay)

def cam_trip(t, stay='S'):
    sd = stay_days(t, stay); L = [(d, lab(d)) for d in sd]
    yes = [d for d, x in L if x == 'yes']; near = [d for d, x in L if x == 'near']
    missing = [d for d, x in L if x is None]; nopic = [d for d, x in L if x == 'nopic']
    grade = 'yes' if yes else ('unknown' if missing else 'no')
    cl = W.closures()
    return dict(grade=grade, yes=yes, near=near, missing=missing, nopic=nopic, days=sd,
                yes_open=[d for d in yes if not cl.closed(d)], yes3=[d for d in yes if CAM[d]['yes_votes'] == '3'],
                first_yes_vs_aimed=(yes[0] - t['X']).days if yes else None,
                yes_vs_aimed=[(d - t['X']).days for d in yes])

# ------------------------------------------------------------------ why a trip had no shot morning (labels only)
WHITE = ('dusted', 'plastered'); OPEN = ('clear', 'partly')
def why_no_shot(t, stay='S'):
    """a mechanical reading of the labellers' own columns over the stay:
       no snow cover    the meadow never shows a full white cover on a usable day
       sky never opened trees white (dusted / plastered, morning or noon) with a full cover on some day, but on none of
                        those days was the sky open (clear / partly at 08-10 h or at noon) with the cliffs at least partly seen
       trees bare       the sky did open over a full cover, but the trees were bare on every such day
       near only        anything else (in practice: the parts are all there on some day and the majority label is 'near')
       days not in the camera file / camera down: fewer than half of the days from the aimed clear day - 1 on were seen"""
    sd = stay_days(t, stay); rows = [(d, CAM.get(d)) for d in sd]
    use = [(d, r) for d, r in rows if r is not None and r['usable'] in ('yes', 'late')]
    late = [d for d in sd if d >= t['X'] - day]
    if sum(1 for d, r in use if d in late) * 2 < len(late):
        nm = sum(1 for d in late if lab(d) is None)
        return 'days not in the camera file' if nm * 2 >= len(late) - sum(1 for d, r in use if d in late) else 'camera down'
    cover = [(d, r) for d, r in use if r['ground'] == 'cover']
    if not cover: return 'no snow cover on the meadow'
    def white(r): return r['trees_am'] in WHITE or r['trees_noon'] in WHITE
    def opened(r): return (r['sky_am'] in OPEN or r['sky_noon'] in OPEN) and r['cliffs_am'] in ('yes', 'partly')
    w = [(d, r) for d, r in cover if white(r)]; o = [(d, r) for d, r in cover if opened(r)]
    if w and not any(opened(r) for d, r in w): return 'sky never opened while the trees were white'
    if o and not any(white(r) for d, r in o): return 'trees bare by the time it cleared'
    return 'near only: white trees and an open sky are both on the labels, the majority still called it one thing short'
def strip(t, stay='S'):
    """one line per stay day: date label (sky am>noon, trees am>noon, ground); * = the station's strict prize day"""
    out = []
    for d in stay_days(t, stay):
        r = CAM.get(d); x = lab(d)
        tag = ('?' if r is None else '? (listed, movie not fetched)') if x is None else x.upper() if x == 'yes' else 'camera down' if x == 'nopic' else x
        det = '' if x in (None, 'nopic') else f" ({r['sky_am']}>{r['sky_noon']}, trees {r['trees_am']}>{r['trees_noon']}, ground {r['ground']})"
        out.append(f"{d.strftime('%d %b')}{'*' if P_STRICT.get(d) else ''}{'=X' if d == t['X'] else ''}: {tag}{det}")
    return out

# ------------------------------------------------------------------ tallies
def shot_storms(lo, hi):
    return [s for s in STORMS if lo <= s['winter'] <= hi and s['yes']]
def seen_storms(lo, hi):
    return [s for s in STORMS if lo <= s['winter'] <= hi and s['seen']]

def tally(tr, winters, wlo, whi, stay='S', split=2021):
    """station and camera tallies for a list of trips. wlo..whi = the winters whose storms are counted for coverage."""
    n = len(tr); cams = [cam_trip(t, stay) for t in tr]
    g = collections.Counter(c['grade'] for c in cams)
    inside = set()
    for c in cams: inside |= set(c['days'])
    ss = shot_storms(wlo, whi); allst = seen_storms(wlo, whi)
    cov = [s for s in ss if any(d in inside for d in s['yes'])]
    into = [s for s in allst if any(d in inside for d in s['days'] if s['roles'][d] in ('snow', 'gap'))]     # storms he sat through (any size, shot or not)
    days = sum(len(c['days']) for c in cams); ym = sum(len(c['yes']) for c in cams)
    miss = sum(len(c['missing']) for c in cams)
    def half(lo, hi):
        v = [(t, c) for t, c in zip(tr, cams) if lo <= t['wy'] <= hi]
        return dict(trips=len(v), prize=sum(t['out'] == 'prize' for t, c in v), cam_yes=sum(c['grade'] == 'yes' for t, c in v),
                    cam_no=sum(c['grade'] == 'no' for t, c in v), cam_unknown=sum(c['grade'] == 'unknown' for t, c in v),
                    shot_mornings=sum(len(c['yes']) for t, c in v), days=sum(len(c['days']) for t, c in v))
    return dict(trips=n, per_winter=round(n / winters, 2) if winters else None,
                prize=sum(t['out'] == 'prize' for t in tr), open=sum(W.reachable(t) for t in tr),
                nothing=sum(t['out'] == 'nothing' for t in tr), in_first=sum(bool(t['inf']) for t in tr),
                cam_yes=g['yes'], cam_no=g['no'], cam_unknown=g['unknown'],
                cam_yes_open=sum(bool(c['yes_open']) for c in cams), cam_yes_unanimous=sum(bool(c['yes3']) for c in cams),
                cam_unknown_station_nothing=sum(c['grade'] == 'unknown' and t['out'] == 'nothing' for t, c in zip(tr, cams)),
                cam_unknown_station_prize=sum(c['grade'] == 'unknown' and t['out'] == 'prize' for t, c in zip(tr, cams)),
                cam_wasted_unknown_as_no=g['no'] + g['unknown'], cam_wasted_unknown_out=g['no'],
                shot_storms_covered=len(cov), shot_storms=len(ss),
                shot_storms_5in_covered=sum(s['tot'] >= 5 for s in cov), shot_storms_5in=sum(s['tot'] >= 5 for s in ss),
                storms_sat_through=len(into), storms_sat_through_with_shot=sum(bool(s['yes']) for s in into), storms_all=len(allst),
                days=days, days_per_trip=round(days / n, 1) if n else None,
                shot_mornings=ym, shot_mornings_per_trip=round(ym / n, 2) if n else None,
                shot_mornings_per_day=round(ym / days, 3) if days else None,
                days_missing=miss, days_nopic=sum(len(c['nopic']) for c in cams),
                trips_with_missing_days=sum(bool(c['missing']) for c in cams),
                h1=half(-10 ** 9, split), h2=half(split + 1, 10 ** 9), covered_sids=[s['sid'] for s in cov])

def trip_row(t, stay='S'):
    c = cam_trip(t, stay)
    return dict(src=t['src'], decided=str(t['i']), share=t['share'], fly=str(fly_day(t)), aimed_clear_day=str(t['X']), lead=t['L'],
                stay_from=str(c['days'][0]), stay_to=str(c['days'][-1]), days_on_site=len(c['days']), station=t['out'], park_open_prize=bool(W.reachable(t)),
                camera=c['grade'], shot_mornings=[str(d) for d in c['yes']], shot_mornings_park_open=[str(d) for d in c['yes_open']], shot_mornings_unanimous=[str(d) for d in c['yes3']], near_mornings=[str(d) for d in c['near']],
                missing_days=[str(d) for d in c['missing']], camera_down_days=[str(d) for d in c['nopic']],
                first_shot_vs_aimed=c['first_yes_vs_aimed'], shot_vs_aimed=c['yes_vs_aimed'],
                why_no_shot=None if c['yes'] else why_no_shot(t, stay), winter=t['wy'], merged=t['merged'], strip=strip(t, stay))

def winters(srcs, lo=None):
    """winter-equivalents: Nov-Mar start days / 151 (arrive.winters), optionally from a first start day on"""
    return sum(sum(1 for i in AR.RUNS[s].inits if lo is None or i >= lo) for s in srcs) / 151.0

def cellname(need, share, win):
    return f"{need:g} in | {share:g} | {win[0]}-{win[1]}"
def jdump(obj, name):
    json.dump(obj, open(os.path.join(HERE, name), 'w'), indent=1, default=str)
def jload(name):
    return json.load(open(os.path.join(HERE, name)))
