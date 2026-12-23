#!/usr/bin/env python3
"""First cut (Phil, 23 Dec: "we have to def arrive a day before the storm"): when GO / get-ready first shows, how many
days are left to be in the valley before the snow starts?   python3 before_storm.py
Storm start = the first of the unbroken wet days right before the trip's first clear day (next morning's report has
snow, or the day was wet 9 AM-4 PM). spare = days from the alert morning to the last dry day (0 = travel the same day)."""
import sys, collections
sys.argv = ['x', 'x']
import ab, chase as C
day = C.day
RR = {r.src: r for r in ab.runs()}
L_R = dict(ab.BASE, share=0.6)
def wet(d):
    s = C.snow(d + day); e = C.ERA.get(d)
    return (s or 0) > 0.1 or (e is not None and e[3] > C.DRY_TRUTH)
def nwet(X):
    k = 1
    while k < 12 and wet(X - k * day): k += 1
    return k - 1
def first_ready(run, i, X):
    best = None
    for back in range(1, 9):
        j = i - back * day
        if j not in run.M: continue
        for n in range(2, 8):
            if abs((j + n * day - X).days) <= 1 and ab.fires(run, j, n, L_R) is not None: best = j
    return best
def show(name, v):
    c = collections.Counter(v)
    print(f'  {name}: storm already on {sum(n for k, n in c.items() if k < 0)} | same day {c[0]} | 1 day {c[1]} | 2 days {c[2]} | 3+ days {sum(n for k, n in c.items() if k >= 3)}')
for grp, srcs in (('big forecasts', ab.BIG), ('5-version', ('reforecast',))):
    go = []; rd = []; prize = []
    for s in srcs:
        run = RR[s]
        for (X, L, o, i) in ab.sim(run, dict(ab.BASE, win=(2, 7))):
            S = X - nwet(X) * day; go.append(((S - day) - i).days)
            j = first_ready(run, i, X) or i; rd.append(((S - day) - j).days); prize.append(o == 'prize')
    print(grp, len(go), 'GO trips, strict prize', sum(prize))
    show('days spare when GO first shows       ', go)
    show('days spare when get-ready first shows', rd)
    for lab, v in (('GO', go), ('get-ready', rd)):
        ok = [p for x, p in zip(v, prize) if x >= 1]
        print(f'    could arrive before the storm leaving the day after {lab}: {len(ok)} of {len(v)} trips, strict prize {sum(ok)}')
