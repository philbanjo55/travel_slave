#!/usr/bin/env python3
"""Step 2 (fetch): every Hanford forecast discussion (AFDHNX) of October - April, winters 2008-09 to 2026-27, from
Iowa State's text archive, one request a month, 1.5 s apart, cached in cache/afd/<yyyy>-<mm>.txt. Re-running fetches
only what is missing (the current month is always re-fetched).
  python3 f2_fetch_afd.py"""
import os, sys, time, datetime as dt, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'cache', 'afd'); os.makedirs(OUT, exist_ok=True)
UA = 'yose-storm-study/1.0 (research backtest; one request at a time)'
today = dt.date.today()
n = 0
for y in range(2008, 2027):
    for m in (10, 11, 12, 1, 2, 3, 4):
        yy = y if m >= 10 else y + 1
        a = dt.date(yy, m, 1); b = dt.date(yy + (m == 12), m % 12 + 1, 1)
        if a > today: continue
        f = os.path.join(OUT, f'{yy}-{m:02d}.txt')
        if os.path.exists(f) and os.path.getsize(f) > 1000 and b <= today: continue
        url = f'https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=AFDHNX&sdate={a}&edate={b}&limit=9999&fmt=text'
        for k in range(3):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=180) as r: data = r.read()
                open(f, 'wb').write(data); n += 1; print(f'{yy}-{m:02d}', len(data), data.count(b'AFDHNX'), flush=True); break
            except Exception as e:
                print('  retry', k, url, repr(e)[:100], flush=True); time.sleep(6 * (k + 1))
        time.sleep(1.5)
print('done; fetched', n, 'months; cached', len(os.listdir(OUT)))
