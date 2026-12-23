from an import *
from an3 import smax, latest_arrival, drivable_dry
import an4
m = lambda d: d.strftime('%d %b %y') if d else '-'
s = lambda d: d.strftime('%d %b') if d else '-'
print('GO morning | lead | first day | clear prize day | storm start | wet days | spare GO | 1st ready (gaps): spare | ready unbroken: spare | outcome | rain-only day after GO | arrive day (first day - 1): snow in that morning\'s report / by next morning, in')
for r in sorted(ROWS['big'], key=lambda r: r['X']):
    X = r['X']; A = r['A as finding']
    dr = latest_arrival(r, 'i', an4.drivable_rain, 1); dd = latest_arrival(r, 'i', drivable_dry, 1)
    print(f"{m(r['i'])} | {r['L']} | {s(X)} | {s(r['P'])} | {s(A)} | {(X - A).days} | {spare(A, r['i']):+d} | {s(r['rd_gap'])}: {spare(A, r['rd_gap']):+d} | {s(r['rd_unb'])}: {spare(A, r['rd_unb']):+d} | {r['o']} | {s(dr) if dr and not dd else ('dry day' if dd else '-')} | {f(smax(X - day))} / {f(smax(X))}")
