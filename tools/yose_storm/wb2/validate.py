#!/usr/bin/env python3
"""Compare WeatherBench 2 runs (wb2_fetch.py) with the stored ECMWF open-data files, member by member, lead by lead.
  python3 validate.py <stored ecmwf dir> YYYY-MM-DD [YYYY-MM-DD ...] [--out DIR] [--threads N]
Prints one block per run and a table; writes DIR/validation.json."""
import sys, os, csv, gzip, json, argparse, datetime as dt, concurrent.futures as cf
import numpy as np
import wb2_fetch as W

ap = argparse.ArgumentParser(); ap.add_argument('stored'); ap.add_argument('dates', nargs='+')
ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out_validate')); ap.add_argument('--threads', type=int, default=16)
a = ap.parse_args()
P = list(range(24, 241, 6))
_files = {}


def stored(init):
    ym = f'{init[:4]}-{init[4:6]}'
    if ym not in _files:
        F = {}
        for r in csv.DictReader(gzip.open(os.path.join(a.stored, ym + '.csv.gz'), 'rt')):
            F.setdefault(r['init'], {}).setdefault(r['kind'], {}).setdefault(int(r['hour']), {})[int(r['member'])] = float(r['value'])
        _files[ym] = F
    return _files[ym].get(init)


def mat(d, hours, members):
    return np.array([[d[h].get(m, np.nan) for h in hours] for m in members])       # [member, lead]


def corr_rows(A, B):
    """correlation of every row of A with every row of B"""
    A = A - A.mean(1, keepdims=True); B = B - B.mean(1, keepdims=True)
    den = np.sqrt((A ** 2).sum(1))[:, None] * np.sqrt((B ** 2).sum(1))[None, :]
    with np.errstate(invalid='ignore', divide='ignore'): return (A @ B.T) / den


