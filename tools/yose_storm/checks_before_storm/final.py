import lib, ab, collections, sys, random, statistics as st
from lib import *
R = runs()
SH = (0.9, 0.8, 0.7, 0.6, 0.5); WIN = ((2,7),(3,8),(4,9))

def extend(t, cap=3):
    """stay past X+1 while snow has come since arrival but no clear day has followed it yet (at most `cap` more days),
    then that clear day and the next. Returns (outcome, nights)."""
    i, A, L = t.i, t.A, t.L
    def seen(end):       # a clear day after a snow day, among days A+1..end
        snow = False
        for k in range(A + 1, end + 1):
            if snow and C.clear(i + k * day): return k
            if wet_t(i + k * day): snow = True
        return None if snow else 'nosnow'
    end = L + 1; s = seen(end)
    if s is None:
        for e in range(L + 2, L + 2 + cap):
            end = e
            if C.clear(i + e * day): end = e + 1; break
    o = ab.outcome(i + (A + 1) * day, end - A)
    return o, end - A

def row(tr, W):
    d = tally(tr, W)
    ex = [extend(t) for t in tr]
    d['prize_in_ext'] = sum(1 for t, (o, n) in zip(tr, ex) if t.inb and o == 'prize')
    d['nights_ext'] = sum(n for o, n in ex) / len(tr) if tr else 0
    d['L'] = st.mean(t.L for t in tr) if tr else 0
    return d

ALL = {}
def get(g, srcs, pol, sh, win, m=1, thr=0.5):
    k = (g, pol, sh, win, m, thr)
    if k not in ALL: ALL[k] = [t for s in srcs for t in simulate(R[s], rule(sh, win), pol, thr=thr, margin=m)]
    return ALL[k]

for g, srcs in GROUPS:
    W = winters(srcs)
    free = [t for s in srcs for t in simulate(R[s], rule(0.9, (2, 7)), 'free')]
    print(f'\n================ {g}: {W:.1f} winters. Rule A with no travel limit (arrive the day before the clear day): {len(free)} trips, strict prize {sum(t.out=="prize" for t in free)}, nothing {sum(t.out=="nothing" for t in free)}, 2 nights')
    for pol, m, title in (('now', 1, 'TRAVEL THE DAY AFTER GO (GO only counts if the forecast has tomorrow dry and the storm starting later)'),
                          ('last', 1, 'WAIT FOR THE LAST MORNING: GO counts only when the forecast storm starts the day after tomorrow'),
                          ('hold', 1, 'COMMIT AT FIRST GO, travel on the last forecast-dry day before the storm as forecast that morning')):
        print(f'--- {title}')
        print('  GO at     window | trips  /winter | in before snow | strict prize among those (+stay up to 3 more days) | nothing | part / snow-no-view / day-off | not in: wet travel day | nights (with extension) | prizes-in /winter | GOs that lengthened a stay | prize/in when the day before travel was dry too | nights per prize')
        for sh in SH:
            for win in WIN:
                tr = get(g, srcs, pol, sh, win, m); d = row(tr, W)
                lab = f'{int(sh*10)} in 10' + (f' ({int(math.ceil(sh*5-1e-9))} of 5)' if g != 'big' else '')
                print(f'  {lab:16} {win[0]}-{win[1]} | {d["trips"]:3}  {d["per_w"]:.2f} | {d["inb"]:3} | {d["prize_in"]:3} ({d["prize_in_ext"]:3}) | {d["nothing"]:2} | {d["part"]} / {d["noview"]} / {d["dayoff"]} | {d["trips"]-d["inb"]} | {d["nights"]:.1f} ({d["nights_ext"]:.1f}) | {d["prize_in"]/W:.2f} | {d["merged"]} | {d["strict_prize"]}/{d["strict_in"]} | {d["nights_tot"]/max(1,d["prize_in"]):.1f}')

# ---------------------------------------------------------------- honesty: winter-block bootstrap + leave one winter out
import math
def per_winter(tr):
    d = collections.defaultdict(lambda: [0, 0, 0, 0])      # trips, prize-in, nothing, nights
    for t in tr:
        x = d[t.wy]; x[0] += 1; x[1] += (t.inb and t.out == 'prize'); x[2] += t.out == 'nothing'; x[3] += t.nights
    return d
