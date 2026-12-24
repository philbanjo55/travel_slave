#!/usr/bin/env python3
"""The six extra members of NOAA's GEFS v12 reforecast (p05..p10), which exist for the Wednesday 00 UTC runs only
(every Wednesday from 5 Jan 2000 to 25 Dec 2019: listed 24 Dec 2026, 1,043 of 1,043). With the five members stored in
tools/yose_storm/reforecast/<winter>.csv.gz (c00, p01..p04) they make an 11-member ensemble one day a week.

Reads them exactly as tools/yose_storm/reforecast.py reads the first five (that file's own reader is imported: .idx byte
ranges, the grid point nearest Yosemite Valley and the mean of the 4 nearest) and writes the same columns:

    out/YYYY-MM.csv.gz : init,member,kind,hour,near,mean4
      member p05..p10; kind p = mm in the 6 hours ending at `hour` (6..240), t = 850 hPa temperature in K at `hour` (6..240)

  python3 refc11_fetch.py <winter>            every Wednesday of that winter (winter = the year it ENDS, as reforecast.py: Nov-Mar)
  python3 refc11_fetch.py all                 every winter 2000..2020
  python3 refc11_fetch.py date YYYYMMDD       one run
  python3 refc11_fetch.py dates               count the 431 winter Wednesdays, nothing fetched
  python3 refc11_fetch.py left [todo.json]    the winters (of the todo file, else all) that still lack rows in out/, as a JSON list

Resumable: a month file is rewritten whole after each of its dates; a member of a date that already has all 80 rows is not
fetched again, so a rerun only fills what is missing. Needs: pip install eccodes. Where reforecast.py is: one folder up
(tools/yose_storm/refc11/ on the data branch), or the folder named in YOSE_STORM_DIR."""
import sys, os, gzip, json, time, datetime as dt, concurrent.futures as cf

HERE = os.path.dirname(os.path.abspath(__file__))
for d in (os.environ.get('YOSE_STORM_DIR'), os.path.dirname(HERE), HERE):
    if d and os.path.exists(os.path.join(d, 'reforecast.py')):
        sys.path.insert(0, d); break
import reforecast as R                                   # the project's own reader of this archive

OUT = os.environ.get('REFC11_OUT') or os.path.join(HERE, 'out')
MEMBERS = ['p05', 'p06', 'p07', 'p08', 'p09', 'p10']     # the stored five are c00, p01..p04
FULL = 80                                                # rows of one member of one run: 40 six-hour amounts + 40 temperatures
FIRST, LAST = dt.date(2000, 1, 5), dt.date(2019, 12, 25)  # first and last Wednesday in the archive
HEAD = 'init,member,kind,hour,near,mean4'


def winter_dates(w):
    """the Wednesdays of 1 Nov (w-1) .. 31 Mar (w) that the archive has"""
    d0, d1 = dt.date(w - 1, 11, 1), dt.date(w, 3, 31)
    days = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    return [d.strftime('%Y%m%d') for d in days if d.weekday() == 2 and FIRST <= d <= LAST]


def _get_counting(url, rng=None, tries=4):
    b = R._plain_get(url, rng, tries)
    R._n[0] += 1; R._n[1] += len(b) if b else 0
    return b


def task(args):
    """one member of one run -> (init, member, rows, requests, bytes). Runs R.task with a byte counter around its downloads."""
    if not hasattr(R, '_plain_get'): R._plain_get = R.get; R.get = _get_counting
    R._n = [0, 0]
    init, mem, rows = R.task(args)
    return init, mem, rows, R._n[0], R._n[1]


def read_month(path):
    """-> {(init, member): [row, ...]}"""
    have = {}
    if os.path.exists(path):
        with gzip.open(path, 'rt') as f:
            for l in f:
                l = l.strip()
                if l and l != HEAD: have.setdefault(tuple(l.split(',')[:2]), []).append(l)
    return have


def write_month(path, have):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with gzip.open(tmp, 'wt') as f:
        f.write(HEAD + '\n')
        for key in sorted(have):
            if have[key]: f.write('\n'.join(have[key]) + '\n')
    os.replace(tmp, path)


def order(rows):
    """as reforecast.py leaves them: precipitation hours first, then temperature, each by hour"""
    return sorted(rows, key=lambda l: (l.split(',')[2], int(l.split(',')[3])))


def fetch(dates, label=''):
    t0 = time.time(); stats = {'dates': 0, 'fetched': 0, 'kept': 0, 'short': [], 'requests': 0, 'bytes': 0, 'rows': 0}
    months = {}
    for init in dates: months.setdefault(init[:4] + '-' + init[4:6], []).append(init)
    with cf.ProcessPoolExecutor(min(len(MEMBERS), (os.cpu_count() or 2) * 3)) as ex:
        for ym in sorted(months):
            path = os.path.join(OUT, ym + '.csv.gz'); have = read_month(path)
            for init in months[ym]:
                todo = [(init, m) for m in MEMBERS if len(have.get((init, m), [])) != FULL]
                stats['dates'] += 1; stats['kept'] += len(MEMBERS) - len(todo)
                if not todo: continue
                t1 = time.time(); nb = 0
                for i, m, rows, nreq, nbytes in ex.map(task, todo):
                    stats['fetched'] += 1; stats['requests'] += nreq; stats['bytes'] += nbytes; nb += nbytes
                    if len(rows) > len(have.get((i, m), [])): have[(i, m)] = order(rows)      # never replace more rows with fewer
                    if len(have.get((i, m), [])) != FULL: stats['short'].append('%s %s:%d' % (i, m, len(have.get((i, m), []))))
                write_month(path, have)
                print('%s %s: %d members fetched in %.1f s, %.1f MB' % (label, init, len(todo), time.time() - t1, nb / 1e6), flush=True)
            stats['rows'] += sum(len(v) for v in have.values())
    stats['seconds'] = round(time.time() - t0, 1)
    return stats


def main():
    a = sys.argv[1:]
    if not a: print(__doc__); return 2
    if a[0] == 'dates':
        ds = [d for w in range(2000, 2021) for d in winter_dates(w)]
        print(json.dumps({'winters': {str(w): len(winter_dates(w)) for w in range(2000, 2021)}, 'dates': len(ds), 'first': ds[0], 'last': ds[-1]})); return 0
    if a[0] == 'left':
        ws = json.load(open(a[1]))['winters'] if len(a) > 1 else list(range(2000, 2021))
        left = []
        for w in ws:
            have = {}
            for ym in sorted({d[:4] + '-' + d[4:6] for d in winter_dates(w)}): have.update(read_month(os.path.join(OUT, ym + '.csv.gz')))
            if any(len(have.get((d, m), [])) != FULL for d in winter_dates(w) for m in MEMBERS): left.append(w)
        print(json.dumps(left)); return 0
    if a[0] == 'date': dates, label = [a[1]], 'date'
    elif a[0] == 'all': dates, label = [d for w in range(2000, 2021) for d in winter_dates(w)], 'all'
    else: dates, label = winter_dates(int(a[0])), 'winter %s' % a[0]
    s = fetch(dates, label)
    print('done %s: %d dates, %d member-runs fetched, %d already there, %d requests, %.1f MB, %.0f s; short: %s' % (
        label, s['dates'], s['fetched'], s['kept'], s['requests'], s['bytes'] / 1e6, s['seconds'], ', '.join(s['short']) or 'none'))
    return 1 if s['short'] else 0


if __name__ == '__main__':
    sys.exit(main())
