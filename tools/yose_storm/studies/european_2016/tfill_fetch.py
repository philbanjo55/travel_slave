#!/usr/bin/env python3
"""Fill the temperature gaps of the WB2 months the way the project's reader expects them.

The 2016-2024 store has about 1 temperature lead in 5 missing. wb2_fetch.py leaves such a lead out ("the reader fills
from neighbours"), but the project's reader (chase.t_at) fills a missing hour only from the temperatures 6 hours
either side, and the fetch writes temperatures every 12 hours. So a missing lead cannot be filled and that day's snow
is not worked out for the whole run. This script fetches, for every missing 12-hourly lead h of every run, the 850 hPa
temperature at h-6 and h+6 (the store has them) with wb2_fetch.py's own chunk reader, and writes them as extra rows
(init,member,t,hour,value) to ./tfill/YYYY-MM.csv.gz. chase.t_at then does the rest. Nothing existing is changed.

  python3 tfill_fetch.py [--threads 48] [--months 2017-01,2017-02]     (needs numpy, numcodecs; storage.googleapis.com)
  python3 tfill_fetch.py --probe --months 2016-01,...   do not wait for the month's report: ask the store itself which
                                                        12-hourly leads are missing (18 small requests a run)
"""
import sys, os, json, glob, gzip, time, argparse, datetime as dt, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__))
WB2 = os.path.join(HERE, 'wb2data', 'tools', 'yose_storm', 'wb2')
sys.dont_write_bytecode = True
sys.path.insert(0, WB2)
import wb2_fetch as W
OUT = os.path.join(HERE, 'tfill')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--threads', type=int, default=48); ap.add_argument('--months', default=''); ap.add_argument('--probe', action='store_true')
    a = ap.parse_args()
    os.makedirs(os.path.join(OUT, '.cache'), exist_ok=True)
    reps = sorted(glob.glob(os.path.join(WB2, 'out', '*.report.json')))
    want = [m for m in a.months.split(',') if m]
    T = 'temperature'; summary = {}
    if a.probe: reps = want
    with cf.ThreadPoolExecutor(a.threads) as ex:
        for rp in reps:
            ym = os.path.basename(rp)[:7]
            if want and ym not in want: continue
            if a.probe:
                import calendar
                y, mo = int(ym[:4]), int(ym[5:7]); R = {'runs': []}
                def tmiss(d):
                    store = W.pick_store(d); ti = W.time_index(store, d); miss = []; nohead = 0
                    for h in W.T_HOURS:
                        try: W.get_range(W.PATH.format(store=store, var=T, key=f'{ti}.0.{h // 6}.0.0.0'), 0, 16)
                        except W.Missing: miss.append(h)
                    return dict(init=d.strftime('%Y%m%d'), store=store, t_missing=miss)
                R['runs'] = list(ex.map(tmiss, [dt.date(y, mo, k) for k in range(1, calendar.monthrange(y, mo)[1] + 1)]))
                json.dump(R, open(os.path.join(OUT, '.cache', f'probe_{ym}.json'), 'w'))
            else:
                R = json.load(open(rp))
            runs = [r for r in R['runs'] if r.get('t_missing') and len(r['t_missing']) < len(W.T_HOURS)]
            if not runs: continue
            t0 = time.time(); lines = []; info = dict(runs=len(runs), leads_missing=0, neighbours_fetched=0, neighbours_absent=0, failed=[])
            for r in runs:
                init = r['init']; store = r['store']; d = dt.date(int(init[:4]), int(init[4:6]), int(init[6:]))
                cp = os.path.join(OUT, '.cache', init + '.json')
                hours = sorted({h + k for h in r['t_missing'] for k in (-6, 6) if 6 <= h + k <= 240})
                info['leads_missing'] += len(r['t_missing'])
                if os.path.exists(cp):
                    got = json.load(open(cp))
                    if got.get('hours') != hours or got.get('failed'): got = None
                else: got = None
                if got is None:
                    ti = W.time_index(store, d)
                    def path(h): return W.PATH.format(store=store, var=T, key=f'{ti}.0.{h // 6}.0.0.0')
                    def head(h):
                        try: return h, W.Chunk(path(h), 3), None
                        except W.Missing: return h, None, None
                        except Exception as e: return h, None, str(e)
                    heads = {}; failed = []
                    for h, ch, err in ex.map(head, hours):
                        heads[h] = ch
                        if err: failed.append(f'+{h}h: {err}')
                    def val(task):
                        h, m = task
                        try: return task, heads[h].value(m), None
                        except Exception as e: return task, None, str(e)
                    vals = {}
                    for (h, m), v, err in ex.map(val, [(h, m) for h in hours if heads[h] is not None for m in range(W.NMEM)]):
                        vals.setdefault(str(h), [None] * W.NMEM)[m] = None if v is None or v != v else v
                        if err: failed.append(f'+{h}h member {m + 1}: {err}')
                    got = dict(init=init, hours=hours, t=vals, absent=[h for h in hours if heads[h] is None], failed=failed)
                    if not failed:
                        json.dump(got, open(cp + '.tmp', 'w')); os.replace(cp + '.tmp', cp)
                if got.get('failed'): info['failed'].append(init); continue
                info['neighbours_fetched'] += len(got['t']); info['neighbours_absent'] += len(got['absent'])
                for h, arr in sorted(got['t'].items(), key=lambda x: int(x[0])):
                    if any(v is not None and not 180 < v < 330 for v in arr): info['failed'].append(init + ' range'); continue
                    for m, v in enumerate(arr):
                        if v is not None: lines.append(f'{init},{m + 1},t,{h},{v:.2f}')
            with gzip.open(os.path.join(OUT, ym + '.csv.gz.tmp'), 'wt') as f:
                f.write('init,member,kind,hour,value\n')
                for ln in lines: f.write(ln + '\n')
            os.replace(os.path.join(OUT, ym + '.csv.gz.tmp'), os.path.join(OUT, ym + '.csv.gz'))
            info['seconds'] = round(time.time() - t0); summary[ym] = info
            print(ym, info, f"{W.STAT['requests']} requests, {W.STAT['bytes'] / 1e6:.0f} MB, {W.STAT['retries']} retries", flush=True)
    old = {}
    sp = os.path.join(OUT, 'report.json')
    if os.path.exists(sp): old = json.load(open(sp))
    old.update(summary); json.dump(old, open(sp, 'w'), indent=1)

if __name__ == '__main__':
    main()
