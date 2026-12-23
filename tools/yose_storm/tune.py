#!/usr/bin/env python3
"""Tune the storm-watch rule on the train winters (odd), then grade the chosen rule on the test winters (even).
  [TRIP=2] python3 tune.py <source> [--json out.json]
Rule family, per days ahead L (the trip's first full day is L days after the morning the forecast is read):
  share   share of versions that must call a payoff day on the trip's days
  need    inches of snow a version must give in two reports to count (3 = the prize itself, 5 = with margin)
  twice   True = yesterday's forecast must have said the same for the same days
A rule is kept for a lead if, on the train winters, it fires at least `MIN_EP` separate times a winter on average;
the kept rule with the best share right is then graded once on the test winters."""
import sys, os, json, collections
argv = sys.argv[:]
import chase as C
day = C.day; TRIP = C.TRIP
MIN_EP = float(os.environ.get('MIN_EP', '0.8'))

def frac(M, n, scale, need, trip=TRIP):
    k = tot = 0
    for mem in M.values():
        hit = False; ok = True
        for j in range(n, n + trip):
            a, b, d = mem.snow.get(j), mem.snow.get(j - 1), mem.dry.get(j)
            if a is None or d is None or (b is None and j > 1): ok = False; break
            hit = hit or ((a + (b or 0.0)) * scale >= need and d)
        if not ok: continue
        tot += 1; k += hit
    return (k / tot, tot) if tot else None

def fires(B, i, L, scale, nver, share, need, twice):
    r = frac(B[i], L, scale, need)
    if r is None or r[1] < nver * 0.8 or r[0] + 1e-9 < share: return False
    if twice:
        j = i - day
        if j not in B: return False
        r = frac(B[j], L + 1, scale, need)
        if r is None or r[1] < nver * 0.8 or r[0] + 1e-9 < share - 0.1: return False
    return True

def grade(B, inits, L, scale, nver, share, need, twice, eps):
    al = right = ep = epr = small = 0; prev = None
    for i in inits:
        if not fires(B, i, L, scale, nver, share, need, twice): continue
        X = i + L * day
        t = C.any_in(C.payoff, X, TRIP)
        if t is None: continue
        al += 1; right += t
        if not t:
            s = [C.s48(X + k * day) for k in range(-1, TRIP + 1)]; s = [x for x in s if x is not None]
            near = any(C.payoff(X + k * day) for k in (-1, TRIP))
            small += near or (max(s) if s else 0) >= 1
        if prev is None or (i - prev).days > 2: ep += 1; epr += t
        prev = i
    caught = tot = 0
    for e in eps:
        i = e[0] - L * day
        if i not in B: continue
        tot += 1
        for n0 in range(max(1, L - TRIP + 1), L + 1):
            j = e[0] - L * day
            if n0 == L and fires(B, j, L, scale, nver, share, need, twice): caught += 1; break
            if n0 != L:
                r = frac(B[j], n0, scale, need)
                if r is not None and r[1] >= nver * 0.8 and r[0] + 1e-9 >= share: caught += 1; break
    return dict(alerts=al, right=right, part=small, eps=ep, eps_right=epr, caught=caught, of=tot)

def episodes(inits):
    days = sorted({i + k * day for i in inits for k in range(1, 9)})
    eps = []
    for d in (d for d in days if C.payoff(d)):
        if eps and (d - eps[-1][-1]).days <= 2: eps[-1].append(d)
        else: eps.append([d])
    return eps

def main():
    src = argv[1]; arg = dict(zip(argv[2::2], argv[3::2]))
    B = C.build(C.load_fc(src))
    allin = sorted(i for i in B if i.month in (11, 12, 1, 2, 3))
    tr = [i for i in allin if C.wyear(i) % 2 == 1]; te = [i for i in allin if C.wyear(i) % 2 == 0]
    scale = C.fit_scale(B, tr)[0]
    nver = collections.Counter(len(B[i]) for i in allin).most_common(1)[0][0]
    Wtr, Wte = len({C.wyear(i) for i in tr}), len({C.wyear(i) for i in te})
    etr, ete, eall = episodes(tr), episodes(te), episodes(allin)
    shares = [0.6, 0.8, 1.0] if nver <= 6 else [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    fam = [(s, n, t) for s in shares for n in (C.MIN_IN, 5.0) for t in (False, True)]
    print(f'{src}: versions {nver}, scale {scale} (train), train winters {Wtr}, test winters {Wte}, trip {TRIP} days; payoff episodes train {len(etr)}, test {len(ete)}')
    out = dict(source=src, versions=nver, scale=scale, trip=TRIP, leads={})
    print('days ahead | rule picked on train (share, need in, twice) | train: alerts a winter, right % | TEST: separate alerts, a winter, right %, right or part %, episodes flagged % | all winters right %')
    for L in range(1, 8):
        best = None; table = []
        for s, n, t in fam:
            g = grade(B, tr, L, scale, nver, s, n, t, etr)
            table.append(dict(share=s, need=n, twice=t, train=g))
            if g['eps'] / Wtr < MIN_EP or g['alerts'] < 8: continue
            p = g['right'] / g['alerts']
            if best is None or p > best[0] + 1e-9: best = (p, s, n, t, g)
        if best is None: print(f' {L}d | no rule fires often enough'); continue
        p, s, n, t, g = best
        gt = grade(B, te, L, scale, nver, s, n, t, ete)
        ga = grade(B, allin, L, scale, nver, s, n, t, eall)
        for row in table: row['test'] = grade(B, te, L, scale, nver, row['share'], row['need'], row['twice'], ete)
        out['leads'][L] = dict(pick=dict(share=s, need=n, twice=t), train=g, test=gt, all=ga, table=table)
        pc = lambda a, b: f'{100 * a / b:.0f}%' if b else '-'
        print(f' {L}d | {s:.1f}, {n:.0f} in, {"twice" if t else "once"} | {g["eps"] / Wtr:.1f}/w, {pc(g["right"], g["alerts"])} | '
              f'{gt["eps"]}, {gt["eps"] / Wte:.1f}/w, {pc(gt["right"], gt["alerts"])}, {pc(gt["right"] + gt["part"], gt["alerts"])}, {pc(gt["caught"], gt["of"])} | {pc(ga["right"], ga["alerts"])} ({ga["alerts"]})')
    if '--json' in arg: json.dump(out, open(arg['--json'], 'w'))

if __name__ == '__main__':
    main()
