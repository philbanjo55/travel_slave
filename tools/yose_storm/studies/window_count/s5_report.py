#!/usr/bin/env python3
"""Builds the tables of RESULTS.md from the JSON results (no computing here).  python3 s5_report.py"""
import json, os, collections
H = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(H + '/results_variants.json')); V = R['variants']; PD = R['prize_days']
D = json.load(open(H + '/results_trips.json')); G = json.load(open(H + '/results_diag.json'))
os.makedirs(H + '/frag', exist_ok=True)
LAB = dict(exact='that day only', stored='that day or the day after (stored rule)', pm1='day before to day after', plus2='that day and two after',
           wide4='day before to two after', any38='any day 3-8 ahead', any39='any day 3-9 ahead', any38m='any day 3-8, aimed at the likeliest day (added after)',
           any39m='any day 3-9, aimed at the likeliest day (added after)')
def label(name):
    fam, rest = name.split(':'); parts = rest.split('|'); w = parts[0]; sh = parts[-1]
    s = LAB[w]
    if fam == 'bar': s += f', {parts[1][0]} in bar'
    if fam == 'twice': s += ', said on two mornings running'
    if fam == 'twice_y6': s += ', yesterday at 6 in 10'
    if fam == 'pool': s += ', two runs pooled'
    if fam == 'twice_or9': s += ', 9 in 10 today OR said twice at the lower bar'
    if fam == 'pool_or9': s += ', 9 in 10 today OR two runs pooled at the lower bar'
    return f'{s}, {sh} in 10'
HEAD = '| Variant | Trips | Prize on paper | Park open | Wasted (nothing) | In first | Prize mornings caught | Days on site | Days per prize | New storms vs A0 | A0 trips lost | 2017-21 prize/trips | 2022-26 prize/trips | 5-version set: trips / prize / nothing | Note |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|'
def row(name, bold=False):
    v = V[name]; b = v['big']; r = v['R5']; h1, h2 = v['h1'], v['h2']
    note = []
    if b['trips'] < 10: note.append('under 10 trips')
    if b['ungraded']: note.append(f"{len(b['ungraded'])} ungraded (big)")
    if r['ungraded']: note.append(f"{len(r['ungraded'])} ungraded (5-set)")
    lab = label(name)
    if name == 'win:stored|9': lab = '**A0** = ' + lab
    if name == 'win:stored|6': lab = '**B** = ' + lab
    return (f"| {lab} | {b['trips']} | {b['prize']} | {b['open']} | {b['wasted']} ({b['nothing']}) | {b['in_first']} | {b['caught']} of {b['of']} | {b['days']} | {b['days_per_prize'] or '-'} | "
            f"{b['new_vs_a0']} | {b['a0_lost']} | {h1['prize']}/{h1['trips']} | {h2['prize']}/{h2['trips']} | {r['trips']} / {r['prize']} / {r['nothing']} | {'; '.join(note)} |")
def table(names): return HEAD + '\n' + '\n'.join(row(n) for n in names) + '\n'
names = list(V)
fam = lambda n: n.split(':')[0]
win = lambda n: n.split(':')[1].split('|')[0]
open(H + '/frag/summary.md', 'w').write(table(['win:stored|9', 'win:stored|6', 'win:exact|9', 'win:pm1|9', 'win:wide4|9', 'win:any39|9', 'win:any39m|9',
    'win:stored|8', 'win:wide4|8', 'win:any39m|8', 'win:stored|7', 'win:wide4|7', 'win:any39m|7', 'win:wide4|6', 'win:any39m|6',
    'bar:stored|4in|9', 'bar:stored|3in|9', 'bar:wide4|3in|9', 'bar:any39m|4in|9', 'bar:any39m|3in|9', 'bar:any39m|4in|8', 'bar:any39m|3in|8',
    'twice:stored|9', 'twice_y6:stored|9', 'pool:stored|9', 'twice_or9:stored|8', 'twice_or9:stored|6', 'pool_or9:stored|6', 'twice_or9:any39|6', 'pool_or9:any39|6']))
open(H + '/frag/idea1.md', 'w').write(table([n for n in names if fam(n) == 'win']))
open(H + '/frag/idea2.md', 'w').write(table([n for n in names if fam(n) == 'bar']))
open(H + '/frag/idea3.md', 'w').write(table([n for n in names if fam(n) in ('twice', 'twice_y6', 'pool', 'twice_or9', 'pool_or9')]))

# where the prize fell against the aimed clear day
L = ['| Variant | Big: prize on the day before or earlier / on the aimed day / the day after / later | Big: prize only in the 3 extra days | 5-set: earlier / aimed / day after / later | 5-set: only in the extra days |', '|---|---|---|---|---|']
def offs(d):
    o = {int(k): v for k, v in d.items()}
    return f"{sum(v for k, v in o.items() if k < 0)} / {o.get(0, 0)} / {o.get(1, 0)} / {sum(v for k, v in o.items() if k > 1)}"
for n in ['win:stored|9', 'win:stored|6', 'win:pm1|9', 'win:pm1|6', 'win:wide4|9', 'win:wide4|6', 'win:any39|6', 'win:any39m|9', 'win:any39m|6', 'bar:wide4|3in|9', 'bar:any39m|3in|9', 'bar:any39m|3in|8']:
    b, r = V[n]['big'], V[n]['R5']
    L.append(f"| {label(n)} | {offs(b['prize_vs_aimed'])} | {b['prize_only_in_extra_days']} | {offs(r['prize_vs_aimed'])} | {r['prize_only_in_extra_days']} |")
