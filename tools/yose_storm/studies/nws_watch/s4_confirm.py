#!/usr/bin/env python3
"""Question 4: NWS products as CONFIRMATION of the watcher's own calls. For every morning on which the stored rule's
timing worked and the count was 5 in 10 or more (winters 2017-2026: the 8 strong-call trips, the 15 lower-bar trips and
the 5-in-10 mornings), what NWS had SENT by 4 AM Pacific that morning:
   - watch / warning / advisory in effect for the valley's zone, hazard start, lowest height and amount in the text
   - the newest forecast discussion (AFDHNX) before 4 AM Pacific: its snow sentences (snow level, Yosemite, heights)
and how the trip turned out (strict prize, park open, camera shot morning).
Writes results_confirm.json, out_s4_confirm.txt (stdout) and afd_extracts_calls.md (the sentences, for reading)."""
import sys, os, json, re, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import simlib as S
W = S.W; N = S.N; AR = S.AR; C = S.C; day = S.day
W.setup()
EV = N.events()
MORN = json.load(open(os.path.join(HERE, 'out_s0_mornings.json')))
A0 = S.run_big(S.stored_cand(0.9)); B = S.run_big(S.stored_cand(0.6)); E5 = S.run_big(S.stored_cand(0.5))
tripA = {S.key(t): t for t in A0}; tripB = {S.key(t): t for t in B}; tripE = {S.key(t): t for t in E5}

def nws_state(i, which='point'):
    t = N.at4(i); out = dict(watch=[], warning=[], advisory=[])
    for lab, kinds in (('watch', N.WATCH), ('warning', N.WARN), ('advisory', N.ADV)):
        for e in N.events(which):
            if (e['ph'], e['sig']) not in kinds or not N.in_effect(e, t): continue
            f, p = N.facts_at(e, t)
            out[lab].append(dict(key=e['key'], zone=e['zone'], sent=e['sent'], hours_out=round((t - e['sent']).total_seconds() / 3600, 1), started=e['begin'] <= t,
                                 hazard_start=e['begin'].astimezone(N.PT).strftime('%a %d %b %H:%M'), hazard_end=(e['init_end'] or e['end']).astimezone(N.PT).strftime('%a %d %b %H:%M'),
                                 min_elev=f['min_elev'] if f else None, snow_level=f['snow_level_min'] if f else None, floor_amt=f['floor_amt'] if f else None,
                                 floor_clause=f['floor_clause'] if f else None, names_valley=f['names_valley'] if f else None,
                                 what=(re.search(r'\* WHAT\.\.\.(.+?)(?=\* WHERE|\* WHEN|$)', N.flat(p['text'])) or [None, None])[1] if p else None))
    return out
SNOWPAT = re.compile(r'SNOW LEVEL|YOSEMITE|\d,?\d{3} (FEET|FT)|FEET OF SNOW|HEAVY SNOW|WINTER STORM', re.I)
def afd_state(i):
    a = N.afd_before(N.at4(i))
    if a is None: return None
    t, text = a; f = N.afd_facts(text)
    sents = [s for s in N.afd_sentences(text, re.compile(r'SNOW', re.I)) if SNOWPAT.search(s)]
    return dict(sent=t, hours_before=round((N.at4(i) - t).total_seconds() / 3600, 1), sl_min=f['sl_min'], el_min=f['el_min'], valley=f['valley'], big=f['big'], sentences=sents, valley_sentences=f['valley_sent'])

