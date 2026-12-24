#!/usr/bin/env python3
"""Question 6 (and the discussion part of question 5): the Hanford forecast discussion (AFDHNX) as an early heads-up.

Each morning's reading = the newest discussion sent before 4 AM Pacific (7 AM Eastern). Flags read from its snow
sentences (machine-read, see nwlib.afd_facts):
   sl45 / sl50   it names a snow level at or under 4,500 / 5,000 ft
   valley        it names Yosemite Valley / the valley floor in a snow sentence
   big           heavy-snow or winter-storm wording
   sl45big       sl45 and big together
(a) per storm of 5 in+ (2009-2026): the flags on each of the 8 mornings before the first snow day, and the 'lead' =
    the longest unbroken run of mornings with the flag ending the morning before the snow (a run is cut at the last
    snow day of an earlier storm, so a flag that belongs to the storm before is not counted)
(b) what a flag is worth on an ordinary morning: of the winter mornings with the flag (no storm under way), how many
    were followed by a 5 in+ storm starting 2-3 days later and 4-7 days later, against all mornings
(c) winters 2017-2026: the flag's lead against the ensemble's first 5-in-10 / 6-in-10 morning
(d) afd_extracts_missed.md: the snow sentences 5, 4, 3 and 2 mornings before each missed storm of 5 in+
Writes results_afd.json, out_s6_afd.txt (stdout), afd_extracts_missed.md."""
import sys, os, json, re, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'window_count')); sys.path.insert(0, HERE)
import nwlib as N
import wclib as W
C = W.C; day = N.day
ST = N.storms()
ENS = {r['sid']: r for r in json.load(open(os.path.join(HERE, 'out_s0_storms.json')))}
A = N.afds()
print('discussions cached:', len(A), 'from', A[0][0].date(), 'to', A[-1][0].date())
per_year = collections.Counter(N.wyear(t.date()) for t, _ in A)
print('per winter:', dict(sorted(per_year.items())))

_cache = {}
def reading(d):
    """flags of the newest discussion before 4 AM Pacific on d (None if none in the 30 h before)"""
    if d in _cache: return _cache[d]
    a = N.afd_before(N.at4(d))
    if a is None: _cache[d] = None; return None
    f = N.afd_facts(a[1])
    r = dict(sent=a[0], sl=f['sl_min'], el=f['el_min'], valley=f['valley'], big=f['big'], n_snow=f['n_snow'],
             sl45=f['sl_min'] is not None and f['sl_min'] <= 4500, sl50=f['sl_min'] is not None and f['sl_min'] <= 5000,
             el45=f['el_min'] is not None and f['el_min'] <= 4500)
    r['sl45big'] = r['sl45'] and r['big']; r['any_snow'] = f['n_snow'] > 0
    _cache[d] = r; return r
FLAGS = ('sl45', 'sl50', 'el45', 'valley', 'big', 'sl45big')

# ---------------------------------------------------------------- (a) per storm
snow_days = set()
for s in ST:
    d = s['S0']
    while d <= s['Lr']: snow_days.add(d); d += day
def prev_storm_end(s):
    e = [x['Lr'] for x in ST if x['Lr'] < s['S0']]
    return max(e) if e else None
rows = []
for s in ST:
    if s['tot'] < 5: continue
    pe = prev_storm_end(s)
    r = dict(sid=s['sid'], winter=s['winter'], first_report=str(s['F']), first_snow_day=str(s['S0']), valley_in=s['val'], hetch_in=s['het'], shot=s['shot'], covB=s['covB'], cat=s['cat'], flags={}, lead={})
    for k in range(1, 9):
        d = s['S0'] - k * day; x = reading(d)
        r['flags'][k] = None if x is None else {f: x[f] for f in FLAGS} | dict(sl=x['sl'], blocked=(pe is not None and d <= pe))
    for f in FLAGS:
        lead = 0
        for k in range(1, 9):
            x = r['flags'][k]
            if x is None or not x[f] or x['blocked']: break
            lead = k
        r['lead'][f] = lead
    e = ENS.get(s['sid'])
    if e:
        for key in ('first5', 'first6', 'first9'):
            r['ens_' + key + '_days'] = (s['S0'] - N.D(e[key])).days if e[key] else None
        # the count on each morning (best for a clear day of this storm, any timing)
        r['ens_counts'] = {(s['S0'] - N.D(i)).days: f"{v['k']}/{v['tot']}" for i, v in e['per_morning'].items()}
    rows.append(r)
