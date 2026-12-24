#!/usr/bin/env python3
"""Step 5: the stay, by camera.
 (a) storms: on which day do shot mornings fall relative to the LAST snow report morning R of the storm (0 = the morning
     whose report holds the storm's last snow; -1, -2 ... = earlier mornings inside the storm; +1, +2 = the two mornings
     after). The camera file holds every storm day and the two mornings after; +3 and later are in it only by chance.
 (b) storm-level stay rules with perfect knowledge of the storm's dates (an upper bound on what a stay rule can do):
     arrive the day before the first snow day (first full day = the day the snow starts), then leave by one of the rules.
     Run on ALL storms the camera saw (shot or not: nobody knows in advance), and on the 5 in+ ones.
 (c) the rule's own trips: shot mornings by day relative to the aimed clear day X, what leaving on X, X+1, X+2 keeps,
     and 'leave the day after the first / second shot morning' with a cap."""
import sys, collections
import crlib as L
AR, W, day = L.AR, L.W, L.day
OUT = {}
S = [s for s in L.STORMS if s['seen']]
SHOT = [s for s in S if s['yes']]
print(f'storms seen {len(S)}, with a shot morning {len(SHOT)}')

# ---------------------------------------------------------------- (a)
def offsets(storms, ref='last'):
    c = collections.Counter(); seen = collections.Counter()
    for s in storms:
        for d in s['days']:
            o = (d - s[ref]).days
            if d in L.CAM and L.CAM[d]['usable'] in ('yes', 'late'): seen[o] += 1
            if L.is_yes(d): c[o] += 1
    return c, seen
A = {}
for name, st in (('all 71 shot storms', SHOT), ('shot storms of 5 in+', [s for s in SHOT if s['tot'] >= 5]), ('shot storms under 5 in', [s for s in SHOT if s['tot'] < 5]),
                 ('shot storms 2017-2026', [s for s in SHOT if 2017 <= s['winter'] <= 2026]), ('shot storms 2009-2016', [s for s in SHOT if s['winter'] <= 2016]),
                 ('ALL storms seen (shot or not)', S)):
    c, seen = offsets(st)
    row = collections.OrderedDict()
    for o in sorted(set(c) | set(seen)):
        key = ('R%+d' % o) if o else 'R'
        row[key] = dict(shot=c[o], seen=seen[o])
    first = collections.Counter((min(s['yes']) - s['last']).days for s in st if s['yes'])
    nper = collections.Counter(len(s['yes']) for s in st if s['yes'])
    A[name] = dict(storms=len(st), shot_mornings=sum(c.values()), by_day=row,
                   grouped=dict(before_R_minus1=sum(v for o, v in c.items() if o <= -2), R_minus1=c[-1], R=c[0], R_plus1=c[1], R_plus2=c[2], later=sum(v for o, v in c.items() if o >= 3)),
                   first_shot=dict(before_R=sum(v for o, v in first.items() if o < 0), R=first[0], R_plus1=first[1], R_plus2=first[2], later=sum(v for o, v in first.items() if o >= 3)),
                   shot_mornings_per_storm={str(k): v for k, v in sorted(nper.items())})
    g = A[name]['grouped']
    print(f"{name}: {len(st)} storms, {A[name]['shot_mornings']} shot mornings | earlier in the storm {g['before_R_minus1']} | R-1 {g['R_minus1']} | R {g['R']} | R+1 {g['R_plus1']} | R+2 {g['R_plus2']} | later {g['later']} || first shot: before R {A[name]['first_shot']['before_R']}, R {A[name]['first_shot']['R']}, R+1 {A[name]['first_shot']['R_plus1']}, R+2 {A[name]['first_shot']['R_plus2']} || per storm {A[name]['shot_mornings_per_storm']}")
