#!/usr/bin/env python3
"""Grade fixed rules on a forecast set, all winters or a split, with no picking.
  [TRIP=2] python3 exam.py <ecmwf|gefs|reforecast|both> [all|train|test] [--json out.json]
`both` = the ECMWF 51 and GEFS 31 versions pooled (each with its own wet-bias scale), on the days both exist.
Prints, per days ahead and rule (share needed / inches a version must give / said twice): separate alerts a winter,
share of alert days right (a payoff day on the 2-day trip), right or part (payoff a day off, or 1 in+ of new snow),
and the share of real payoff episodes that were flagged that far ahead."""
import sys, os, json, collections
argv = sys.argv[:]
import chase as C, tune as T
day = C.day

def scaled(src, fit_on):
    B = C.build(C.load_fc(src))
    inits = sorted(i for i in B if i.month in (11, 12, 1, 2, 3))
    scale = C.fit_scale(B, [i for i in inits if fit_on(i)])[0]
    for M in B.values():
        for m in M.values():
            for k in m.snow: m.snow[k] *= scale
    return B, scale

def main():
    src = argv[1]; which = argv[2] if len(argv) > 2 else 'all'
    arg = dict(zip(argv[3::2], argv[4::2]))
    # the scale is one number per forecast set; fitted on the train winters for a split, on all winters otherwise
    fit_on = (lambda i: C.wyear(i) % 2 == 1) if which != 'all' else (lambda i: True)
    if src == 'both':
        Be, se = scaled('ecmwf', fit_on); Bg, sg = scaled('gefs', fit_on)
        B = {i: {**{'e' + k: v for k, v in Be[i].items()}, **{'g' + k: v for k, v in Bg[i].items()}} for i in Be if i in Bg}
        note = f'scales ecmwf {se}, gefs {sg}'
    else:
        B, s = scaled(src, fit_on); note = f'scale {s}'
    allin = sorted(i for i in B if i.month in (11, 12, 1, 2, 3))
    inits = [i for i in allin if which == 'all' or (C.wyear(i) % 2 == 1) == (which == 'train')]
    # winters with snow truth only
    inits = [i for i in inits if C.snow(i + 3 * day) is not None and C.snow(i + 8 * day) is not None]
    nver = collections.Counter(len(B[i]) for i in inits).most_common(1)[0][0]
    wint = sorted({C.wyear(i) for i in inits}); W = len(wint)
    eps = T.episodes(inits)
    print(f'{src} {which}: {len(inits)} start days, winters {wint}, versions {nver}, {note}, trip {C.TRIP} days, payoff episodes {len(eps)} ({len(eps) / W:.1f} a winter)')
    shares = [0.6, 0.8, 1.0] if nver <= 6 else [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    out = dict(source=src, which=which, versions=nver, winters=wint, note=note, episodes=len(eps), rows=[])
    for need in (C.MIN_IN, 5.0):
        for twice in (False, True):
            print(f'\n need {need:.0f} in, {"said twice" if twice else "said once"}: days ahead | share: alerts a winter, right %, right or part % (alert days), flagged %')
            for L in range(1, 8):
                parts = []
                for s in shares:
                    g = T.grade(B, inits, L, 1.0, nver, s, need, twice, eps)
                    out['rows'].append(dict(lead=L, share=s, need=need, twice=twice, **g))
                    if not g['alerts']: parts.append(f'{s:.1f}: -'); continue
                    parts.append(f"{s:.1f}: {g['eps'] / W:.1f}/w {100 * g['right'] / g['alerts']:.0f}% {100 * (g['right'] + g['part']) / g['alerts']:.0f}% ({g['alerts']}) {100 * g['caught'] / g['of'] if g['of'] else 0:.0f}%")
                print(f'  {L}d  ' + ' | '.join(parts))
    if '--json' in arg: json.dump(out, open(arg['--json'], 'w'))

if __name__ == '__main__':
    main()