open(H + '/frag/offsets.md', 'w').write('\n'.join(L) + '\n')

# every morning any variant flew on that A0 did not (big sets)
diag = {(m['src'], m['decided']): m for m in G['mornings']}
pool = collections.OrderedDict(); who = collections.defaultdict(set)
for n in names:
    for f in D[n]['big']['trips']:
        if f['a0_same_morning']: continue
        k = (f['src'], f['decided']); who[k].add(n); pool.setdefault(k, f)
L = ['| Decided | Fly | On site (typical) | What happened | Park | A0 / B that morning | Stored count | Any day 3-9 | Stored at 3 in | Yesterday (stored) | Flown by |', '|---|---|---|---|---|---|---|---|---|---|---|']
def fams(k):
    c = collections.Counter()
    for n in who[k]:
        f = fam(n); sh = n.split('|')[-1]
        c[('window' if f == 'win' else 'bar' if f == 'bar' else 'two runs') + ' ' + sh] += 1
    w9 = sum(v for kk, v in c.items() if kk.startswith('window 9')); 
    return f"{len(who[k])} of {len(names)} variants" + ('; none of the 5 in windows at 9 in 10' if not w9 else f'; {w9} of the 5 in windows at 9 in 10')
for k in sorted(pool, key=lambda k: k[1]):
    f = pool[k]; m = diag.get(k, {})
    what = f['out'] + (f" {', '.join(d[5:] for d in f['prize_days'])}" if f['prize_days'] else '')
    park = ('closed on %d of his days' % f['park_closed_days'] + ('; prize day open' if f['prize_with_park_open'] else '; prize not reachable' if f['prize_days'] else '')) if f['park_closed_days'] else 'open'
    lvl = f['a0_level_that_morning'].replace('no call: stored count under 6 in 10 on every workable day', 'no call (under 6 in 10)')
    if f['a0_same_storm']: lvl += f"; A0 flew this storm on the call of {f['a0_same_storm'][0]}"
    L.append(f"| {f['decided']} | {f['fly']} | {f['stay_from']} to {f['stay_to']} ({f['days_on_site']} d) | {what} | {park} | {lvl} | {m.get('counts', {}).get('stored', '-')} | {m.get('counts', {}).get('any39', '-')} | {m.get('stored_3in', '-')} | {m.get('yesterday') or '-'} | {fams(k)} |")
open(H + '/frag/newtrips_all.md', 'w').write('\n'.join(L) + '\n')

def trips_of(n, g='big', only_new=True):
    L = ['| Decided | Count | Fly | Aimed clear day | On site | What happened | Prize vs aimed day | Park | A0 / B that morning (stored count) |', '|---|---|---|---|---|---|---|---|---|']
    for f in D[n][g]['trips']:
        if only_new and f['a0_same_morning']: continue
        what = f['out'] + (f" {', '.join(d[5:] for d in f['prize_days'])}" if f['prize_days'] else '')
        park = (f"closed {f['park_closed_days']} d" + ('' if f['prize_with_park_open'] or not f['prize_days'] else ', prize not reachable')) if f['park_closed_days'] else 'open'
        lvl = f['a0_level_that_morning'].replace('no call: stored count under 6 in 10 on every workable day', 'no call') + f" ({(f['stored_best_workable'] or '-').replace(' for the day ', ', day ').replace(' ahead', '')})"
        if f['a0_same_storm']: lvl += f"; same storm as A0's call of {f['a0_same_storm'][0]}"
        off = '-' if f['prize_vs_aimed'] is None else ('on it' if f['prize_vs_aimed'] == 0 else f"{f['prize_vs_aimed']:+d} d") + ('' if f['in_planned_stay'] else ' (extra days)')
        L.append(f"| {f['decided']} | {f['count']} | {f['fly']} | {f['aimed_clear_day']} | {f['stay_from']} to {f['stay_to']} ({f['days_on_site']} d) | {what} | {off} | {park} | {lvl} |")
    return '\n'.join(L) + '\n'
for n, fn in (('win:any39m|7', 'new_any39m_7'), ('bar:any39m|4in|8', 'new_any39m_4in_8'), ('bar:any39m|3in|9', 'new_any39m_3in_9'), ('win:wide4|6', 'new_wide4_6'), ('bar:wide4|3in|9', 'new_wide4_3in_9')):  # lists shown in RESULTS.md
    open(H + f'/frag/{fn}.md', 'w').write(trips_of(n))
print('fragments written; variants:', len(names))

# ---- RESULTS.md = RESULTS.tmpl.md with the @@frag/x.md@@ lines replaced by the tables
tmpl = H + '/RESULTS.tmpl.md'
if os.path.exists(tmpl):
    out = []
    for line in open(tmpl):
        s = line.strip()
        if s.startswith('@@') and s.endswith('@@'): out.append(open(H + '/' + s[2:-2]).read())
        else: out.append(line)
    open(H + '/RESULTS.md', 'w').write(''.join(out)); print('RESULTS.md written')
