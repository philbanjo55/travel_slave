#!/usr/bin/env python3
"""Step 2 (and the raw material of step 3): the whole grid under both truths. Every cell is run and written, whatever
it does: snow bar 2, 3, 4, 5, 6, 8 in  x  share 0.5 .. 1.0  x  target window 3-8 and 2-8  x  the stored timing
(forecast: tomorrow dry, first snow day the day after; fly tomorrow; stay through the aimed clear day + 1, then up to
3 more days while no strict prize).
  big   gefs11 (21 versions, Jan 2017 - Mar 2020) + gefs (31 versions, Nov 2020 - Mar 2026)
  R5    the 5-version reforecast. Station numbers on all 20 winters; camera numbers on stays from 1 Jan 2007 on
        (storm coverage: winters 2009-2019, the storm list starts in Nov 2008). With 5 versions the share is rounded UP
        to fifths by arrive.fires: 0.5 and 0.6 = 3 of 5, 0.7 and 0.8 = 4 of 5, 0.9 and 1.0 = 5 of 5.
Writes results_grid.json (tallies), results_grid_trips.json (every trip of every cell, day by day) and missing_days.txt
is written later by s9 from all steps."""
import sys, collections
import crlib as L
AR, W, day = L.AR, L.W, L.day
L.setup()
NEEDS = (2.0, 3.0, 4.0, 5.0, 6.0, 8.0); SHARES = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0); WINS = ((3, 8), (2, 8))
CAM0 = L.D(2007, 1, 1)
WB = L.winters(L.BIG); WR = L.winters(('reforecast',)); WRC = L.winters(('reforecast',), CAM0 - 3 * day)
print(f'winters: big {WB:.2f} | R5 {WR:.2f} | R5 from 2007 {WRC:.2f}', flush=True)
G = dict(meta=dict(winters_big=WB, winters_r5=WR, winters_r5_cam=WRC, needs=NEEDS, shares=SHARES, wins=WINS), cells={})
TR = {}
def ung_rows(U):
    """mornings the rule fired and the timing worked but the station truth cannot grade the trip (arrive.simulate drops
    them): what the camera has for the planned stay (the day after the flight through the aimed clear day + 1)"""
    out = []
    for i, Ld, A in U:
        i0 = L.D.fromisoformat(i); ds = [i0 + k * day for k in range(A + 1, Ld + 2)]
        out.append(dict(decided=i, aimed_clear_day=str(i0 + Ld * day), planned_stay=[str(ds[0]), str(ds[-1])],
                        labels=[f"{d.strftime('%d %b')}: {'?' if L.lab(d) is None else L.lab(d)}" for d in ds],
                        shot_mornings=[str(d) for d in ds if L.is_yes(d)], missing_days=[str(d) for d in ds if L.lab(d) is None]))
    return out
for win in WINS:
    for need in NEEDS:
        for sh in SHARES:
            name = L.cellname(need, sh, win)
            tb, ub = L.run_cell(L.BIG, sh, win, need)
            tr, ur = L.run_cell(('reforecast',), sh, win, need)
            trc = [t for t in tr if L.first_day(t) >= CAM0]
            cell = dict(need=need, share=sh, win=list(win),
                        big=dict(L.tally(tb, WB, 2017, 2026), ungraded=ung_rows(ub)),
                        big_P=L.tally(tb, WB, 2017, 2026, stay='P'), big_C=L.tally(tb, WB, 2017, 2026, stay='C'),
                        r5_all=dict(trips=len(tr), per_winter=round(len(tr) / WR, 2), prize=sum(t['out'] == 'prize' for t in tr), nothing=sum(t['out'] == 'nothing' for t in tr), ungraded=ung_rows(ur)),
                        r5=L.tally(trc, WRC, 2009, 2019, split=2013),
                        r5_P=L.tally(trc, WRC, 2009, 2019, stay='P', split=2013), r5_C=L.tally(trc, WRC, 2009, 2019, stay='C', split=2013))
            G['cells'][name] = cell
            TR[name] = dict(big=[L.trip_row(t) for t in tb], r5=[L.trip_row(t) for t in trc],
                            big_C=[dict(decided=str(t['i']), **{k: v for k, v in L.trip_row(t, 'C').items() if k in ('stay_to', 'camera', 'shot_mornings', 'missing_days', 'days_on_site')}) for t in tb])
            b = cell['big']; r = cell['r5']
            print(f"{name:18} big {b['trips']:2} trips ({b['per_winter']:.1f}/w) prize {b['prize']:2} open {b['open']:2} | cam yes {b['cam_yes']:2} (open {b['cam_yes_open']:2}) no {b['cam_no']} unk {b['cam_unknown']} | storms {b['shot_storms_covered']:2}/40 5in {b['shot_storms_5in_covered']:2}/26 | days {b['days']:3} shotm {b['shot_mornings']:2} miss {b['days_missing']:2} | h1 {b['h1']['cam_yes']}/{b['h1']['trips']} h2 {b['h2']['cam_yes']}/{b['h2']['trips']} || R5 {cell['r5_all']['trips']:3}/{cell['r5_all']['prize']:3} cam-era {r['trips']:2} yes {r['cam_yes']:2} no {r['cam_no']:2} unk {r['cam_unknown']:2} miss {r['days_missing']:3} | ungraded {len(ub)}/{len(ur)}", flush=True)
L.jdump(G, 'results_grid.json'); L.jdump(TR, 'results_grid_trips.json')
