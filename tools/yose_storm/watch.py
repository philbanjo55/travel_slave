#!/usr/bin/env python3
"""Yosemite storm watch, version 3 (23 Dec 2026): built around being IN the valley before the snow starts.
  python3 watch.py [--log] [--date YYYY-MM-DD]
Reads today's 00Z run (yesterday's if today's is not complete) of the ECMWF 50-version forecast (Google mirror of ECMWF open
data) and the NOAA GEFS 31-version forecast (AWS) at the grid point by Yosemite Valley. For each of the next 8 days it
counts the versions that call a payoff day (snow in the last reports and a dry late morning and afternoon) on that day or
the next, and reads when the forecast has the snow starting. Levels (rule.json "fly"; test: docs/tests/yose_storm_arrive_2026-12-23.md):
  FLY TOMORROW  9 in 10 versions of either forecast call 5 in+ then a dry day, tomorrow is dry and the snow starts the day after
  POSSIBLE      the same with 6 in 10: about a 4 in 10 bet once park closures are counted; Phil's call
  HEADS-UP      half the versions call it and the snow is 3 or more days off: the fly-tomorrow morning is still ahead
  LATE          the storm is called but it starts today or tomorrow: too late to be in first
  UNDER THE BAR the snow starts within 2 days and only 5 to 6 in 10 versions call it
  WATCHING      a weaker signal (the older 3 in+ rules)
Every call carries a rain-risk reading (how warm the storm is) and the output a closure-risk level (Weather Service
warnings and the forecast's own 3-day snow). --afternoon reads the 12 UTC runs instead (ready about 12:30 PM Eastern)
on a day whose morning read was FLY TOMORROW, POSSIBLE or UNDER THE BAR: information only, never a cancel.
With --log it also reads its own earlier calls, so the mornings after a FLY TOMORROW it reports how that storm is
tracking (`earlier_call`, `tracking`) instead of calling it late.
Versions that did not arrive are left out of the count (as in every test); a run is used when 8 in 10 arrived, and the
versions calling it must also be within 1 in 10 of the bar counted over the full set. Prints JSON, then a line
VERDICT: <level>, with a note in brackets when a run was late, missing or short. ERROR (exit code 2) = no forecast could
be read: NOT a quiet day. --log saves it in app_logs (message 'yose_storm_watch3: <verdict>').
Needs: pip install eccodes. Hosts: storage.googleapis.com, noaa-gefs-pds.s3.amazonaws.com, api.weather.gov (optional)."""
import sys, os, json, signal as _signal, datetime as dt, subprocess, urllib.request, urllib.error, traceback
here = os.path.dirname(os.path.abspath(__file__))
sys.argv, argv = [sys.argv[0], 'x'], sys.argv
day = dt.timedelta(days=1)
NOMINAL = {'ecmwf': 50, 'gefs': 31}          # versions in a full run (ECMWF dropped its control run on 13 May 2026)
NEED_N = {'ecmwf': 40, 'gefs': 25}           # 80% of them, as in the test
NOTES = []
RAWP = {}                                    # (source, run day, version) -> its 6-hour amounts, for the snow-day reading
RAWT = {}                                    # (source, run day, version) -> its 850 hPa temperatures, for the rain-risk reading
CYC = 0                                      # 0 = the morning read (00 UTC runs); 12 = the afternoon read (12 UTC runs)
LEVELS = ['none', 'WATCHING', 'UNDER THE BAR', 'LATE', 'HEADS-UP', 'POSSIBLE', 'FLY TOMORROW']     # the printed verdict can also be TRACKING, AFTERNOON READ or ERROR
class Deadline(BaseException):
    """the run took too long: must end the run, so it is not an ordinary Exception a retry loop could swallow"""

C = F = RULE = None
PROBE = True                                 # tests on stored days switch the host check off
DEADLINE_S = 1500                            # no run may hang: past this it ends as ERROR

def setup():
    """imports that can fail (station files, eccodes) happen here, inside the error net"""
    global C, F, RULE
    if RULE is not None: return
    import chase, ens_fetch
    import eccodes                              # named in the error if it is missing (else it looks like "nothing uploaded")
    C, F = chase, ens_fetch
    RULE = json.load(open(os.path.join(here, 'rule.json')))

def note(text, first=False):
    if text not in NOTES: NOTES.insert(0, text) if first else NOTES.append(text)

def probe(src, d):
    """is the run of day d on the host? 'ok', 'not uploaded', or raises when the host itself cannot be reached"""
    init = d.strftime('%Y%m%d'); c = '%02d' % CYC
    urls = ([f'{F.EC}/{init}/{c}z/{p}/enfo/{init}{c}0000-240h-enfo-ef.index' for p in ('ifs/0p25', '0p4-beta', 'ifs/0p4-beta')] if src == 'ecmwf'
            else [f'{F.GE}/gefs.{init}/{c}/atmos/pgrb2ap5/gep30.t{c}z.pgrb2a.0p50.f240.idx'])
    last = None
    for u in urls:
        for k in (1, 2):
            try:
                req = urllib.request.Request(u, headers={'Range': 'bytes=0-99'})
                with urllib.request.urlopen(req, timeout=25) as r: r.read()
                return 'ok'
            except urllib.error.HTTPError as e:
                if e.code == 404: last = 'not uploaded'; break
                last = e
            except Exception as e: last = e
    if last == 'not uploaded': return last
    raise RuntimeError(f'host not reachable ({type(last).__name__}: {str(last)[:60]})')