rows = []
cands = sorted(k for k, v in MORN.items() if v['workable'] and v['workable']['s5'])
print(f'mornings with the travel timing working and the count at 5 in 10 or more: {len(cands)} (of them at 6 in 10+: {sum(1 for k in cands if MORN[k]["workable"]["s6"])}, at 9 in 10+: {sum(1 for k in cands if MORN[k]["workable"]["s9"])})')
print(f'trips: A0 {len(A0)}, B {len(B)}, 5 in 10 {len(E5)}')
md = ['# Forecast discussions and watch texts on the watcher\'s call mornings\n', 'Newest AFDHNX sent before 4 AM Pacific on the decision morning: the sentences about snow that name a snow level, Yosemite, a height or heavy snow. Machine-extracted; nothing edited.\n']
for k in cands:
    i = N.D(k); w = MORN[k]['workable']
    grade = 'strong' if w['s9'] else ('lower-bar' if w['s6'] else '5 in 10')
    t = tripA.get(k) or tripB.get(k) or tripE.get(k)
    def onsite(trs):
        return any(W.fly_day(x) <= i <= W.stay_days(x)[-1] + day for x in trs)
    role = 'A0 trip' if k in tripA else ('B trip' if k in tripB else ('5-in-10 trip' if k in tripE else ('on site / merged into the trip before' if onsite(E5) else 'not graded (station reports missing)')))
    st = nws_state(i); af = afd_state(i)
    f = S.facts(t) if t else None
    ahead = [x for x in st['watch'] if not x['started']]; warn_ahead = [x for x in st['warning'] if not x['started']]
    low = min((x['min_elev'] for x in st['watch'] + st['warning'] if x['min_elev']), default=None)
    pk = nws_state(i, 'CAZ323') if i >= N.D('2021-10-01') else dict(watch=[], warning=[], advisory=[])
    pk_ahead = [x for x in pk['watch'] + pk['warning'] if not x['started']]
    pk_low = min((x['min_elev'] for x in pk_ahead if x['min_elev']), default=None)
    r = dict(morning=k, grade=grade, role=role, count=f"{w['k']} of {w['tot']}", aimed=w['X'], nws=st, afd=af, trip=f,
             watch_out=bool(ahead), early_warning_out=bool(warn_ahead), any_watch_or_warning=bool(st['watch'] or st['warning']), advisory_out=bool(st['advisory']), low_text=low,
             afd_valley=bool(af and af['valley']), afd_sl=af['sl_min'] if af else None, afd_big=bool(af and af['big']),
             park_zone=pk, park_ahead=bool(pk_ahead), park_low=pk_low, park_hours_out=min((x['hours_out'] for x in pk_ahead), default=None))
    rows.append(r)
    print(f"{k} {grade:9} {r['count']:9} {role:16} | watch {'YES' if ahead else ('(under way)' if st['watch'] else 'no'):11} | early warning {'YES' if warn_ahead else 'no':3} | advisory {'YES' if st['advisory'] else 'no':3} | text low {str(low):>5} | "
          f"AFD {('%.0f h old' % af['hours_before']) if af else 'none':9} snow level min {str(af['sl_min'] if af else None):>5} names valley {str(bool(af and af['valley'])):5} heavy-snow words {str(bool(af and af['big'])):5} | "
          + (f"{f['out']:12} park-open {str(f['park_open_prize']):5} camera {len(f['camera_yes'])}/{f['camera_seen']}" if f else '(no separate trip)')
          + (f" | park zone CAZ323: watch / early warning out {r['park_hours_out']} h, lowest height {pk_low}" if pk_ahead else (' | park zone: nothing ahead' if i >= N.D('2021-10-01') else '')))
    md.append(f"\n## {k}: {grade}, {r['count']}, {role}" + (f", outcome {f['out']}, park-open prize {f['park_open_prize']}, camera shot mornings {len(f['camera_yes'])}" if f else ''))
    for lab in ('watch', 'warning', 'advisory'):
        for x in st[lab]:
            md.append(f"- **{lab}** {x['key']} ({x['zone']}), sent {x['hours_out']} h before, hazard {x['hazard_start']} to {x['hazard_end']}{' (already under way)' if x['started'] else ''}; lowest height {x['min_elev']}, snow level {x['snow_level']}, floor amount {x['floor_amt']}. WHAT: {x['what']}")
    if not (st['watch'] or st['warning'] or st['advisory']): md.append('- no winter watch, warning or advisory in effect for the valley\'s zone')
    for x in pk_ahead: md.append(f"- **park zone CAZ323** {x['key']}, sent {x['hours_out']} h before, hazard {x['hazard_start']} to {x['hazard_end']}; lowest height {x['min_elev']}. WHAT: {x['what']}")
    if af:
        md.append(f"- discussion sent {af['sent']:%Y-%m-%d %H:%M} UTC ({af['hours_before']} h before 4 AM Pacific): lowest snow level named {af['sl_min']}, names the valley with snow: {af['valley']}")
        for s in af['sentences'][:14]: md.append(f"  - {s}")
    else: md.append('- no discussion found in the 30 h before')
