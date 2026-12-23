#!/usr/bin/env python3
"""Yosemite storm watch, version 2: reads the same forecast files the test used, with the tested rule.
  python3 watch.py [--log] [--date YYYY-MM-DD]
Reads today's 00Z run (yesterday's if today's is not complete) of the ECMWF 51-version forecast (Google mirror of ECMWF open
data) and the NOAA GEFS 31-version forecast (AWS) at the grid point by Yosemite Valley, and for each of the next 8 days
counts the versions that call a payoff day (3 in+ of new snow in two reports and a dry late morning and afternoon) on a
2-day trip starting that day. Thresholds and scales come from rule.json (set by the test: docs/tests/yose_storm_chase_*.md).
Prints JSON, then a line VERDICT: <GO|LIKELY|WATCHING|none|ERROR>, with a note in brackets when a run was late or
missing. ERROR (exit code 2) = no forecast could be read: NOT a quiet day. --log saves it in app_logs
(message 'yose_storm_watch2: <verdict>').
Needs: pip install eccodes. Hosts: storage.googleapis.com, noaa-gefs-pds.s3.amazonaws.com, api.weather.gov (optional)."""
import sys, os, json, datetime as dt, subprocess, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
sys.argv, argv = [sys.argv[0], 'x'], sys.argv
import chase as C, tune as T, ens_fetch as F
day = dt.timedelta(days=1)
RULE = json.load(open(os.path.join(here, 'rule.json')))

NOMINAL = {'ecmwf': 50, 'gefs': 31}          # versions in a full run (ECMWF dropped its control run on 13 May 2026)
NEED_N = {'ecmwf': 40, 'gefs': 25}           # 80% of them, as in the test
P_HOURS = list(range(24, 217, 6))            # every 6-hour amount a first day up to 8 days ahead needs
NOTES = []

def members(src, d):
    """one run -> ({version: Member}, complete versions). A version counts only if it has every amount to hour 216 and
    a temperature within 12 h of each; values are rounded as the stored test files are (audit 3, 23 Dec 2026)."""
    fetch = F.ecmwf_day if src == 'ecmwf' else F.gefs_day
    raw = {}
    for attempt in (1, 2):
        for mem, kind, h, v in fetch(d):
            v = round(float(v), 2)
            if kind == 'p' and not (0 <= v < 400): raise ValueError(f'{src} {d}: 6-hour precipitation {v} mm is not a sane value')
            if kind == 't' and not (220 < v < 320): raise ValueError(f'{src} {d}: 850 hPa temperature {v} K is not a sane value')
            m = raw.setdefault(str(mem), ({}, {})); m[0 if kind == 'p' else 1][int(h)] = v
        full = [k for k, (P, Tt) in raw.items() if all(h in P for h in P_HOURS) and all(any(abs(h - x) <= 12 for x in Tt) for h in P_HOURS)]
        if len(full) >= NOMINAL[src] or not raw: break
    M = {k: C.Member(*raw[k]) for k in full}
    sc = RULE['scale'][src]
    for m in M.values():
        for k in m.snow: m.snow[k] *= sc
    return M, len(raw)

def nws():
    try:
        req = urllib.request.Request('https://api.weather.gov/gridpoints/HNX/67,143', headers={'User-Agent': 'storm-watch', 'Accept': 'application/geo+json'})
        p = json.load(urllib.request.urlopen(req, timeout=40))['properties']
        tot = {}
        for v in p['snowfallAmount']['values']:
            t = dt.datetime.fromisoformat(v['validTime'].split('/')[0]) - dt.timedelta(hours=8)
            tot[str(t.date())] = tot.get(str(t.date()), 0) + (v['value'] or 0) / 25.4
        return {k: round(x, 1) for k, x in sorted(tot.items()) if x >= 0.1}
    except Exception as e:
        return {'error': str(e)[:80]}

