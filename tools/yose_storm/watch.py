#!/usr/bin/env python3
"""Yosemite storm watch, version 3 (23 Dec 2026): built around being IN the valley before the snow starts.
  python3 watch.py [--log] [--date YYYY-MM-DD]
Reads today's 00Z run (yesterday's if today's is not complete) of the ECMWF 50-version forecast (Google mirror of ECMWF open
data) and the NOAA GEFS 31-version forecast (AWS) at the grid point by Yosemite Valley. For each of the next 8 days it
counts the versions that call a payoff day (snow in the last reports and a dry late morning and afternoon) on that day or
the next, and reads when the forecast has the snow starting. Levels (rule.json "fly"; test: docs/tests/yose_storm_arrive_2026-12-23.md):
  FLY TOMORROW  9 in 10 versions of either forecast call 5 in+ then a dry day, tomorrow is dry and the snow starts the day after
  POSSIBLE      the same with 6 in 10: about a 4 in 10 bet once park closures are counted; Phil's call
  LATE          the storm is called but it starts today or tomorrow: too late to be in first
  HEADS-UP      half the versions call it and the snow is 3+ days off (or it sits just under the bar)
  WATCHING      a weaker signal (the older 3 in+ rules)
Versions that did not arrive are left out of the count (as in every test); a run is used when 8 in 10 arrived, and the
versions calling it must also be within 1 in 10 of the bar counted over the full set. Prints JSON, then a line
VERDICT: <level>, with a note in brackets when a run was late, missing or short. ERROR (exit code 2) = no forecast could
be read: NOT a quiet day. --log saves it in app_logs (message 'yose_storm_watch3: <verdict>').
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
RAWP = {}                                    # (source, run day, version) -> its 6-hour amounts, for the snow-day reading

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
    for k, m in M.items():
        for n in m.snow: m.snow[n] *= sc
        RAWP[(src, d, k)] = raw[k][0]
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

def alerts():
    """active NWS warnings for the valley (a blizzard or winter storm warning is when the park may close)"""
    try:
        req = urllib.request.Request('https://api.weather.gov/alerts/active?point=37.745,-119.59', headers={'User-Agent': 'storm-watch', 'Accept': 'application/geo+json'})
        f = json.load(urllib.request.urlopen(req, timeout=40))['features']
        return [dict(event=x['properties'].get('event'), starts=x['properties'].get('onset'), ends=x['properties'].get('ends')) for x in f]
    except Exception as e:
        return [{'error': str(e)[:80]}]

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
    out = dict(read=str(today), run_days_old=run, versions={s: len(data[s]) for s in ('ecmwf', 'gefs')}, versions_expected=NOMINAL, days=[])
    for src in ('ecmwf', 'gefs'):
        if run[src] is not None and len(data[src]) < NOMINAL[src]:
            NOTES.append(f'{src}: {len(data[src])} of {NOMINAL[src]} versions arrived; the missing ones are left out of the count')
    def sh(src, L, need):
        """(versions calling it, versions counted) for a payoff day L or L+1 days ahead. Versions that did not arrive are
        left out, as in every test; None when under 8 in 10 of the full set can be counted, or the day is beyond the run."""
        off = run[src]
        if off is None: return None
        n = L + off
        if n > 9: return None
        r = C.frac(data[src], n, 1.0, 'payoff', 2 if n + 1 <= 9 else 1, need)
        if r is None or r[1] < NOMINAL[src] * 0.8: return None
        return (round(r[0] * r[1]), r[1])
    def ok(src, x, share):
        """the bar: `share` of the versions counted, and no fewer than (share - 0.1) of the full set"""
        return x is not None and x[0] / x[1] + 1e-9 >= share and x[0] + 1e-9 >= (share - 0.1) * NOMINAL[src]
    def st(src, L):
        off = run[src]
        r = C.frac(data[src], L + off, 1.0, 'storm') if off is not None and data[src] else None
        return (round(r[0] * r[1]), r[1]) if r is not None else None
    def wet(src, n):
        """share of versions with a snow day n days from today (0 = today): 0.1 in+ of snow by the next morning's
        report, or over 1 mm between 10 AM and 4 PM. None = not covered."""
        off = run[src]
        if off is None: return None
        k = tot = 0; m_ = n + off
        for key, m in data[src].items():
            s = m.snow.get(m_ + 1); p = RAWP[(src, today - off * day, key)].get(m_ * 24 + 24)
            if s is None or p is None: continue
            tot += 1; k += (s >= 0.1 or p > 1.0)
        return k / tot if tot else None
    FLY = RULE['fly']; THR = FLY['snow_day_share']
    def storm_start(src, L):
        """days from today to the first forecast snow day of the storm before a clear day L days ahead (L itself if no
        snow day is called before it): the first of the unbroken snow days ending at the last one before the clear day"""
        e = None
        for n in (L - 1, L - 2, L):
            if n < 0 or n > 8: continue
            w = wet(src, n)
            if w is not None and w + 1e-9 >= THR: e = n; break
        if e is None: return L
        while e - 1 >= 0:
            w = wet(src, e - 1)
            if w is None or w + 1e-9 < THR: break
            e -= 1
        return e
    def storm_total(src, a, b):
        """median over the versions of the snow (in) in the reports of days a+1 .. b from today"""
        off = run[src]; v = []
        for m in data[src].values():
            x = [m.snow.get(n + off) for n in range(a + 1, b + 1)]
            if None not in x and x: v.append(sum(x))
        v.sort()
        return round(v[len(v) // 2], 1) if v else None
    best = ('none', None)
    order = ['none', 'WATCHING', 'LIKELY', 'GO']
    LEVELS = ['none', 'WATCHING', 'HEADS-UP', 'LATE', 'POSSIBLE', 'FLY TOMORROW']
    plan = {}
    for L in range(1, 9):
        X = today + L * day
        row = dict(first_day=str(X), weekday=X.strftime('%a'), days_ahead=L)
        fr = {}
        for src in ('ecmwf', 'gefs'):
            a, c = sh(src, L, C.MIN_IN), sh(src, L, 5.0)
            row[src] = dict(payoff=a, payoff_5in=c, storm=st(src, L), snow_day_share=None if wet(src, L) is None else round(wet(src, L), 2))
            fr[src] = dict(a=a, c=c)
        # the older signal levels, kept for the record and for WATCHING
        signal = 'none'
        for level in ('GO', 'LIKELY', 'WATCHING'):
            for r in RULE[level.lower()]:
                if not (r['lead_min'] <= L <= r['lead_max']): continue
                hit = [src for src in r.get('sources', ['ecmwf']) if ok(src, fr[src]['c' if r['need'] >= 5 else 'a'], r['share'])]
                if hit: signal = level; row['signal_by'] = hit; break
            if signal != 'none': break
        row['signal'] = signal
        # the fly-tomorrow reading, per forecast
        lv = 'WATCHING' if signal != 'none' else 'none'; why = None
        for src in ('ecmwf', 'gefs'):
            c = fr[src]['c']
            if c is None or L < 2: continue
            sf = storm_start(src, L); w1 = wet(src, 1); dry1 = w1 is not None and w1 + 1e-9 < THR
            timing = sf == 2 and dry1
            if FLY['lead_min'] <= L <= FLY['lead_max'] and timing and ok(src, c, FLY['strong']): l2 = 'FLY TOMORROW'
            elif FLY['lead_min'] <= L <= FLY['lead_max'] and timing and ok(src, c, FLY['possible']): l2 = 'POSSIBLE'
            elif ok(src, c, FLY['possible']) and (sf < 2 or (sf == 2 and not dry1)): l2 = 'LATE'
            elif FLY['lead_min'] <= L <= FLY['lead_max'] and ok(src, c, FLY['heads_up']): l2 = 'HEADS-UP'
            else: continue
            cand = dict(source=src, calling=c[0], counted=c[1], share=round(c[0] / c[1], 2), storm_starts=str(today + sf * day), storm_starts_in_days=sf,
                        tomorrow_dry=dry1, last_dry_day=str(today + (sf - 1) * day) if sf >= 1 else None, fly_tomorrow_morning=str(today + (sf - 2) * day) if sf >= 2 else None,
                        clear_day=str(X), stay_through=str(X + day), storm_snow_in=storm_total(src, sf, L))
            if l2 == 'POSSIBLE' and c[0] / c[1] + 1e-9 >= FLY['strong']:
                cand['short_run'] = f"{c[1]} of {NOMINAL[src]} versions arrived and {c[0]} of them call it: that clears the strong bar among those that arrived, but too few arrived to call FLY TOMORROW. Read the run again later."
                if cand['short_run'] not in NOTES: NOTES.append(f"{src}: " + cand['short_run'])
            if LEVELS.index(l2) > LEVELS.index(lv) or (l2 == lv and why is not None and cand['share'] > why['share'] + 1e-9): lv, why = l2, cand
        row['level'] = lv
        if why: row['why'] = why
        out['days'].append(row)
        k = (LEVELS.index(lv), why['share'] if why else 0)
        if lv != 'none' and (best[1] is None or k > best[2]): best = (lv, row, k)
    # where the snow stands, per forecast, for the next 9 days (for the message and for re-aiming once on site)
    out['snow_day_share'] = {src: [None if wet(src, n) is None else round(wet(src, n), 2) for n in range(0, 9)] for src in ('ecmwf', 'gefs')}
    status = 'ok'
    if run['ecmwf'] is None and run['gefs'] is None: status = 'ERROR'
    elif run['ecmwf'] is None or run['gefs'] is None or run['ecmwf'] or run['gefs'] or any(run[s] is not None and len(data[s]) < NOMINAL[s] for s in run): status = 'partial'
    out['status'] = status; out['notes'] = NOTES
    out['verdict'] = best[0] if status != 'ERROR' else 'ERROR'; out['best'] = best[1]
    out['nws_snow_in_by_day'] = nws(); out['nws_alerts'] = alerts()
    print(json.dumps(out, indent=1))
    tail = '' if status == 'ok' else ' (' + '; '.join(NOTES)[:300] + ')'
    print('VERDICT:', out['verdict'] + tail)
    if '--log' in argv:
        q = os.environ.get('STORM_Q', '/tmp/claude-0/s/812067163339/scratchpad/q2.sh')
        body = json.dumps(out).replace("'", "''")
        sql = f"insert into app_logs (level, message, data) values ('{'info' if status == 'ok' else 'warn'}', 'yose_storm_watch3: {out['verdict']}', '{body}'::jsonb) returning id"
        if os.path.exists(q): print(subprocess.run([q, sql], capture_output=True, text=True).stdout[:200])
        else:
            req = urllib.request.Request('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query', data=json.dumps({'query': sql}).encode(),
                                         headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ACCESS_TOKEN', 'sbp_' + '0' * 40)})
            print(urllib.request.urlopen(req, timeout=60).read()[:200])
    if status == 'ERROR': sys.exit(2)

if __name__ == '__main__':
    main()