c, seen = offsets(S)
print('  chance a morning is a shot morning, all storms seen: ' + ' | '.join(f"{('R%+d' % o) if o else 'R'}: {c[o]}/{seen[o]}" for o in sorted(seen) if -4 <= o <= 2))
# days after R+2 that happen to be in the file
later = collections.Counter(); later_yes = collections.Counter()
for s in S:
    for k in (3, 4):
        d = s['last'] + k * day
        if d in L.CAM and L.CAM[d]['usable'] in ('yes', 'late') and L.STORM_DAY.get(d) in (None, s['sid']):
            later[k] += 1; later_yes[k] += L.is_yes(d)
OUT['a'] = dict(tables=A, days_after_R2_in_file={f'R+{k}': dict(seen=later[k], shot=later_yes[k]) for k in (3, 4)})
print('  mornings R+3 / R+4 that are in the file and belong to no later storm:', OUT['a']['days_after_R2_in_file'])

# ---------------------------------------------------------------- (b) storm-level stay rules (perfect knowledge of the storm's dates)
def stay_rule(s, rule):
    """days on site (full days) for storm s. F = first snow day = first report - 1. Returns the list of days."""
    F = s['first'] - day; R = s['last']
    if rule.startswith('R'):                       # fixed: through R + N
        n = int(rule[1:] or 0); last = R + n * day
    else:                                          # shotK|capN: leave the day after the K-th shot morning, else at R + cap
        k, cap = rule.split('|'); k = int(k[4:]); cap = int(cap[3:])
        ys = sorted(d for d in s['yes']) if s['yes'] else []
        # shot mornings anywhere from F on that are in the file (also after the storm's own window)
        ys = sorted(d for d in (F + j * day for j in range(0, (R - F).days + cap + 1)) if L.is_yes(d))
        last = ys[k - 1] if len(ys) >= k else R + cap * day
        last = min(last, R + cap * day)
    return [F + j * day for j in range((last - F).days + 1)] if last >= F else [F]
RULES = ['R-1', 'R+0', 'R+1', 'R+2', 'R+3', 'shot1|cap1', 'shot1|cap2', 'shot2|cap1', 'shot2|cap2', 'shot2|cap3']
B = {}
for name, st in (('all storms seen', S), ('storms of 5 in+', [s for s in S if s['tot'] >= 5]), ('storms of 3 in+', [s for s in S if s['tot'] >= 3]),
                 ('all storms seen, 2017-2026', [s for s in S if 2017 <= s['winter'] <= 2026]), ('all storms seen, 2009-2016', [s for s in S if s['winter'] <= 2016])):
    B[name] = {}
    print(f'-- stay rules, {name} ({len(st)} storms, {sum(bool(s["yes"]) for s in st)} with a shot morning, {sum(len(s["yes"]) for s in st)} shot mornings inside the storm windows)')
    for rule in RULES:
        days = shots = hit = miss = 0
        for s in st:
            ds = stay_rule(s, rule)
            days += len(ds); y = [d for d in ds if L.is_yes(d)]; shots += len(y); hit += bool(y); miss += sum(1 for d in ds if L.lab(d) is None)
        B[name][rule] = dict(days=days, days_per_storm=round(days / len(st), 1), shot_mornings=shots, storms_with_a_shot=hit, per_day=round(shots / days, 3), per_100_days=round(100 * shots / days, 1), days_not_in_file=miss)
        r = B[name][rule]
        lab = {'R-1': 'leave the morning before the last snow report', 'R+0': 'through the last snow report morning R', 'R+1': 'through R+1', 'R+2': 'through R+2', 'R+3': 'through R+3'}.get(rule) or \
              f"leave the day after shot morning {rule[4]}, else stay through R+{rule[-1]}"
        print(f"   {lab:58} days {r['days']:4} ({r['days_per_storm']}/storm) | shot mornings {r['shot_mornings']:3} | storms with a shot {r['storms_with_a_shot']:3} | shot mornings per 100 days {r['per_100_days']:5} | days not in the file {r['days_not_in_file']}")