print()
print('== (a) storms of 5 in+: the flag on each morning before the first snow day (S = snow level <= 4,500 ft named, s = <= 5,000, V = names the valley, B = heavy-snow words, . = none, x = that morning belongs to an earlier storm, ? = no discussion)')
print(f"{'storm':5} {'first report':12} {'val':>5} {'het':>5} shot | mornings before the snow: 8  7  6  5  4  3  2  1 | lead (unbroken run) sl45 sl50 valley big | ensemble first 5in10 / 6in10 (days before)")
def cellc(x):
    if x is None: return ' ? '
    if x['blocked']: return ' x '
    c = ('S' if x['sl45'] else ('s' if x['sl50'] else '')) + ('V' if x['valley'] else '') + ('B' if x['big'] else '')
    return f'{c or ".":^3}'
for r in rows:
    print(f"{r['sid']:5} {r['first_report']:12} {r['valley_in']:5.1f} {r['hetch_in']:5.1f} {'Y' if r['shot'] else '.':>4} | {'':24}" + ''.join(cellc(r['flags'][k]) for k in range(8, 0, -1)) +
          f" | {r['lead']['sl45']:>23} {r['lead']['sl50']:>4} {r['lead']['valley']:>6} {r['lead']['big']:>3} | {str(r.get('ens_first5_days', '')):>8} / {str(r.get('ens_first6_days', ''))}")
def share(sel, f, k):
    v = [r for r in sel if r['flags'][k] is not None]
    return sum(1 for r in v if r['flags'][k][f] and not r['flags'][k]['blocked']), len(v)
SUMA = {}
print()
print('   share of storms with the flag on the morning k days before the first snow day (flag present and not belonging to an earlier storm / storms with a discussion)')
for name, sel in (('all storms of 5 in+ 2009-2026', rows), ('shot storms of 5 in+', [r for r in rows if r['shot']]), ('5 in+ at the valley station', [r for r in rows if r['valley_in'] >= 5]),
                  ('12 in+ (larger total)', [r for r in rows if max(r['valley_in'], r['hetch_in']) >= 12]),
                  ('winters 2017-2026', [r for r in rows if r['winter'] >= 2017]), ('2017-2026, not flown by the 6-in-10 rule', [r for r in rows if r['winter'] >= 2017 and not r['covB']])):
    SUMA[name] = {}
    print(f'   {name} (n {len(sel)})')
    for f in FLAGS:
        SUMA[name][f] = {k: share(sel, f, k) for k in range(1, 9)}
        lead = [r['lead'][f] for r in sel]
        SUMA[name][f]['lead_ge'] = {k: sum(x >= k for x in lead) for k in (1, 2, 3, 4, 5, 6, 7)}
        print(f"      {f:8} k=1..8: " + ' '.join(f"{share(sel, f, k)[0]:2}/{share(sel, f, k)[1]:<2}" for k in range(1, 9)) + '   | unbroken lead >= 2: %d, >= 3: %d, >= 4: %d, >= 5: %d' % tuple(sum(x >= k for x in lead) for k in (2, 3, 4, 5)))

# ---------------------------------------------------------------- (b) what the flag is worth on an ordinary morning
starts5 = {s['S0'] for s in ST if s['tot'] >= 5}; starts_shot5 = {s['S0'] for s in ST if s['tot'] >= 5 and s['shot']}
starts1 = {s['S0'] for s in ST}
days = []
d = dt.date(2008, 11, 1)
while d <= dt.date(2026, 3, 31):
    if d.month in (11, 12, 1, 2, 3): days.append(d)
    d += day
def followed(d, lo, hi, S): return any(d + k * day in S for k in range(lo, hi + 1))
BASE = {}
print()
print('== (b) winter mornings Nov-Mar 2008-2026 with a discussion, no storm under way (no snow day of a storm on that day or the day before)')
quiet = [d for d in days if reading(d) is not None and d not in snow_days and d - day not in snow_days]
print(f'   mornings: {len(quiet)} | a 5 in+ storm starts 2-3 days later on {sum(followed(d, 2, 3, starts5) for d in quiet)} ({sum(followed(d, 2, 3, starts5) for d in quiet) / len(quiet):.1%}) | 4-7 days later on {sum(followed(d, 4, 7, starts5) for d in quiet)} ({sum(followed(d, 4, 7, starts5) for d in quiet) / len(quiet):.1%})')
print(f"   {'flag':10} | mornings with it | then a 5 in+ storm starts in 2-3 days | in 4-7 days | in 4-7 days and NOT in 1-3 days | of all the 4-7 day cases the flag catches | lift over all mornings (4-7 d)")
base47 = sum(followed(d, 4, 7, starts5) for d in quiet) / len(quiet)
for f in FLAGS + ('any_snow',):
    v = [d for d in quiet if reading(d)[f]]
    a23 = sum(followed(d, 2, 3, starts5) for d in v); a47 = sum(followed(d, 4, 7, starts5) for d in v)
    only47 = sum(followed(d, 4, 7, starts5) and not followed(d, 0, 3, starts1) for d in v)
    all47 = sum(followed(d, 4, 7, starts5) for d in quiet)
    BASE[f] = dict(mornings=len(v), then_2_3=a23, then_4_7=a47, then_4_7_only=only47, all_4_7=all47, quiet=len(quiet), base_4_7=round(base47, 3),
                   ppv_4_7=round(a47 / len(v), 3) if v else None, recall_4_7=round(a47 / all47, 3) if all47 else None)
    print(f"   {f:10} | {len(v):16} | {a23:5} ({a23 / len(v):.0%})                         | {a47:4} ({a47 / len(v):.0%}) | {only47:5}                            | {a47}/{all47} ({a47 / all47:.0%})                               | x{(a47 / len(v)) / base47:.2f}" if v else f'   {f}: none')
