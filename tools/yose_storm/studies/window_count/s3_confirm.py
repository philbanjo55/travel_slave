#!/usr/bin/env python3
"""Idea 3 read-out (from results_trips.json, no computing): for each confirmed variant, which of the single-morning
rule's trips it keeps and which it loses. A lost trip is a 'too late' case: under the travel rule the next morning has
the snow starting tomorrow, so there is no later morning to fly on."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(H + '/results_trips.json'))
def trips(n, g): return {f['decided']: f for f in D[n][g]['trips']}
out = {}; L = ['| Confirmation | Against | Big: kept (prizes) | Big: lost = too late (prizes / not) | Big: added (prizes) | 5-set: kept (prizes) | 5-set: lost (prizes / not) | 5-set: added (prizes) |', '|---|---|---|---|---|---|---|---|']
NAME = dict(twice='said on two mornings running', twice_y6='today at the bar, yesterday at 6 in 10', pool='two runs pooled', twice_or9='9 in 10 today, or said twice', pool_or9='9 in 10 today, or pooled')
for w in ('stored', 'pm1', 'any39'):
    for sh in (9, 8, 7, 6):
        for fam in ('twice', 'twice_y6', 'pool', 'twice_or9', 'pool_or9'):
            n = f'{fam}:{w}|{sh}'
            if n not in D: continue
            base = f'win:{w}|{sh}'; cells = []; out[n] = {}
            for g in ('big', 'R5'):
                a, b = trips(base, g), trips(n, g)
                kept = [d for d in a if d in b]; lost = [d for d in a if d not in b]; new = [d for d in b if d not in a]
                kp = sum(a[d]['out'] == 'prize' for d in kept); lp = sum(a[d]['out'] == 'prize' for d in lost); np_ = sum(b[d]['out'] == 'prize' for d in new)
                out[n][g] = dict(base=len(a), base_prize=sum(f['out'] == 'prize' for f in a.values()), kept=len(kept), kept_prize=kp, lost=lost, lost_prize=lp, added=new, added_prize=np_)
                cells += [f'{len(kept)} ({kp})', f'{len(lost)} ({lp} / {len(lost) - lp})', f'{len(new)} ({np_})']
            wl = dict(stored='stored window', pm1='day before to day after', any39='any day 3-9')[w]
            L.append(f"| {NAME[fam]}, {wl}, {sh} in 10 | the same window and share on one morning ({out[n]['big']['base']} trips / {out[n]['big']['base_prize']} prizes; 5-set {out[n]['R5']['base']} / {out[n]['R5']['base_prize']}) | " + ' | '.join(cells) + ' |')
json.dump(out, open(H + '/results_confirm.json', 'w'), indent=1)
os.makedirs(H + '/frag', exist_ok=True); open(H + '/frag/confirm.md', 'w').write('\n'.join(L) + '\n')
print('\n'.join(L))