out = []
with cf.ThreadPoolExecutor(a.threads) as ex:
    for ds in a.dates:
        d = dt.date.fromisoformat(ds); init = d.strftime('%Y%m%d')
        r = W.get_run(d, W.pick_store(d), ex, P, a.out); rep = r['report']; S = stored(init)
        if S is None: print(init, 'not in the stored files'); continue
        res = {'init': init, 'wb2_p_direct': len(rep['p_direct']), 'wb2_p_rebuilt': rep['p_rebuilt'], 'wb2_p_missing': rep['p_missing'], 'wb2_t_missing': rep['t_missing']}
        for kind in ('p', 't'):
            hours = sorted(set(r[kind]) & set(S[kind]))
            Wm = np.array([[np.nan if r[kind][h][m] is None else r[kind][h][m] for h in hours] for m in range(50)])
            Sm = mat(S[kind], hours, range(1, 51)); S0 = mat(S[kind], hours, range(0, 51))
            Wr = np.round(Wm, 2)                                    # the CSV keeps two decimals
            dif = np.abs(Wr - Sm)
            C = corr_rows(Wm, S0)                                   # [wb2 member, stored member 0..50]
            own = np.array([C[m, m + 1] for m in range(50)])
            best = np.nanargmax(np.nan_to_num(C, nan=-9), axis=1)   # stored member number that fits each WB2 member best
            # best match by mean absolute difference as well (correlation is weak when a member is dry)
            mad = np.abs(Wm[:, None, :] - S0[None, :, :]).mean(2)
            best_mad = mad.argmin(1)
            sw = np.sort(Wm, 0); ss = np.sort(Sm, 0)                # per lead, members sorted: the two distributions
            # same members shuffled = what "not the same member" looks like
            rng = np.random.default_rng(1); perm = rng.permutation(50)
            while (perm == np.arange(50)).any(): perm = rng.permutation(50)
            k = {'leads': len(hours), 'values': int(dif.size), 'mean_abs_diff': float(np.nanmean(dif)), 'median_abs_diff': float(np.nanmedian(dif)),
                 'p95_abs_diff': float(np.nanpercentile(dif, 95)), 'max_abs_diff': float(np.nanmax(dif)),
                 'identical_0.01': float((dif <= 0.0101).mean()), 'bias_wb2_minus_stored': float(np.nanmean(Wr - Sm)),
                 'corr_own_median': float(np.nanmedian(own)), 'corr_own_min': float(np.nanmin(own)),
                 'best_corr_is_own': int((best == np.arange(1, 51)).sum()), 'best_mad_is_own': int((best_mad == np.arange(1, 51)).sum()),
                 'mean_abs_diff_shuffled_members': float(np.nanmean(np.abs(Wm - Sm[perm]))),
                 'sorted_mean_abs_diff': float(np.nanmean(np.abs(sw - ss))),
                 'stored_mean': float(np.nanmean(Sm)), 'wb2_mean': float(np.nanmean(Wm))}
            if kind == 'p':
                wet = Sm >= 1.0
                k['mean_abs_diff_where_stored_ge_1mm'] = float(np.nanmean(dif[wet])) if wet.any() else None
                k['rel_diff_where_stored_ge_1mm'] = float(np.nanmean(dif[wet] / Sm[wet])) if wet.any() else None
                tw = Wm.sum(1); ts = Sm.sum(1)                      # each member's total over the common leads
                k['member_total_corr'] = float(np.corrcoef(tw, ts)[0, 1]) if ts.std() > 0 else None
                k['member_total_mean_abs_diff'] = float(np.abs(tw - ts).mean()); k['member_total_stored_mean'] = float(ts.mean()); k['member_total_wb2_mean'] = float(tw.mean())
                d25 = [h for h in hours if 30 <= h <= 120]          # days 2-5 = hours 24..120
                i25 = [hours.index(h) for h in d25]
                k['n_ge20mm_days2_5_wb2'] = int((Wm[:, i25].sum(1) >= 20).sum()); k['n_ge20mm_days2_5_stored'] = int((Sm[:, i25].sum(1) >= 20).sum())
                k['same_members_ge20'] = int(((Wm[:, i25].sum(1) >= 20) == (Sm[:, i25].sum(1) >= 20)).sum())
                reb = [hours.index(h) for h in rep['p_rebuilt'] if h in hours]
                if reb: k['mean_abs_diff_rebuilt_leads'] = float(np.nanmean(dif[:, reb])); k['mean_abs_diff_direct_leads'] = float(np.nanmean(np.delete(dif, reb, 1)))
            res[kind] = k
        out.append(res)
        p, t = res['p'], res['t']
        print(f"{init}: WB2 p direct {res['wb2_p_direct']}, rebuilt {len(res['wb2_p_rebuilt'])}, missing {len(res['wb2_p_missing'])}; t missing {len(res['wb2_t_missing'])}")
        for kind, k, u in (('p', p, 'mm'), ('t', t, 'K')):
            print(f"  {kind}: {k['leads']} leads x 50 = {k['values']} values; mean |diff| {k['mean_abs_diff']:.3f} {u} (median {k['median_abs_diff']:.3f}, 95% {k['p95_abs_diff']:.2f}, max {k['max_abs_diff']:.2f}); "
                  f"same to 0.01: {100 * k['identical_0.01']:.0f}%; bias {k['bias_wb2_minus_stored']:+.3f}; shuffled members {k['mean_abs_diff_shuffled_members']:.3f}; sorted {k['sorted_mean_abs_diff']:.3f}")
            print(f"     member k vs stored member k: correlation median {k['corr_own_median']:.4f}, lowest {k['corr_own_min']:.4f}; best-fitting stored member is the same number for {k['best_corr_is_own']}/50 (by correlation), {k['best_mad_is_own']}/50 (by distance)")
        print(f"     p where stored >= 1 mm: mean |diff| {p['mean_abs_diff_where_stored_ge_1mm']}, relative {p['rel_diff_where_stored_ge_1mm']}; member totals: corr {p['member_total_corr']}, mean |diff| {p['member_total_mean_abs_diff']:.2f} mm of {p['member_total_stored_mean']:.1f}; "
              f">=20 mm days 2-5: WB2 {p['n_ge20mm_days2_5_wb2']}, stored {p['n_ge20mm_days2_5_stored']} (of members 1-50), same answer for {p['same_members_ge20']}/50")
        if 'mean_abs_diff_rebuilt_leads' in p: print(f"     rebuilt leads {res['wb2_p_rebuilt']}: mean |diff| {p['mean_abs_diff_rebuilt_leads']:.3f} mm; direct leads {p['mean_abs_diff_direct_leads']:.3f} mm", flush=True)
os.makedirs(a.out, exist_ok=True)
json.dump(out, open(os.path.join(a.out, 'validation.json'), 'w'), indent=1)