print('\n================ winter-block bootstrap vs rule A under the same travel limit (9 in 10, 2-7, travel the day after GO); 5000 resamples of whole winters')
for g, srcs in GROUPS:
    Wy = sorted({C.wyear(i) for s in srcs for i in R[s].inits})
    a = per_winter(get(g, srcs, 'now', 0.9, (2, 7)))
    print(f'  {g}: {len(Wy)} winter labels {Wy[0]}-{Wy[-1]}')
    for pol, sh, win in (('now', 0.9, (3, 8)), ('now', 0.8, (3, 8)), ('now', 0.7, (3, 8)), ('now', 0.6, (3, 8)), ('now', 0.6, (2, 7)), ('now', 0.5, (3, 8)), ('last', 0.6, (3, 8)), ('hold', 0.6, (3, 8)), ('hold', 0.8, (3, 8))):
        b = per_winter(get(g, srcs, pol, sh, win)); rng = random.Random(11)
        dp = []; df = []; ra = []; rb = []
        for _ in range(5000):
            s = [rng.choice(Wy) for _ in Wy]
            pa = sum(a[w][1] for w in s); pb = sum(b[w][1] for w in s); na = sum(a[w][0] for w in s); nb = sum(b[w][0] for w in s)
            dp.append((pb - pa) / len(Wy)); df.append(((nb - pb) - (na - pa)) / len(Wy))
            if na: ra.append(pa / na)
            if nb: rb.append(pb / nb)
        dp.sort(); df.sort(); rb.sort()
        q = lambda v, p: v[int(p * (len(v) - 1))]
        print(f'    {pol:4} {int(sh*10)} in 10 {win[0]}-{win[1]}: prizes-in a winter {sum(x[1] for x in b.values())/len(Wy):.2f} vs A {sum(x[1] for x in a.values())/len(Wy):.2f}; extra {st.mean(dp):+.2f} (90% {q(dp,.05):+.2f} to {q(dp,.95):+.2f}), P(more) {sum(x>1e-9 for x in dp)/len(dp):.2f} | extra non-prize trips a winter {st.mean(df):+.2f} (90% {q(df,.05):+.2f} to {q(df,.95):+.2f}) | prize share of trips {sum(x[1] for x in b.values())}/{sum(x[0] for x in b.values())}, 90% {q(rb,.05):.2f}-{q(rb,.95):.2f}')

print('\n================ leave one winter out: pick the rule (15 rules, travel the day after GO) on the other winters, grade on the winter left out')
for g, srcs in GROUPS:
    Wy = sorted({C.wyear(i) for s in srcs for i in R[s].inits})
    pw = {(sh, win): per_winter(get(g, srcs, 'now', sh, win)) for sh in SH for win in WIN}
    for lam in (0.5, 1.0, 2.0):
        tot = [0, 0, 0, 0]; picks = collections.Counter()
        for w in Wy:
            def sc(k): return sum(pw[k][x][1] - lam * (pw[k][x][0] - pw[k][x][1]) for x in Wy if x != w)
            best = max(pw, key=lambda k: (sc(k), k[0], -k[1][0]))
            picks[best] += 1
            for j in range(4): tot[j] += pw[best][w][j]
        a = pw[(0.9, (2, 7))]; ta = [sum(a[w][j] for w in Wy) for j in range(4)]
        print(f'  {g}, a failed trip costs {lam} prize: held-out {tot[0]} trips, {tot[1]} prizes-in, {tot[2]} nothing, {tot[3]/max(1,tot[0]):.1f} nights | rule A: {ta[0]} trips, {ta[1]} prizes-in | picked: ' + ', '.join(f'{int(k[0]*10)} in 10 {k[1][0]}-{k[1][1]} x{n}' for k, n in picks.most_common(3)))

# ---------------------------------------------------------------- sensitivity: how the forecast storm start is read
print('\n================ sensitivity: a forecast snow day = 3 in 10 versions (not 5 in 10); travel the day after GO')
for g, srcs in GROUPS:
    W = winters(srcs)
    for sh, win in ((0.9, (2, 7)), (0.8, (3, 8)), (0.6, (3, 8)), (0.5, (3, 8))):
        d = row(get(g, srcs, 'now', sh, win, 1, 0.3), W); d5 = row(get(g, srcs, 'now', sh, win), W)
        print(f'  {g} {int(sh*10)} in 10 {win[0]}-{win[1]}: trips {d["trips"]} (was {d5["trips"]}), in before {d["inb"]} ({d5["inb"]}), prize among those {d["prize_in"]} ({d5["prize_in"]}), nothing {d["nothing"]} ({d5["nothing"]}), nights {d["nights"]:.1f}')
# forecast vs truth storm start on the booked trips
print('\n================ forecast storm start vs truth (trips of 6 in 10, 3-8, travel the day after GO): truth start minus forecast start, days')
for g, srcs in GROUPS:
    tr = get(g, srcs, 'now', 0.6, (3, 8))
    c = collections.Counter(max(-3, min(3, t.st - t.sf)) for t in tr if t.st is not None)
    print(f'  {g}:', sorted(c.items()), '| lead days when booked:', sorted(collections.Counter(t.L for t in tr).items()), '| spare dry days after arrival (truth start - 2):', sorted(collections.Counter(max(-1, t.st - 2) for t in tr if t.st is not None).items()))
