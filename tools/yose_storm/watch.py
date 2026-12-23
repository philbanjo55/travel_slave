#!/usr/bin/env python3
"""Yosemite storm watch, version 2: reads the same forecast files the test used, with the tested rule.
  python3 watch.py [--log] [--date YYYY-MM-DD]
Reads today's 00Z run (and yesterday's, for "said twice") of the ECMWF 51-version forecast (Google mirror of ECMWF open
data) and the NOAA GEFS 31-version forecast (AWS) at the grid point by Yosemite Valley, and for each of the next 8 days
counts the versions that call a payoff day (3 in+ of new snow in two reports and a dry late morning and afternoon) on a
2-day trip starting that day. Thresholds and scales come from rule.json (set by the test: docs/tests/yose_storm_chase_*.md).
Prints JSON, then a line VERDICT: <GO|LIKELY|WATCHING|none>. --log saves it in app_logs (message 'yose_storm_watch2: <verdict>').
Needs: pip install eccodes. Hosts: storage.googleapis.com, noaa-gefs-pds.s3.amazonaws.com, api.weather.gov (optional)."""
import sys, os, json, datetime as dt, subprocess, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
sys.argv, argv = [sys.argv[0], 'x'], sys.argv
import chase as C, tune as T, ens_fetch as F
day = dt.timedelta(days=1)
RULE = json.load(open(os.path.join(here, 'rule.json')))

def members(src, d):
    rows = F.ecmwf_day(d) if src == 'ecmwf' else F.gefs_day(d)
    raw = {}
    for mem, kind, h, v in rows:
        m = raw.setdefault(str(mem), ({}, {})); m[0 if kind == 'p' else 1][int(h)] = float(v)
    M = {k: C.Member(P, Tt) for k, (P, Tt) in raw.items()}
    s = RULE['scale'][src]
    for m in M.values():
        for k in m.snow: m.snow[k] *= s
    return M

def shares(M, need):
    out = {}
    for L in range(1, 9):
        r = T.frac(M, L, 1.0, need)
        if r is not None and r[1] >= len(M) * 0.8: out[L] = (round(r[0] * r[1]), r[1])
    return out

def storm_shares(M):
    """versions with 3 in+ in two reports on either day of the trip, clear or not"""
    out = {}
    for L in range(1, 9):
        r = C.frac(M, L, 1.0, 'storm')
        if r is not None: out[L] = (round(r[0] * r[1]), r[1])
    return out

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

def main():
    arg = dict(zip(argv[1:], argv[2:] + ['']))
    today = dt.date.fromisoformat(arg['--date']) if '--date' in arg else (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=8)).date()
    # each source: today's 00Z run if it is out (40+ versions read), else yesterday's; plus the run before it for "said twice"
    run = {}; data = {}
    for src in ('ecmwf', 'gefs'):
        need_n = 40 if src == 'ecmwf' else 25
        for off in (0, 1, 2):
            if (src, 'now') in data and (src, 'prev') in data: break
            try: M = members(src, today - off * day)
            except Exception: M = {}
            if len(M) < need_n: continue
            if (src, 'now') not in data: data[(src, 'now')] = M; run[src] = off
            else: data[(src, 'prev')] = M
        data.setdefault((src, 'now'), {}); data.setdefault((src, 'prev'), {}); run.setdefault(src, None)
    out = dict(read=str(today), run_days_old=run, versions={s: len(data[(s, 'now')]) for s in ('ecmwf', 'gefs')}, days=[])
    def sh(src, which, L, need):
        off = run[src]
        if off is None: return None
        n = L + off + (1 if which == 'prev' else 0)
        r = T.frac(data[(src, which)], n, 1.0, need) if data[(src, which)] else None
        return (round(r[0] * r[1]), r[1]) if r is not None and r[1] >= len(data[(src, which)]) * 0.8 else None
    def st(src, L):
        off = run[src]
        r = C.frac(data[(src, 'now')], L + off, 1.0, 'storm') if off is not None and data[(src, 'now')] else None
        return (round(r[0] * r[1]), r[1]) if r is not None else None
    best = ('none', None)
    order = ['none', 'WATCHING', 'LIKELY', 'GO']
    for L in range(1, 9):
        X = today + L * day
        row = dict(first_day=str(X), weekday=X.strftime('%a'), days_ahead=L, arrive=str(X - day), leave=str(X + 2 * day))
        fr = {}
        for src in ('ecmwf', 'gefs'):
            a, b, c, d = sh(src, 'now', L, C.MIN_IN), sh(src, 'prev', L, C.MIN_IN), sh(src, 'now', L, 5.0), sh(src, 'prev', L, 5.0)
            row[src] = dict(payoff=a, yesterday=b, payoff_5in=c, yesterday_5in=d, storm=st(src, L))
            fr[src] = dict(a=a[0] / a[1] if a else None, b=b[0] / b[1] if b else None, c=c[0] / c[1] if c else None, d=d[0] / d[1] if d else None)
        verdict = 'none'
        for level in ('GO', 'LIKELY', 'WATCHING'):
            for r in RULE[level.lower()]:
                if not (r['lead_min'] <= L <= r['lead_max']): continue
                ok = True
                for src in r.get('sources', ['ecmwf']):
                    now = fr[src]['c' if r['need'] >= 5 else 'a']; prev = fr[src]['d' if r['need'] >= 5 else 'b']
                    if now is None or now + 1e-9 < r['share']: ok = False
                    if r.get('twice') and (prev is None or prev + 1e-9 < r['share'] - 0.1): ok = False
                if ok: verdict = level; row['rule'] = r; break
            if verdict != 'none': break
        row['verdict'] = verdict
        bl = RULE['bail']
        row['bail_now'] = bool(L <= bl['days_before'] and fr['ecmwf']['a'] is not None and fr['ecmwf']['a'] < bl['share'])
        out['days'].append(row)
        if order.index(verdict) > order.index(best[0]): best = (verdict, row)
    out['verdict'] = best[0]; out['best'] = best[1]
    out['nws_snow_in_by_day'] = nws()
    print(json.dumps(out, indent=1))
    print('VERDICT:', best[0])
    if '--log' in argv:
        q = os.environ.get('STORM_Q', '/tmp/claude-0/s/812067163339/scratchpad/q2.sh')
        body = json.dumps(out).replace("'", "''")
        sql = f"insert into app_logs (level, message, data) values ('info', 'yose_storm_watch2: {best[0]}', '{body}'::jsonb) returning id"
        if os.path.exists(q): print(subprocess.run([q, sql], capture_output=True, text=True).stdout[:200])
        else:
            req = urllib.request.Request('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query', data=json.dumps({'query': sql}).encode(),
                                         headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ACCESS_TOKEN', 'sbp_' + '0' * 40)})
            print(urllib.request.urlopen(req, timeout=60).read()[:200])

if __name__ == '__main__':
    main()