OUT['b'] = B
OUT['b_missing_R3'] = sorted({str(s['last'] + 3 * day) for s in S if L.lab(s['last'] + 3 * day) is None})

# ---------------------------------------------------------------- (c) the rule's own trips, relative to the aimed clear day X
L.setup()
CELLS = [(5.0, 0.9), (5.0, 0.6), (3.0, 0.9), (3.0, 0.7), (3.0, 0.6), (2.0, 0.5)]
Cc = {}
for need, sh in CELLS:
    for g, srcs in (('big', L.BIG), ('r5', ('reforecast',))):
        tr, _ = L.run_cell(srcs, sh, (3, 8), need)
        if g == 'r5': tr = [t for t in tr if L.first_day(t) >= L.D(2007, 1, 1)]
        by = collections.OrderedDict((o, dict(shot=0, seen=0, missing=0)) for o in range(-4, 6))
        first = collections.Counter(); only = collections.Counter()
        keep = {k: dict(trips_with_a_shot=0, shot_mornings=0, days=0, missing=0, missing_list=[]) for k in ('X-1', 'X', 'X+1', 'X+2', 'X+3', 'shot1|X+1', 'shot1|X+2', 'shot2|X+1', 'shot2|X+2', 'shot1|X+4')}
        for t in tr:
            f = L.first_day(t); X = t['X']
            for o in by:
                d = X + o * day
                if d < f: continue
                x = L.lab(d)
                if x is None: by[o]['missing'] += 1
                elif x != 'nopic': by[o]['seen'] += 1
                by[o]['shot'] += x == 'yes'
            ys_all = [d for d in (f + j * day for j in range((X - f).days + 5)) if L.is_yes(d)]
            if ys_all: first[(ys_all[0] - X).days] += 1
            for k in keep:
                if '|' in k:
                    n = int(k[4]); cap = X + int(k.split('X+')[1]) * day
                    last = min(ys_all[n - 1], cap) if len(ys_all) >= n else cap
                else:
                    last = X + int(k[1:] or 0) * day
                ds = [f + j * day for j in range((last - f).days + 1)] if last >= f else []
                y = [d for d in ds if L.is_yes(d)]
                keep[k]['trips_with_a_shot'] += bool(y); keep[k]['shot_mornings'] += len(y); keep[k]['days'] += len(ds); keep[k]['missing'] += sum(1 for d in ds if L.lab(d) is None)
                keep[k]['missing_list'] += [str(d) for d in ds if L.lab(d) is None]
        for k in keep: keep[k]['per_100_days'] = round(100 * keep[k]['shot_mornings'] / keep[k]['days'], 1) if keep[k]['days'] else None
        Cc[f'{need:g} in | {sh:g} | {g}'] = dict(trips=len(tr), by_day_vs_X={('X%+d' % o) if o else 'X': v for o, v in by.items()}, first_shot_vs_X={('X%+d' % o) if o else 'X': v for o, v in sorted(first.items())}, leave=keep)
        print(f"-- trips {need:g} in at {sh:g}, {g}: {len(tr)} trips")
        print('   shot mornings by day (shot / seen / not in the file): ' + ' | '.join(f"{('X%+d' % o) if o else 'X'}: {v['shot']}/{v['seen']}/{v['missing']}" for o, v in by.items()))
        print('   first shot morning of the trip: ' + ', '.join(f"{k}: {v}" for k, v in Cc[f'{need:g} in | {sh:g} | {g}']['first_shot_vs_X'].items()))
        for k, v in keep.items():
            print(f"   stay through {k:10}: trips with a shot {v['trips_with_a_shot']:2} | shot mornings {v['shot_mornings']:2} | days {v['days']:3} | per 100 days {v['per_100_days']} | days not in the file {v['missing']}")
OUT['c'] = Cc
L.jdump(OUT, 'results_stay.json')