def told_go():
    """first days this watcher already called GO in the last 9 days (from app_logs), for the look two days before"""
    q = os.environ.get('STORM_Q', '/tmp/claude-0/s/812067163339/scratchpad/q2.sh')
    sql = ("select distinct d->>'first_day' as first_day from app_logs, jsonb_array_elements(data->'days') d where message like 'yose_storm_watch2:%' "
           "and created_at > now() - interval '9 days' and d->>'verdict' = 'GO'")
    try:
        if os.path.exists(q): r = json.loads(subprocess.run([q, sql], capture_output=True, text=True, timeout=90).stdout)
        else:
            req = urllib.request.Request('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query', data=json.dumps({'query': sql}).encode(),
                                         headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ACCESS_TOKEN', 'sbp_' + '0' * 40)})
            r = json.load(urllib.request.urlopen(req, timeout=60))
        return sorted(x['first_day'] for x in r)
    except Exception as e:
        NOTES.append('could not read earlier GO calls: ' + str(e)[:80]); return []

def main():
    arg = dict(zip(argv[1:], argv[2:] + ['']))
    today = dt.date.fromisoformat(arg['--date']) if '--date' in arg else (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date()
    # each source: today's 00Z run if it is complete (80% of its versions, every step to hour 216), else yesterday's
    run = {}; data = {}; seen = {}
    for src in ('ecmwf', 'gefs'):
        for off in (0, 1):
            try: M, n_raw = members(src, today - off * day)
            except Exception as e:
                M, n_raw = {}, 0; NOTES.append(f'{src} run of {today - off * day}: {str(e)[:120]}')
            if len(M) < NEED_N[src]:
                NOTES.append(f'{src} run of {today - off * day}: {len(M)} complete versions of {n_raw} read, {NOMINAL[src]} expected: not used'); continue
            data[src] = M; run[src] = off; seen[src] = n_raw
            if off: NOTES.append(f'{src}: the run of {today} is not complete yet, reading the run of {today - day}')
            break
        data.setdefault(src, {}); run.setdefault(src, None)
    out = dict(read=str(today), run_days_old=run, versions={s: len(data[s]) for s in ('ecmwf', 'gefs')}, days=[])
    def sh(src, L, need):
        """(versions calling it, versions counted). A version that did not arrive counts as a no, as in the test."""
        off = run[src]
        if off is None: return None
        r = T.frac(data[src], L + off, 1.0, need)
        if r is None: return None
        return (round(r[0] * r[1]), max(r[1], NOMINAL[src]))
    def st(src, L):
        off = run[src]
        r = C.frac(data[src], L + off, 1.0, 'storm') if off is not None and data[src] else None
        return (round(r[0] * r[1]), r[1]) if r is not None else None
    best = ('none', None)
    order = ['none', 'WATCHING', 'LIKELY', 'GO']
    for L in range(1, 9):
        X = today + L * day
        row = dict(first_day=str(X), weekday=X.strftime('%a'), days_ahead=L, arrive=str(X - day), leave=str(X + 2 * day))
        fr = {}
        for src in ('ecmwf', 'gefs'):
            a, c = sh(src, L, C.MIN_IN), sh(src, L, 5.0)
            row[src] = dict(payoff=a, payoff_5in=c, storm=st(src, L))
            fr[src] = dict(a=a[0] / a[1] if a else None, c=c[0] / c[1] if c else None)
        verdict = 'none'
        for level in ('GO', 'LIKELY', 'WATCHING'):
            for r in RULE[level.lower()]:
                if not (r['lead_min'] <= L <= r['lead_max']): continue
                hit = [src for src in r.get('sources', ['ecmwf']) if fr[src]['c' if r['need'] >= 5 else 'a'] is not None
                       and fr[src]['c' if r['need'] >= 5 else 'a'] + 1e-9 >= r['share']]
                if hit: verdict = level; row['rule'] = r; row['called_by'] = hit; break
            if verdict != 'none': break
        row['verdict'] = verdict
        if verdict == 'GO':
            other = [s for s in ('ecmwf', 'gefs') if s not in row['called_by']]
            row['other_forecast_disagrees'] = [s for s in other if fr[s]['c'] is None or fr[s]['c'] < 0.6]
        out['days'].append(row)
        if order.index(verdict) > order.index(best[0]) or (verdict == best[0] != 'none' and (fr['ecmwf']['c'] or 0) > (best[2] or 0) + 1e-9):
            best = (verdict, row, fr['ecmwf']['c'])
    # the look two days before a trip this watcher called GO: information, not a rule (see rule.json "look_two_days_before")
    told = told_go() if '--log' in argv or '--told' in argv else []
    out['told_go_first_days'] = told
    X2 = today + 2 * day
    hits = [t for t in told if dt.date.fromisoformat(t) in (X2, X2 - day)]
    if hits:
        row2 = out['days'][1]; a = row2['ecmwf']['payoff']; g = row2['gefs']['payoff']
        fa = a[0] / a[1] if a else None
        out['look_two_days_before'] = dict(first_day=hits[0], ecmwf=a, gefs=g, still_called=None if fa is None else fa >= RULE['look_two_days_before']['share'])
    status = 'ok'
    if run['ecmwf'] is None and run['gefs'] is None: status = 'ERROR'
    elif run['ecmwf'] is None or run['gefs'] is None or run['ecmwf'] or run['gefs']: status = 'partial'
    out['status'] = status; out['notes'] = NOTES
    out['verdict'] = best[0] if status != 'ERROR' else 'ERROR'; out['best'] = best[1]
    out['nws_snow_in_by_day'] = nws()
    print(json.dumps(out, indent=1))
    tail = '' if status == 'ok' else ' (' + '; '.join(NOTES)[:300] + ')'
    print('VERDICT:', out['verdict'] + tail)
    if '--log' in argv:
        q = os.environ.get('STORM_Q', '/tmp/claude-0/s/812067163339/scratchpad/q2.sh')
        body = json.dumps(out).replace("'", "''")
        sql = f"insert into app_logs (level, message, data) values ('{'info' if status == 'ok' else 'warn'}', 'yose_storm_watch2: {out['verdict']}', '{body}'::jsonb) returning id"
        if os.path.exists(q): print(subprocess.run([q, sql], capture_output=True, text=True).stdout[:200])
        else:
            req = urllib.request.Request('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query', data=json.dumps({'query': sql}).encode(),
                                         headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ACCESS_TOKEN', 'sbp_' + '0' * 40)})
            print(urllib.request.urlopen(req, timeout=60).read()[:200])
    if status == 'ERROR': sys.exit(2)

if __name__ == '__main__':
    main()