# the same on mornings with NO snow day in the next 3 days (so the flag can only be about something 4+ days out)
quiet3 = [d for d in quiet if not followed(d, 0, 3, starts1)]
b47 = sum(followed(d, 4, 7, starts5) for d in quiet3)
print(f'   mornings with no storm starting in the next 3 days either: {len(quiet3)} | a 5 in+ storm starts 4-7 days later on {b47} ({b47 / len(quiet3):.1%})')
BASE3 = {}
for f in FLAGS + ('any_snow',):
    v = [d for d in quiet3 if reading(d)[f]]
    a47 = sum(followed(d, 4, 7, starts5) for d in v)
    BASE3[f] = dict(mornings=len(v), then_4_7=a47, all_4_7=b47, quiet=len(quiet3))
    if v: print(f"   {f:10} | {len(v):5} mornings | then a 5 in+ storm in 4-7 days {a47:3} ({a47 / len(v):.0%}) | catches {a47}/{b47} | lift x{(a47 / len(v)) / (b47 / len(quiet3)):.2f}")
# split by era of the ensemble record, to compare with the count
print()
print('== (c) winters 2017-2026, mornings with no storm starting in the next 3 days: the discussion flag vs the ensemble count at 3 in 10+ / 5 in 10+ (any target day 3-8 ahead) as a 4-7 day heads-up')
MORN = json.load(open(os.path.join(HERE, 'out_s0_mornings.json')))
q3e = [d for d in quiet3 if str(d) in MORN and MORN[str(d)]['best']]
be = sum(followed(d, 4, 7, starts5) for d in q3e)
CMP = dict(mornings=len(q3e), storm_4_7=be)
print(f'   mornings: {len(q3e)} | a 5 in+ storm starts 4-7 days later on {be} ({be / len(q3e):.1%})')
def rep(name, sel):
    a = sum(followed(d, 4, 7, starts5) for d in sel)
    CMP[name] = dict(mornings=len(sel), then_4_7=a)
    print(f"   {name:58} | {len(sel):4} mornings | then a 5 in+ storm in 4-7 days {a:3} ({(a / len(sel) if sel else 0):.0%}) | catches {a}/{be}")
rep('discussion: snow level <= 4,500 ft', [d for d in q3e if reading(d)['sl45']])
rep('discussion: snow level <= 5,000 ft', [d for d in q3e if reading(d)['sl50']])
rep('discussion: heavy-snow words', [d for d in q3e if reading(d)['big']])
rep('discussion: names the valley with snow', [d for d in q3e if reading(d)['valley']])
rep('ensemble best count >= 3 in 10', [d for d in q3e if MORN[str(d)]['best']['share'] >= 0.3])
rep('ensemble best count >= 5 in 10', [d for d in q3e if MORN[str(d)]['best']['share'] >= 0.5])
rep('ensemble >= 3 in 10 OR discussion snow level <= 4,500', [d for d in q3e if MORN[str(d)]['best']['share'] >= 0.3 or reading(d)['sl45']])
rep('ensemble < 3 in 10 AND discussion snow level <= 4,500', [d for d in q3e if MORN[str(d)]['best']['share'] < 0.3 and reading(d)['sl45']])
rep('ensemble < 3 in 10 AND discussion heavy-snow words', [d for d in q3e if MORN[str(d)]['best']['share'] < 0.3 and reading(d)['big']])
rep('ensemble >= 3 in 10 AND discussion snow level <= 4,500', [d for d in q3e if MORN[str(d)]['best']['share'] >= 0.3 and reading(d)['sl45']])
rep('ensemble >= 3 in 10 AND NOT discussion snow level <= 4,500', [d for d in q3e if MORN[str(d)]['best']['share'] >= 0.3 and not reading(d)['sl45']])
print()
print('   per storm of 5 in+ (2017-2026): unbroken discussion lead (snow level <= 4,500 / heavy-snow words) vs the ensemble first 5-in-10 and 6-in-10 morning')
VS = []
for r in rows:
    if r['winter'] < 2017: continue
    e5, e6 = r.get('ens_first5_days'), r.get('ens_first6_days')
    VS.append(dict(sid=r['sid'], first_report=r['first_report'], lead_sl45=r['lead']['sl45'], lead_big=r['lead']['big'], lead_sl50=r['lead']['sl50'], ens5=e5, ens6=e6, covB=r['covB'], shot=r['shot']))
    print(f"   {r['sid']} {r['first_report']} val {r['valley_in']:5.1f} het {r['hetch_in']:5.1f} | discussion sl45 lead {r['lead']['sl45']} d, sl50 {r['lead']['sl50']} d, heavy-snow words {r['lead']['big']} d | ensemble 5in10 {e5} d, 6in10 {e6} d | {'flown' if r['covB'] else 'not flown'}")