def members(src, d):
    """one run -> ({version: Member}, versions read). A version counts only when its snow and its dry test can be worked
    out for every day 1 to 8 (every 6-hour amount to hour 216 and a temperature within 6 h of each: checker, 23 Dec 2026).
    Values are rounded as the stored test files are."""
    fetch = F.ecmwf_day if src == 'ecmwf' else F.gefs_day
    if PROBE and probe(src, d) == 'not uploaded': raise LookupError('the last file of this run is not on the host yet')
    raw = {}; M = {}
    for attempt in (1, 2):
        for mem, kind, h, v in (fetch(d) if CYC == 0 else fetch(d, CYC)):
            v = round(float(v), 2); h = int(h) + CYC          # a 12 UTC run is read on the same local days as the morning run: every hour + 12
            if kind == 'p' and not (0 <= v < 400): raise ValueError(f'{src} {d}: 6-hour precipitation {v} mm is not a sane value')
            if kind == 't' and not (220 < v < 320): raise ValueError(f'{src} {d}: 850 hPa temperature {v} K is not a sane value')
            m = raw.setdefault(str(mem), ({}, {})); m[0 if kind == 'p' else 1][int(h)] = v
        M = {}
        for k, (P, Tt) in raw.items():
            m = C.Member(P, Tt)
            if all(n in m.snow and n in m.dry for n in range(1, 9)): M[k] = m
        if len(M) >= NOMINAL[src] or not raw: break
    sc = RULE['scale'][src]
    for k, m in M.items():
        for n in m.snow: m.snow[n] *= sc
        RAWP[(src, d, k)] = raw[k][0]; RAWT[(src, d, k)] = raw[k][1]
    return M, len(raw)

def http_json(url, data=None, headers=None, timeout=40):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    return json.load(urllib.request.urlopen(req, timeout=timeout))

def nws():
    try:
        p = http_json('https://api.weather.gov/gridpoints/HNX/67,143', headers={'User-Agent': 'storm-watch', 'Accept': 'application/geo+json'})['properties']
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
        f = http_json('https://api.weather.gov/alerts/active?point=37.745,-119.59', headers={'User-Agent': 'storm-watch', 'Accept': 'application/geo+json'})['features']
        return [dict(event=x['properties'].get('event'), starts=x['properties'].get('onset'), ends=x['properties'].get('ends')) for x in f]
    except Exception as e:
        return [{'error': str(e)[:80]}]

def nbm(today):
    """the Weather Service's blended forecast (NBM) read at the valley, as information: its own snow on the valley
    floor, storm start and dry day. A separate process with a time limit; any failure is a note, never an error."""
    try:
        r = subprocess.run([sys.executable, os.path.join(here, 'nbm_read.py'), str(today), '--watch'], capture_output=True, text=True, timeout=240)
        line = [x for x in r.stdout.splitlines() if x.startswith('{')]
        if r.returncode != 0 or not line: return dict(error=(r.stderr.strip().splitlines() or ['no output'])[-1][:160])
        return json.loads(line[-1])
    except Exception as e:
        return dict(error=str(e)[:160])

def sql(q):
    """run SQL: through the script named in STORM_Q when set, else the Management API (the network adds the token)"""
    s = os.environ.get('STORM_Q')
    if s:
        r = subprocess.run([s, q], capture_output=True, text=True, timeout=90)
        if r.returncode != 0: raise RuntimeError('sql helper failed: ' + (r.stderr or r.stdout)[:120])
        return json.loads(r.stdout)
    return http_json('https://api.supabase.com/v1/projects/ohshrzlvvxyovcjmdajc/database/query', data=json.dumps({'query': q}).encode(),
                     headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + os.environ.get('SUPABASE_ACCESS_TOKEN', 'sbp_' + '0' * 40)}, timeout=60)

def earlier_calls(today):
    """FLY TOMORROW / POSSIBLE calls this watcher logged in the last 12 days: [{read, level, fly_on, clear_day, stay_through}]"""
    try:
        r = sql("select data->>'read' as read, data->>'verdict' as level, data->'best'->'why' as why from app_logs where message like 'yose_storm_watch3:%' "
                "and created_at > now() - interval '12 days' and data->>'verdict' in ('FLY TOMORROW', 'POSSIBLE') order by created_at")
        out = []
        for x in r:
            w = x['why'] if isinstance(x['why'], dict) else json.loads(x['why'] or '{}')
            if x['read'] and x['read'] < str(today): out.append(dict(read=x['read'], level=x['level'], source=w.get('source'), fly_on=w.get('fly_on'), clear_day=w.get('clear_day_most_likely') or w.get('clear_day'), stay_through=w.get('stay_through')))
        return out
    except Exception as e:
        note('could not read earlier calls: ' + str(e)[:80]); return []

