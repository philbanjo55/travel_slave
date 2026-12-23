#!/usr/bin/env python3
"""Rule-of-thumb sweep on storms_all.json (made by storms_table.py).  python3 rules.py"""
import json, os
S = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'storms_all.json')))
# the storm that set each snow closure off (first storm of the closure window)
SNOW_CLOSED = {'2011-03-18': 'de facto', '2019-02-02': 'de facto', '2023-02-22': 'formal', '2024-03-03': 'formal', '2026-02-16': 'formal'}
ALREADY_SHUT = {'2021-01-25', '2021-01-27', '2023-03-05', '2023-03-10', '2024-03-01'}   # fell while the park was already closed: not scored
FLOOD = {'2017-01-07', '2018-04-06'}
rows = [s for s in S if s['first'] not in ALREADY_SHUT]
print(len(rows), 'storms scored; snow closures', len(SNOW_CLOSED), '(formal 3, de facto 2)')
def sweep(key, vals):
    for t in vals:
        hit = [s['first'] for s in rows if s['first'] in SNOW_CLOSED and s[key] >= t]
        fa = [s['first'] for s in rows if s['first'] not in SNOW_CLOSED and s[key] >= t]
        print(f'  {key} >= {t:>4}: hits {len(hit)}/5 {sorted(x[:7] for x in hit)} | false alarms {len(fa)} {sorted(x[:7] for x in fa)}')
sweep('snow', (20, 24, 28, 30, 35)); sweep('max1', (10, 13, 14, 15, 20)); sweep('max2', (16, 18, 20, 21, 23)); sweep('max3', (20, 24, 25, 26, 28, 30))
print('combined: 3-day >= 24 in OR storm total >= 30 in')
hit = [s['first'] for s in rows if s['first'] in SNOW_CLOSED and (s['max3'] >= 24 or s['snow'] >= 30)]
fa = [s['first'] for s in rows if s['first'] not in SNOW_CLOSED and (s['max3'] >= 24 or s['snow'] >= 30)]
print('  hits', hit, '| false alarms', fa)
# by era
for a, b in (('2010-07', '2018-07'), ('2018-07', '2027-01')):
    big = [s for s in rows if a <= s['first'] < b and s['max3'] >= 20]
    print(f'storms with 20 in+ in 3 days, {a}..{b}:', [(s['first'], round(s['max3'], 1), SNOW_CLOSED.get(s['first'], 'open')) for s in big])
# rain: precip does not separate flood closures
big = sorted((s for s in rows if s['prcp'] >= 6), key=lambda s: -s['prcp'])
print('rain/precip 6 in+ storms:', [(s['first'], round(s['prcp'], 1), 'FLOOD CLOSURE' if s['first'] in FLOOD else SNOW_CLOSED.get(s['first'], 'open')) for s in big])
print('flood closures precip:', [(s['first'], round(s['prcp'], 1)) for s in S if s['first'] in FLOOD])