open(os.path.join(HERE, 'afd_extracts_calls.md'), 'w').write('\n'.join(md) + '\n')

print()
def sep(sel, pred, name):
    a = [r for r in sel if pred(r)]; b = [r for r in sel if not pred(r)]
    def t(v):
        n = len(v)
        return f"{n} trips: strict prize {sum(r['trip']['out'] == 'prize' for r in v)}, park-open {sum(bool(r['trip']['park_open_prize']) for r in v)}, camera shot {sum(bool(r['trip']['camera_yes']) for r in v)}"
    print(f"   {name:82} yes -> {t(a):62} | no -> {t(b)}")
    return dict(yes=dict(n=len(a), prize=sum(r['trip']['out'] == 'prize' for r in a), park_open=sum(bool(r['trip']['park_open_prize']) for r in a), camera=sum(bool(r['trip']['camera_yes']) for r in a), mornings=[r['morning'] for r in a]),
                no=dict(n=len(b), prize=sum(r['trip']['out'] == 'prize' for r in b), park_open=sum(bool(r['trip']['park_open_prize']) for r in b), camera=sum(bool(r['trip']['camera_yes']) for r in b), mornings=[r['morning'] for r in b]))
SEP = {}
PREDS = (('a watch out (hazard not started)', lambda r: r['watch_out']),
         ('a watch or an early warning out', lambda r: r['watch_out'] or r['early_warning_out']),
         ('any watch / warning / advisory in effect', lambda r: r['any_watch_or_warning'] or r['advisory_out']),
         ('watch / warning text names a height <= 4,500 ft', lambda r: r['low_text'] is not None and r['low_text'] <= 4500),
         ('discussion names a snow level <= 4,500 ft', lambda r: r['afd_sl'] is not None and r['afd_sl'] <= 4500),
         ('discussion names a snow level <= 5,000 ft', lambda r: r['afd_sl'] is not None and r['afd_sl'] <= 5000),
         ('discussion names Yosemite Valley / valley floor with snow', lambda r: r['afd_valley']),
         ('discussion uses heavy-snow / winter-storm words', lambda r: r['afd_big']),
         ('a watch / early warning for the valley OR the park zone', lambda r: r['watch_out'] or r['early_warning_out'] or r['park_ahead']),
         ('valley or park zone product with a height <= 4,500 ft (or the valley zone itself)', lambda r: r['watch_out'] or r['early_warning_out'] or (r['park_ahead'] and r['park_low'] is not None and r['park_low'] <= 4500)),
         ('watch out OR discussion snow level <= 4,500 ft', lambda r: r['watch_out'] or r['early_warning_out'] or (r['afd_sl'] is not None and r['afd_sl'] <= 4500)))
for gname, sel in (('the 8 strong-call trips (A0)', [r for r in rows if r['morning'] in tripA]),
                   ('the 15 lower-bar trips (B)', [r for r in rows if r['morning'] in tripB]),
                   ('B trips that are not strong calls (6 to 8 in 10)', [r for r in rows if r['morning'] in tripB and r['grade'] != 'strong']),
                   ('5-in-10 trips (E5), all', [r for r in rows if r['morning'] in tripE]),
                   ('5-in-10 trips below 9 in 10', [r for r in rows if r['morning'] in tripE and r['grade'] != 'strong'])):
    print(f'== {gname}: {len(sel)}' + ('   (under 10 cases)' if len(sel) < 10 else ''))
    SEP[gname] = {}
    for name, p in PREDS: SEP[gname][name] = sep(sel, p, name)
N.jdump(dict(mornings=rows, separation=SEP), 'results_confirm.json')