def main():
    setup()
    if hasattr(_signal, 'SIGALRM') and '--date' not in argv:
        def _late(*a): raise Deadline(f'the run took over {DEADLINE_S // 60} minutes (a forecast host is probably hanging)')
        _signal.signal(_signal.SIGALRM, _late); _signal.alarm(DEADLINE_S)
    arg = dict(zip(argv[1:], argv[2:] + ['']))
    now = dt.datetime.now(dt.timezone.utc)
    today = dt.date.fromisoformat(arg['--date']) if '--date' in arg else (now - dt.timedelta(hours=8)).date()
    global CYC
    CYC = 12 if '--afternoon' in argv else 0
    morning = None
    if CYC == 12:
        try:
            r = sql(f"select data from app_logs where message like 'yose_storm_watch3:%' and data->>'read' = '{today}' order by created_at desc limit 1")
            morning = (r[0]['data'] if isinstance(r[0]['data'], dict) else json.loads(r[0]['data'])) if r else None
        except Exception as e:
            note('could not read this morning\'s row: ' + str(e)[:80])
        mv = (morning or {}).get('verdict')
        if morning is None or mv == 'ERROR':
            print(json.dumps(dict(read=str(today), afternoon='morning read missing', morning_verdict=mv, notes=NOTES), indent=1))
            print('VERDICT: AFTERNOON morning read missing' + (' (no row today)' if morning is None else ' (it ended in ERROR)'))
            return
        if mv not in ('FLY TOMORROW', 'POSSIBLE', 'UNDER THE BAR'):
            print(json.dumps(dict(read=str(today), afternoon='not needed', morning_verdict=mv, notes=NOTES), indent=1))
            print('VERDICT: AFTERNOON not needed')
            return
    # each source: today's run if it is complete (80% of its versions, every step to hour 216), else yesterday's (morning read only)
    run = {}; data = {}
    for src in ('ecmwf', 'gefs'):
        fails = []
        for off in ((0, 1) if CYC == 0 else (0,)):
            try: M, n_raw = members(src, today - off * day)
            except Exception as e:
                M, n_raw = {}, 0; fails.append(f'{today - off * day}: {str(e)[:90]}'); continue
            if len(M) < NEED_N[src]:
                fails.append(f'{today - off * day}: {len(M)} complete versions of {n_raw} read'); continue
            data[src] = M; run[src] = off
            if off: note(f'{src}: the run of {today} is not complete yet ({fails[0].split(": ", 1)[1]}), so the run of {today - day} is read', first=True)
            if len(M) < NOMINAL[src]: note(f'{src}: {len(M)} of {NOMINAL[src]} versions arrived; the missing ones are left out of the count', first=True)
            break
        if src not in data:
            data[src] = {}; run[src] = None; note(f'{src} could not be read ({"; ".join(fails)}; {NOMINAL[src]} versions expected)')
    age = {s: None if run[s] is None else round((now - dt.datetime.combine(today - run[s] * day, dt.time(CYC), dt.timezone.utc)).total_seconds() / 3600) for s in run} if '--date' not in arg else None
    if age:
        for s, a in age.items():
            if a is not None and a > 30: note(f'{s}: the run read is {a} hours old', first=True)
    SHORT = []
    out = dict(generated_at=now.strftime('%Y-%m-%d %H:%M UTC'), read=str(today), run_days_old=run, run_age_hours=age, versions={s: len(data[s]) for s in ('ecmwf', 'gefs')}, versions_expected=dict(NOMINAL), days=[])
    def sh(src, L, need):
        """(versions calling it, versions counted) for a payoff day L or L+1 days ahead. Versions that did not arrive are
        left out, as in every test; None when under 8 in 10 of the full set can be counted, or the day is beyond what
        the test read (day 8 of the run)."""
        off = run[src]
        if off is None: return None
        n = L + off
        if n > 8: return None
        r = C.frac(data[src], n, 1.0, 'payoff', 2, need)
        if r is None or r[1] < len(data[src]):
            SHORT.append(src); note(f'{src}: only {0 if r is None else r[1]} of the {len(data[src])} versions read reach {today + (L + 1) * day}, so that day is {"not judged" if r is None or r[1] < NOMINAL[src] * 0.8 else "judged on fewer versions"}')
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
    FLY = RULE['fly']; THR = FLY['snow_day_share']; NEED = float(FLY['need'])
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
            if x and None not in x: v.append(sum(x))
        v.sort()
        return round(v[len(v) // 2], 1) if v else None
    def which_day(src, L):
        """of the versions calling it: (payoff already on the day L ahead, payoff only on the day after)"""
        off = run[src]; a = b = 0
        for m in data[src].values():
            h1 = C.member_hit(m, L + off, 1.0, NEED); h2 = C.member_hit(m, L + off + 1, 1.0, NEED)
            if h1: a += 1
            elif h2: b += 1
        return a, b
    def med_snow(src, L):
        off = run[src]
        if off is None: return None
        v = sorted(m.snow[L + off] for m in data[src].values() if (L + off) in m.snow)
        return round(v[len(v) // 2], 1) if v else None
    SHIFT = {}
    def shifted(src, L, dc):
        """(versions calling it, versions counted) if every temperature were dc degrees warmer: how near the rain / snow line the call sits"""
        off = run[src]
        if off is None or L + off > 8: return None
        if (src, dc) not in SHIFT:
            sc = RULE['scale'][src]; M = {}
            for key in data[src]:
                m = C.Member(RAWP[(src, today - off * day, key)], {h: t + dc for h, t in RAWT[(src, today - off * day, key)].items()})
                for n in m.snow: m.snow[n] *= sc
                M[key] = m
            SHIFT[(src, dc)] = M
        r = C.frac(SHIFT[(src, dc)], L + off, 1.0, 'payoff', 2, NEED)
        return None if r is None else (round(r[0] * r[1]), r[1])
    def rain_risk(src, L):
        """how warm the storm is: the water-weighted 850 hPa temperature over the three reports ending on the clear day
        (middle version), and how many versions run warmer than +1.5 C (above that, storms gave real snow about 1 time in 3)"""
        off = run[src]; n = L + off; tw = []
        for key, m in data[src].items():
            P = RAWP[(src, today - off * day, key)]; T = RAWT[(src, today - off * day, key)]; sp = st_ = 0.0
            for j in (n - 2, n - 1, n):
                for h in (j * 24, j * 24 + 6, j * 24 + 12, j * 24 + 18):
                    p = P.get(h); t = C.t_at(T, h)
                    if p and t is not None: sp += p; st_ += p * (t - 273.15)
            if sp >= 1.0: tw.append(st_ / sp)
        if not tw: return None
        tw.sort(); warm = sum(1 for x in tw if x > RR['warm_c']); med = tw[len(tw) // 2]
        level = 'high' if med > RR['warm_c'] or warm >= 0.5 * len(tw) else 'some' if warm >= 0.2 * len(tw) else 'low'
        return dict(level=level, storm_temp_c=round(med, 1), versions_too_warm=warm, counted=len(tw))
    def snow3(src):
        """the middle version's largest 3-day snow on the valley floor in the days ahead (in)"""
        off = run[src]
        if off is None: return None
        v = []
        for m in data[src].values():
            b = [sum(m.snow[k] for k in (n, n + 1, n + 2)) for n in range(1 + off, 8) if all(k in m.snow for k in (n, n + 1, n + 2))]
            if b: v.append(max(b))
        v.sort()
        return round(v[len(v) // 2], 1) if v else None
    def day_kind(src, n):
        """what the forecast puts on day n (0 = today): 'real snow' (1 in+ in the next morning's report in half the
        versions), 'dusting' (0.1 in+ in half of them, but not an inch), 'rain' (a wet day by the watcher's test with
        under half the versions giving any snow), 'dry'. None = not covered. (As tested: studies/snow_start.)"""
        off = run[src]
        if off is None: return None
        v = [m.snow.get(n + off + 1) for m in data[src].values()]; v = [x for x in v if x is not None]
        if not v: return None
        if sum(x + 1e-9 >= 1.0 for x in v) / len(v) + 1e-9 >= 0.5: return 'real snow'
        if sum(x + 1e-9 >= 0.1 for x in v) / len(v) + 1e-9 >= 0.5: return 'dusting'
        ws = wet(src, n)
        return 'rain' if ws is not None and ws + 1e-9 >= THR else 'dry'
    def real_snow_start(src, L):
        """days from today to the first day of real snow of the storm before a clear day L days ahead (None if none)"""
        e = next((n for n in (L - 1, L - 2, L) if 0 <= n <= 8 and day_kind(src, n) == 'real snow'), None)
        if e is None: return None
        while e - 1 >= 0 and day_kind(src, e - 1) == 'real snow': e -= 1
        return e
    def long_spell(src):
        """the long-snowy-spell reading (information only): share of versions with `inches` or more on the valley floor
        in the reports of the `days` days from the day after tomorrow, with tomorrow dry and snow the day after"""
        off = run[src]
        if off is None or not data[src]: return None
        N_, K_ = float(LS['inches']), int(LS['days']); k = tot = 0; vals = []
        for m in data[src].values():
            v = [m.snow.get(n + off) for n in range(2, K_ + 2)]
            if None in v: continue
            s_ = sum(v); tot += 1; k += s_ + 1e-9 >= N_; vals.append(s_)
        if not tot or tot < 0.8 * NOMINAL[src]: return None
        vals.sort(); w1, w2 = wet(src, 1), wet(src, 2)
        dry1 = w1 is not None and w1 + 1e-9 < THR; snow2 = w2 is not None and w2 + 1e-9 >= THR
        return dict(source=src, versions=k, counted=tot, share=round(k / tot, 2), inches=N_, days=K_, middle_version_in=round(vals[len(vals) // 2], 1),
                    tomorrow_dry=dry1, snow_the_day_after=snow2, fires=bool(k / tot + 1e-9 >= LS['share'] and dry1 and snow2))
    RR = RULE['rain_risk']; CL = RULE['closure']; LS = RULE['long_spell']; SEASON = RULE['season']
    best = ('none', None, (0, 0.0)); calls = {}
    for L in range(1, 9):
        X = today + L * day
        row = dict(first_day=str(X), weekday=X.strftime('%a'), days_ahead=L)
        fr = {}
        for src in ('ecmwf', 'gefs'):
            a, c = sh(src, L, C.MIN_IN), sh(src, L, NEED)
            w = wet(src, L)
            row[src] = dict(payoff=a, payoff_5in=c, storm=st(src, L), wet_day_share=None if w is None else round(w, 2), median_new_snow_in=med_snow(src, L))
            fr[src] = dict(a=a, c=c)
        # the older signal levels, kept for the record and for WATCHING
        signal = 'none'
        for level in ('GO', 'LIKELY', 'WATCHING'):
            for r in RULE[level.lower()]:
                if not (r['lead_min'] <= L <= r['lead_max']): continue
                hit = [src for src in r.get('sources', ['ecmwf']) if ok(src, fr[src]['c' if r['need'] >= 5 else 'a'], r['share'])]
                if hit: signal = level; row['signal_by'] = hit; break
            if signal != 'none': break
        row['older_signal'] = {'GO': 'strong', 'LIKELY': 'medium', 'WATCHING': 'weak', 'none': 'none'}[signal]
        # the fly-tomorrow reading, per forecast
        lv = 'WATCHING' if signal != 'none' else 'none'; why = None; key = (LEVELS.index(lv), 0.0)
        per = {}
        for src in ('ecmwf', 'gefs'):
            c = fr[src]['c']
            if c is None or L < 2: continue
            sf = storm_start(src, L); w1 = wet(src, 1); dry1 = w1 is not None and w1 + 1e-9 < THR
            timing = sf == 2 and dry1; inwin = FLY['lead_min'] <= L <= FLY['lead_max']
            if inwin and timing and ok(src, c, FLY['strong']): l2 = 'FLY TOMORROW'
            elif inwin and timing and ok(src, c, FLY['possible']): l2 = 'POSSIBLE'
            elif ok(src, c, FLY['possible']) and (sf < 2 or (sf == 2 and not dry1)): l2 = 'LATE'
            elif inwin and ok(src, c, FLY['heads_up']): l2 = 'HEADS-UP' if sf >= 3 else 'UNDER THE BAR'
            else: l2 = None
            per[src] = dict(level=l2, c=c, sf=sf, dry1=dry1, w1=w1)
        for src, p in per.items():
            l2, c, sf, dry1 = p['level'], p['c'], p['sf'], p['dry1']
            if l2 is None: continue
            other = 'gefs' if src == 'ecmwf' else 'ecmwf'; o = per.get(other); oc = fr[other]['c']; on, later = which_day(src, L)
            likely = X if on >= later else X + day
            bar = next((k for k in range(c[1] + 1) if ok(src, (k, c[1]), FLY['strong'])), None)
            wc = shifted(src, L, +1.0); cc = shifted(src, L, -1.0)
            cand = dict(source=src, led_by='the American forecast' if src == 'gefs' else 'the European forecast',
                        calling=c[0], counted=c[1], expected=NOMINAL[src], share=round(c[0] / c[1], 3),
                        strong_bar=bar, above_strong_bar=None if bar is None else c[0] - bar,
                        if_1c_warmer=wc, if_1c_colder=cc,
                        other_forecast=dict(source=other, calling=None if oc is None else oc[0], counted=None if oc is None else oc[1],
                                            level=None if o is None else o['level'],
                                            storm_starts=None if o is None or o['sf'] == 0 else str(today + o['sf'] * day), storm_under_way=None if o is None else o['sf'] == 0,
                                            wet_tomorrow_share=None if o is None or o['w1'] is None else round(o['w1'], 2),
                                            would_fly_on=None if o is None or o['sf'] < 1 else str(today + (o['sf'] - 1) * day)),
                        storm_under_way=sf == 0, storm_starts=None if sf == 0 else str(today + sf * day), storm_starts_in_days=sf, tomorrow_dry=dry1,
                        last_dry_day=str(today + (sf - 1) * day) if sf >= 1 else None,
                        decision_morning=str(today + (sf - 2) * day) if sf >= 2 else None,
                        fly_on=str(today + day) if l2 in ('FLY TOMORROW', 'POSSIBLE') else (str(today + (sf - 1) * day) if sf >= 3 else None),
                        clear_day_window=[str(X), str(X + day)], clear_day_most_likely=str(likely), versions_clear_on_first_day=on, versions_clear_only_the_day_after=later,
                        stay_through=str(X + day), fly_home_from=str(X + 2 * day), spare_day=str(X + 2 * day), storm_snow_in=storm_total(src, sf, L if on >= later else L + 1))
            if l2 in ('FLY TOMORROW', 'POSSIBLE'):
                cand['track_record'] = FLY['track_record']['gefs' if src == 'gefs' else 'ecmwf_only' if (o is None or o['level'] not in ('FLY TOMORROW', 'POSSIBLE')) else 'ecmwf_with_gefs']
                # the other forecast puts the snow on the travel day or earlier: say so, never hide it behind a count
                if o is not None and ((o['w1'] is not None and o['w1'] + 1e-9 >= THR) or (o['level'] == 'LATE')):
                    cand['timing_conflict'] = f"the {'European' if other == 'ecmwf' else 'American'} forecast has snow or rain tomorrow, the travel day ({round((o['w1'] or 0) * 100)}% of its versions)"
                if wc is not None and not ok(src, wc, FLY['strong' if l2 == 'FLY TOMORROW' else 'possible']):
                    cand['temperature_edge'] = f"1 C warmer and the count is {wc[0]} of {wc[1]}, under this level's bar: the storm sits near the rain / snow line"
            if l2 == 'FLY TOMORROW' and c[1] < NOMINAL[src]:
                # some versions did not arrive: would the call stand if every missing one said no?
                cand['if_missing_all_no'] = dict(missing=NOMINAL[src] - c[1], calling=c[0], of=NOMINAL[src], still_a_fly_call=bool(c[0] / NOMINAL[src] + 1e-9 >= FLY['strong']))
            if l2 == 'LATE':
                # which kind of late (Phil, 24 Dec 2026: "ya add the fly today option"): when the forecast has the storm
                # starting TOMORROW, a flight today was at the gate before any snow on the floor every time in the record
                if sf == 1:
                    cand['late_kind'] = 'storm starts tomorrow'
                    cand['fly_today'] = dict(fly_on=str(today), be_at_the_gate_by=str(today + day) + ' late morning',
                                             grade='strong' if ok(src, c, FLY['strong']) else 'possible', tested=FLY['fly_today'])
                else:
                    cand['late_kind'] = 'storm under way'
                # late only by rain or a dusting: no real snow today or tomorrow, the real snow starts the day after
                k0, k1, rs = day_kind(src, 0), day_kind(src, 1), real_snow_start(src, L)
                if rs == 2 and k0 in ('dry', 'rain', 'dusting') and k1 in ('rain', 'dusting'):
                    by = 'dusting' if 'dusting' in (k0, k1) else 'rain'
                    cand['early_weather'] = dict(today=k0, tomorrow=k1, real_snow_starts=str(today + rs * day), late_only_by=by,
                                                 would_be_if_it_did_not_count='strong' if ok(src, c, FLY['strong']) else 'possible',
                                                 fly_tomorrow_arrives=str(today + day), tested=FLY['early_weather'])
            cand['rain_risk'] = rain_risk(src, L)
            if l2 == 'POSSIBLE' and c[0] / c[1] + 1e-9 >= FLY['strong']:
                cand['short_run'] = f"{c[1]} of {NOMINAL[src]} versions arrived and {c[0]} of them call the clear day of {X}: that clears the strong bar among those that arrived, but too few arrived to call FLY TOMORROW. Read the run again later."
                note(f'{src}: ' + cand['short_run'], first=True)
            k2 = (LEVELS.index(l2), c[0] / c[1])
            if k2 > key: lv, why, key = l2, cand, k2
        row['level'] = lv
        if why: row['why'] = why
        out['days'].append(row)
        if lv != 'none' and key > best[2]: best = (lv, row, key)
        if why:                                       # one entry per storm (by its start day): the strongest reading of it
            ck = why['storm_starts'] or 'now'
            if ck not in calls or key > calls[ck][0]: calls[ck] = (key, dict(level=lv, first_day=str(X), **why))
    out['calls'] = [v[1] for k, v in sorted(calls.items(), key=lambda kv: (-kv[1][0][0], -kv[1][0][1]))]
    # where the snow stands, per forecast, for the next 9 days
    out['wet_day_share_by_date'] = {src: {str(today + n * day): (None if wet(src, n) is None else round(wet(src, n), 2)) for n in range(0, 9)} for src in ('ecmwf', 'gefs')}
    out['legend'] = dict(
        days="one row per possible first clear day. payoff = [versions with 3 in+ of new snow and a dry late morning and afternoon on that day or the next, versions counted]; payoff_5in = the same with 5 in+; storm = versions with 3 in+ whether or not it clears; wet_day_share = share of versions with snow or rain that day; median_new_snow_in = the middle version's new snow in that morning's report; older_signal = the pre-23-Dec levels, for the record only, never an instruction",
        tracking="for the mornings after a call: next_payoff_day = the nearest day half the versions of a forecast give 3 in+ of NEW snow and a dry day (snow already on the ground is not counted, so it goes quiet once the storm has mostly fallen); first_dry_day_after_snow = per forecast, the first day, right after a snow or rain day, on which at least half the versions have a dry late morning and afternoon: the clear morning to aim at",
        why="source = the forecast that calls it (ecmwf = European, gefs = American); calling / counted / expected = versions calling it, versions that arrived, versions in a full run; other_forecast = the other forecast's count for the same day; fly_on = the day to travel; storm_starts = first forecast snow day; clear_day_window = the two days the count covers and clear_day_most_likely = the one most calling versions have it (aim at that one); strong_bar / above_strong_bar = versions needed for a strong call and how far above; if_1c_warmer / if_1c_colder = the count if every temperature were 1 C warmer or colder; other_forecast = what the other forecast says about the same day, with its own storm start; timing_conflict and temperature_edge are warnings; on a LATE call late_kind says whether the storm starts tomorrow or is under way, and fly_today (only when it starts tomorrow) is the option to fly TODAY; stay_through = the last day of the clear-day window (in the test the prize fell on that last day 6 times of 8); fly_home_from = the first day to leave; spare_day = one more day to keep free if the checkout and flight can flex",
        levels=FLY.get('odds'))
    # the next clear morning with fresh snow the forecast shows now (for re-aiming once on the way or on site)
    trk = None
    for row in out['days']:
        for src in ('ecmwf', 'gefs'):
            a = row[src]['payoff']
            if a and a[0] / a[1] + 1e-9 >= 0.5 and (trk is None or row['days_ahead'] < trk['days_ahead']):
                trk = dict(first_day=row['first_day'], days_ahead=row['days_ahead'], source=src, calling=a[0], counted=a[1], calling_5in=row[src]['payoff_5in'])
    # and, since snow that has already fallen is outside the forecast, the first forecast dry day that follows a snow day
    clr = {}
    for src in ('ecmwf', 'gefs'):
        off = run[src]
        if off is None: continue
        for n in range(1, 9):
            v = [m.dry[n + off] for m in data[src].values() if (n + off) in m.dry]; w0 = wet(src, n - 1)
            if v and w0 is not None and w0 + 1e-9 >= THR and sum(v) / len(v) + 1e-9 >= 0.5:
                clr[src] = dict(day=str(today + n * day), versions_dry=sum(v), counted=len(v)); break
    out['tracking'] = dict(next_payoff_day=trk, first_dry_day_after_snow=clr or None)
    if CYC == 0 and ('--log' in argv or '--earlier' in argv):
        ec = earlier_calls(today); out['earlier_calls'] = ec
        live = [c for c in ec if c.get('stay_through') and dt.date.fromisoformat(c['stay_through']) + 3 * day >= today]
        if live: out['earlier_call'] = live[-1]
    status = 'ok'
    if run['ecmwf'] is None and run['gefs'] is None: status = 'ERROR'
    elif run['ecmwf'] is None or run['gefs'] is None or run['ecmwf'] or run['gefs'] or any(run[s] is not None and len(data[s]) < NOMINAL[s] for s in run) or SHORT: status = 'partial'
    # a misread download would look like a quiet day: the two forecasts' total water over the run must be of the same order
    tot = {}
    for s_ in ('ecmwf', 'gefs'):
        if run[s_] is None: continue
        v = sorted(sum(x for h, x in RAWP[(s_, today - run[s_] * day, k)].items() if 24 + CYC <= h <= 216) for k in data[s_])
        tot[s_] = v[len(v) // 2]
    out['total_water_mm_to_day_9'] = {k: round(x, 1) for k, x in tot.items()}
    suspect = None
    if len(tot) == 2:
        lo, hi = sorted(tot, key=tot.get)
        if tot[hi] >= 15 and tot[lo] < 0.2 * tot[hi]: suspect = f"the {'European' if lo == 'ecmwf' else 'American'} forecast reads {tot[lo]:.0f} mm of water over the next 9 days against {tot[hi]:.0f} mm in the other: one of the two may be misread"
    if suspect: note(suspect, first=True); status = 'partial' if status == 'ok' else status
    out['status'] = status; out['notes'] = NOTES
    out['degraded'] = ([suspect] if suspect else []) + ([f"{'European' if s_ == 'ecmwf' else 'American'} forecast " + ('could not be read' if run[s_] is None else 'is a day old' if run[s_] else f'is short ({len(data[s_])} of {NOMINAL[s_]} versions)')
                       for s_ in ('ecmwf', 'gefs') if run[s_] is None or run[s_] or len(data[s_]) < NOMINAL[s_]])
    out['degraded_items'] = ([dict(forecast='both', problem='suspect')] if suspect else []) + [
        dict(forecast='European' if s_ == 'ecmwf' else 'American', problem='missing' if run[s_] is None else 'a day old' if run[s_] else 'short', versions=len(data[s_]), expected=NOMINAL[s_])
        for s_ in ('ecmwf', 'gefs') if run[s_] is None or run[s_] or len(data[s_]) < NOMINAL[s_]]
    out['reread_advised'] = bool(out['degraded']) and status != 'ERROR'
    if run['gefs'] is None or run['gefs'] or (run['gefs'] is not None and len(data['gefs']) < NOMINAL['gefs']):
        out['american_forecast_degraded'] = FLY['american_degraded']
    out['verdict'] = best[0] if status != 'ERROR' else 'ERROR'; out['best'] = best[1]
    if CYC == 0 and status != 'ERROR' and out.get('earlier_call') and out['verdict'] not in ('FLY TOMORROW', 'POSSIBLE'):
        out['forecast_level_today'] = out['verdict']; out['verdict'] = 'TRACKING'     # the mornings after a call: never LATE or quiet
    if CYC == 12 and status != 'ERROR': out['forecast_level_on_this_run'] = out['verdict']; out['verdict'] = 'AFTERNOON READ'
    out['nws_snow_in_by_day'] = nws(); out['nws_alerts'] = alerts()
    out['nws_note'] = 'Weather Service numbers are for a grid cell about 800 ft above the valley floor: they read high for the floor, and a missing day means under 0.1 in or not covered'
    if 'error' in out['nws_snow_in_by_day']: note('the Weather Service snow numbers could not be read (second opinion only)')
    if out['nws_alerts'] and 'error' in out['nws_alerts'][0]:
        note('the Weather Service warnings could not be read: check them by hand'); out['nws_alerts_error'] = out['nws_alerts'][0]['error']; out['nws_alerts'] = []
    ev = sorted({a['event'] for a in out['nws_alerts'] if a.get('event')})
    s3 = {src: snow3(src) for src in ('ecmwf', 'gefs')}; big = [f'{k} {v} in' for k, v in s3.items() if v is not None and v >= CL['own_3day_snow_in']]
    reasons = []
    if any('Blizzard' in e for e in ev): level = 'HIGH'
    elif big and any('Winter Storm Warning' in e for e in ev): level = 'HIGH'
    elif big or any(any(w in e for w in CL['watch_events']) for e in ev): level = 'WATCH'
    else: level = 'LOW'
    if ev: reasons.append('Weather Service: ' + ', '.join(ev))
    if big: reasons.append('forecast 3-day snow on the valley floor: ' + ', '.join(big) + f" (the bar is {CL['own_3day_snow_in']} in on this reading, which runs about half the real amount in cold storms)")
    if 'nws_alerts_error' in out: reasons.append('the Weather Service warnings could not be read')
    out['closure_risk'] = dict(level=level, reasons=reasons, forecast_3day_snow_in=s3, note=CL['note'])
    # --- information lines (Phil, 24 Dec 2026: "Let's do them all"); none of them changes a level
    ls = {src: long_spell(src) for src in ('gefs', 'ecmwf')}
    out['long_spell'] = dict(american=ls['gefs'], european=ls['ecmwf'], fires=None if ls['gefs'] is None else ls['gefs']['fires'], tested=LS['tested'])
    md = (today.month, today.day)
    if tuple(SEASON['melt_from']) <= md <= tuple(SEASON['end']): out['late_season'] = SEASON['melt_note']
    out['season_over'] = tuple(SEASON['end']) < md < tuple(SEASON['start'])
    if PROBE and CYC == 0 and '--date' not in arg and status != 'ERROR':
        nb = nbm(today); out['nbm'] = nb; out['nbm_note'] = RULE['nbm']['note']
        if 'error' in nb: note('the Weather Service blend (NBM) could not be read (information only)')
        else:
            out['closure_risk']['nbm_largest_3day_floor_in'] = nb.get('largest_3day_floor_in')
            # worth a line even on a quiet day: its own timing says fly tomorrow (tomorrow dry, snow the day after, a dry day after 3 in+)
            f5, f3 = nb.get('level_5in') == 'FLY', nb.get('level_3in') == 'FLY'
            out['nbm_own_fly_tomorrow'] = bool(f5 or f3)
            if f5 or f3: out['nbm_own_fly_size'] = '5 in+' if f5 else '3 in+'; out['nbm_own_fly_record'] = RULE['nbm']['own_fly_record']['5' if f5 else '3']
    if CYC == 12:
        w = (morning.get('best') or {}).get('why') or {}; cd = w.get('clear_day') or (morning.get('best') or {}).get('first_day')
        row = next((r for r in out['days'] if r['first_day'] == cd), None)
        out['afternoon'] = dict(
            morning=dict(level=morning.get('verdict'), clear_day=cd, source=w.get('source'), calling=w.get('calling'), counted=w.get('counted'), other_forecast=w.get('other_forecast')),
            now=None if row is None else dict(ecmwf=row['ecmwf']['payoff_5in'], gefs=row['gefs']['payoff_5in']),
            wet_tomorrow_share={src: out['wet_day_share_by_date'][src].get(str(today + day)) for src in ('ecmwf', 'gefs')},
            note='Information only. The count for the same clear day moves by about 5 versions between the morning and afternoon runs from noise alone, and in the test the one afternoon run that said the storm would start a day early was wrong. Never a reason on its own to cancel.')
    print(json.dumps(out, indent=1))
    tail = ('' if status == 'ok' else ' (PARTIAL: ' if status == 'partial' else ' (') + ('; '.join(NOTES)[:400] + ')' if status != 'ok' else '')
    if status == 'ok' and NOTES: tail = ' (note: ' + '; '.join(NOTES)[:300] + ')'
    print('VERDICT:', out['verdict'] + tail)
    if '--log' in argv:
        body = json.dumps(out).replace("'", "''")
        try:
            print(str(sql(f"insert into app_logs (level, message, data) values ('{'info' if status == 'ok' else 'warn'}', '{'yose_storm_watch3_pm' if CYC == 12 else 'yose_storm_watch3'}: {out['verdict']}', '{body}'::jsonb) returning id"))[:200])
        except Exception as e:
            print('LOG FAILED (the verdict above stands):', str(e)[:160])
    if status == 'ERROR': sys.exit(2)

if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except BaseException as e:                # nothing unexpected (the deadline included) may look like a quiet day
        traceback.print_exc()
        print(json.dumps(dict(status='ERROR', verdict='ERROR', notes=[f'{type(e).__name__}: {str(e)[:200]}'])))
        print(f'VERDICT: ERROR ({type(e).__name__}: {str(e)[:200]})')
        sys.exit(2)