def c(f): return sum(1 for v in VS if f(v))
print(f"   of {len(VS)}: discussion snow-level lead longer than the ensemble's 5-in-10 lead: {c(lambda v: v['lead_sl45'] > (v['ens5'] or 0))} | shorter: {c(lambda v: v['lead_sl45'] < (v['ens5'] or 0))} | same: {c(lambda v: v['lead_sl45'] == (v['ens5'] or 0))}")
print(f"   heavy-snow words lead longer than the 5-in-10 lead: {c(lambda v: v['lead_big'] > (v['ens5'] or 0))} | shorter: {c(lambda v: v['lead_big'] < (v['ens5'] or 0))} | same: {c(lambda v: v['lead_big'] == (v['ens5'] or 0))}")
print(f"   discussion sl45 lead >= 4 days: {c(lambda v: v['lead_sl45'] >= 4)} | ensemble 5in10 >= 4 days: {c(lambda v: (v['ens5'] or 0) >= 4)} | ensemble 6in10 >= 4 days: {c(lambda v: (v['ens6'] or 0) >= 4)}")

# ---------------------------------------------------------------- (d) extracts for the missed storms
MISSED16 = [s for s in ST if 2017 <= s['winter'] <= 2026 and s['tot'] >= 5 and not s['covB'] and s['cat'] != 'no_forecast' and not (s['F'].month == 4)]
PAT = re.compile(r'SNOW LEVEL|YOSEMITE|\d,?\d{3}\s?(FEET|FT)|THOUSAND (FEET|FT)|FEET OF SNOW|HEAVY SNOW|WINTER STORM|SIGNIFICANT', re.I)
md = ['# Forecast discussions before the missed storms of 5 in+ (winters 2017-2026)\n',
      'Newest AFDHNX sent before 4 AM Pacific on each morning: the sentences about snow that name a snow level, Yosemite, a height or heavy snow. Machine-extracted; nothing edited.\n']
EX = []
for s in MISSED16:
    e = ENS[s['sid']]
    md.append(f"\n## {s['sid']}: first report {s['F']} (first snow day {s['S0']}), valley {s['val']} in, Hetch Hetchy {s['het']} in, shot {s['shot']}, not flown because: {s['cat']}")
    for k in (5, 4, 3, 2, 1):
        d = s['S0'] - k * day; a = N.afd_before(N.at4(d)); pm = e['per_morning'].get(str(d))
        cnt = f"{pm['k']} of {pm['tot']} ({pm['level']})" if pm else 'no count for this storm'
        if a is None: md.append(f"\n### {k} mornings before ({d}): no discussion | ensemble {cnt}"); continue
        f = N.afd_facts(a[1]); sents = [x for x in N.afd_sentences(a[1], re.compile('SNOW', re.I)) if PAT.search(x)]
        md.append(f"\n### {k} mornings before ({d}), discussion sent {a[0]:%d %b %H:%M} UTC | lowest snow level named {f['sl_min']} | ensemble {cnt}")
        for x in sents[:12]: md.append(f'- {x}')
        EX.append(dict(sid=s['sid'], days_before=k, morning=str(d), sent=a[0], sl_min=f['sl_min'], valley=f['valley'], big=f['big'], count=cnt, sentences=sents[:12]))
open(os.path.join(HERE, 'afd_extracts_missed.md'), 'w').write('\n'.join(md) + '\n')
N.jdump(dict(per_storm=rows, share_by_morning=SUMA, ordinary_mornings=BASE, ordinary_mornings_no_storm_3d=BASE3, vs_ensemble_mornings=CMP, vs_ensemble_storms=VS, missed_extracts=EX), 'results_afd.json')
