#!/usr/bin/env python3
"""Step 1 (fetch): every winter event (WS.A, WS.W, WW.Y, BZ.W, SN.Y, HS.W) that covered the valley point (and, from
2021, the neighbouring park zone CAZ323), with its
full text and issue times, from Iowa State's per-event JSON. One request at a time, 1 s apart, every response cached
in cache/events/. Re-running fetches only what is missing.
  python3 f1_fetch_events.py"""
import json, os, re, sys, time, urllib.request, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache'); EV = os.path.join(CACHE, 'events')
os.makedirs(EV, exist_ok=True)
UA = 'yose-storm-study/1.0 (research backtest; one request a second)'
WINTER = {('WS', 'A'), ('WS', 'W'), ('WW', 'Y'), ('BZ', 'W'), ('BZ', 'A'), ('SN', 'Y'), ('HS', 'W')}
POINT = 'https://mesonet.agron.iastate.edu/json/vtec_events_bypoint.py?lat=37.745&lon=-119.59&sdate=2005-01-01&edate=2026-12-31'

def get(url, path, pause=1.0, tries=3):
    if os.path.exists(path) and os.path.getsize(path) > 0: return False
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=90) as r: b = r.read()
            open(path, 'wb').write(b); time.sleep(pause); return True
        except Exception as e:
            print('  retry', k, url, repr(e)[:120], flush=True); time.sleep(5 * (k + 1))
    print('FAILED', url, flush=True); return False

def main():
    get(POINT, os.path.join(CACHE, 'vtec_bypoint.json'))
    ev = json.load(open(os.path.join(CACHE, 'vtec_bypoint.json')))['events']
    want = [e for e in ev if (e['phenomena'], e['significance']) in WINTER]
    print(len(want), 'winter events at the point')
    n = 0
    for e in want:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(e['url']).query)
        y, ph, sg, etn = q['year'][0], q['phenomena'][0], q['significance'][0], int(q['eventid'][0])
        name = f'{y}_{ph}_{sg}_{etn:04d}.json'
        url = f'https://mesonet.agron.iastate.edu/json/vtec_event.py?wfo=KHNX&year={y}&phenomena={ph}&significance={sg}&etn={etn}'
        if get(url, os.path.join(EV, name)):
            n += 1
            if n % 25 == 0: print('fetched', n, flush=True)
    # the neighbouring park zone since the valley got its own zone (late 2021): "Yosemite NP outside of the valley"
    U = 'https://mesonet.agron.iastate.edu/json/vtec_events_byugc.py?ugc=CAZ323&sdate=2021-01-01&edate=2026-12-31'
    get(U, os.path.join(CACHE, 'vtec_byugc_CAZ323.json'))
    ev = json.load(open(os.path.join(CACHE, 'vtec_byugc_CAZ323.json')))['events']
    want = [e for e in ev if (e['phenomena'], e['significance']) in WINTER]
    print(len(want), 'winter events in CAZ323')
    for e in want:
        q = urllib.parse.parse_qs(urllib.parse.urlparse(e['url']).query)
        y, ph, sg, etn = q['year'][0], q['phenomena'][0], q['significance'][0], int(q['eventid'][0])
        name = f'{y}_{ph}_{sg}_{etn:04d}.json'
        url = f'https://mesonet.agron.iastate.edu/json/vtec_event.py?wfo=KHNX&year={y}&phenomena={ph}&significance={sg}&etn={etn}'
        if get(url, os.path.join(EV, name)):
            n += 1
            if n % 25 == 0: print('fetched', n, flush=True)
    print('done; fetched', n, 'new; cached', len(os.listdir(EV)))

if __name__ == '__main__':
    main()
