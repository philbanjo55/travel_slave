#!/usr/bin/env python3
"""Question 1: inventory. Per winter 2006-2027: how many winter storm watches, warnings and advisories covered the
valley point, in which zone, how many texts name Yosemite Valley in the body, how many name a height (any height
with the snow, or the 'snow level') at or under 4,500 ft; and how many of the events came with no real snow on the
valley floor. Writes results_inventory.json and out_s1_inventory.txt (stdout)."""
import sys, os, json, collections, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'window_count')); sys.path.insert(0, HERE)
import nwlib as N
import wclib as W
C = W.C; day = N.day
EV = N.events()
pts = json.load(open(os.path.join(N.CACHE, 'vtec_bypoint.json')))['events']
print('events at the point, all kinds:', len(pts), '| winter kinds:', sum(1 for e in pts if (e['phenomena'], e['significance']) in N.WINTER), '| with a cached text file:', len(EV))
print()
print('== zone history at the point (hazard start of the first and last event filed under each zone code)')
z = collections.defaultdict(list)
for e in pts: z[e['ugc']].append((e['issue'], e['phenomena'] + '.' + e['significance']))
zn = {}
import glob
for f in glob.glob(os.path.join(N.CACHE, 'events', '*.json')):
    for u in json.load(open(f))['ugcs']: zn[u['ugc']] = u['name']
ZH = []
for k, v in sorted(z.items(), key=lambda kv: min(kv[1])):
    kinds = collections.Counter(x[1] for x in v)
    w = sum(n for kk, n in kinds.items() if tuple(kk.split('.')) in N.WINTER)
    print(f'  {k} "{zn.get(k, "(county / fire zone)")}": {len(v)} events, {min(v)[0][:10]} to {max(v)[0][:10]}, winter events {w}')
    ZH.append(dict(zone=k, name=zn.get(k), events=len(v), first=min(v)[0], last=max(v)[0], winter_events=w))
print()
def floor_snow(ev):
    """new snow in the test's reading (valley station first, Hetch Hetchy where its report is missing) in the morning
    reports from the hazard's first local day to the day after its first-stated end. Returns (total, max one report,
    reports missing)"""
    a = N.local_date(ev['begin']); b = N.local_date(ev['init_end'] or ev['end']) + day
    tot = 0.0; mx = 0.0; miss = 0; d = a
    while d <= b:
        s = C.snow(d)
        if s is None: miss += 1
        else: tot += s; mx = max(mx, s)
        d += day
    return tot, mx, miss
def valley_only(ev):
    a = N.local_date(ev['begin']); b = N.local_date(ev['init_end'] or ev['end']) + day
    tot = 0.0; miss = 0; d = a
    while d <= b:
        s = C.snow1(C.VAL, d)
        if s is None: miss += 1
        else: tot += s
        d += day
    return tot, miss

rows = []
for e in EV:
    f = e['facts']; tot, mx, miss = floor_snow(e); vt, vm = valley_only(e)
    rows.append(dict(key=e['key'], kind=e['ph'] + '.' + e['sig'], winter=e['winter'], zone=e['zone'], sent=e['sent'], begin=e['begin'], init_end=e['init_end'], end=e['end'], status=e['status'],
                     lead_h=round((e['begin'] - e['sent']).total_seconds() / 3600, 1), n_products=len(e['products']), text_found=e['facts_n'],
                     min_elev_first=f['min_elev'], min_elev_any=e['min_elev_all'], snow_level_first=f['snow_level_min'], snow_level_any=e['snow_level_min_all'],
                     names_valley=e['names_valley_any'], floor_amt=f['floor_amt'], floor_clause=f['floor_clause'],
                     snow_in=round(tot, 1), snow_max_report=round(mx, 1), reports_missing=miss, valley_station_in=round(vt, 1), valley_missing=vm))
KINDS = ('WS.A', 'WS.W', 'WW.Y', 'SN.Y', 'HS.W', 'BZ.W')
print('== per winter (winter 2019 = Jul 2018 - Jun 2019; by the hazard start)')
print(f"{'winter':6} {'zone(s)':16} | watch warn  adv other | names Yosemite Valley in body: watch warn adv | a height <= 4,500 ft named (first text / any text): watch  warn   adv | snow level <= 4,500 (any text): watch warn | median hours from sent to hazard start: watch warn")
INV = {}
def med(v):
    v = sorted(v); n = len(v)
    return None if not n else round(v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2, 1)
for wy in range(2006, 2028):
    r = [x for x in rows if x['winter'] == wy]
    if not r: continue
    def sel(k): return [x for x in r if x['kind'] == k]
    A, Wn, Y = sel('WS.A'), sel('WS.W') + sel('BZ.W') + sel('HS.W'), sel('WW.Y') + sel('SN.Y')
    oth = len(sel('BZ.W')) + len(sel('HS.W'))
    zs = '+'.join(sorted({x['zone'] for x in r}))
    def low(v, key): return sum(1 for x in v if x[key] is not None and x[key] <= 4500)
    INV[wy] = dict(zones=zs, watch=len(A), warning=len(Wn), advisory=len(Y), of_which_blizzard_or_heavy_snow=oth,
                   names_valley=dict(watch=sum(x['names_valley'] for x in A), warning=sum(x['names_valley'] for x in Wn), advisory=sum(x['names_valley'] for x in Y)),
                   height_le_4500_first=dict(watch=low(A, 'min_elev_first'), warning=low(Wn, 'min_elev_first'), advisory=low(Y, 'min_elev_first')),
                   height_le_4500_any=dict(watch=low(A, 'min_elev_any'), warning=low(Wn, 'min_elev_any'), advisory=low(Y, 'min_elev_any')),
                   snow_level_le_4500_any=dict(watch=low(A, 'snow_level_any'), warning=low(Wn, 'snow_level_any')),
                   median_lead_h=dict(watch=med([x['lead_h'] for x in A]), warning=med([x['lead_h'] for x in Wn])),
                   no_text=sum(1 for x in r if not x['text_found']))
    v = INV[wy]
    print(f"{wy:6} {zs:16} | {len(A):5} {len(Wn):4} {len(Y):4} {oth:5} | {v['names_valley']['watch']:34} {v['names_valley']['warning']:4} {v['names_valley']['advisory']:3} | "
          f"{v['height_le_4500_first']['watch']:>44}/{v['height_le_4500_any']['watch']:<2} {v['height_le_4500_first']['warning']:>2}/{v['height_le_4500_any']['warning']:<2} {v['height_le_4500_first']['advisory']:>2}/{v['height_le_4500_any']['advisory']:<2} | "
          f"{v['snow_level_le_4500_any']['watch']:>35} {v['snow_level_le_4500_any']['warning']:4} | {str(v['median_lead_h']['watch']):>44} {str(v['median_lead_h']['warning']):>5}")
print()
print('== by era')
ERAS = (('2006-2019 CAZ096 (Yosemite to Kings Canyon, all heights)', 2006, 2019), ('2020-2021 CAZ192', 2020, 2021), ('2022-2026 CAZ324 Yosemite Valley', 2022, 2026), ('2027 so far', 2027, 2027))
ERA = {}
for name, a, b in ERAS:
    r = [x for x in rows if a <= x['winter'] <= b]; nw = b - a + 1
    d = {}
    for lab, ks in (('watch', ('WS.A',)), ('warning', ('WS.W', 'BZ.W', 'HS.W')), ('advisory', ('WW.Y', 'SN.Y'))):
        v = [x for x in r if x['kind'] in ks]
        d[lab] = dict(n=len(v), per_winter=round(len(v) / nw, 1), names_valley=sum(x['names_valley'] for x in v),
                      height_le_4500=sum(1 for x in v if x['min_elev_any'] is not None and x['min_elev_any'] <= 4500),
                      height_le_4000=sum(1 for x in v if x['min_elev_any'] is not None and x['min_elev_any'] <= 4000),
                      no_height_named=sum(1 for x in v if x['min_elev_any'] is None),
                      floor_1in=sum(1 for x in v if x['snow_in'] >= 0.98), floor_5in=sum(1 for x in v if x['snow_in'] >= 5.0),
                      floor_under_1in=sum(1 for x in v if x['snow_in'] < 0.98), median_lead_h=med([x['lead_h'] for x in v]))
    ERA[name] = d
    print(' ', name, f'({nw} winters)')
    for lab, v in d.items():
        print(f"     {lab:8} {v['n']:3} ({v['per_winter']} a winter) | names Yosemite Valley {v['names_valley']:3} | a height <= 4,500 ft {v['height_le_4500']:3}, <= 4,000 ft {v['height_le_4000']:3}, no height named {v['no_height_named']:3} | "
              f"snow on the floor during it: 1 in+ {v['floor_1in']:3}, 5 in+ {v['floor_5in']:3}, under 1 in {v['floor_under_1in']:3} | median sent-to-start {v['median_lead_h']} h")
print()
print('== events with under 1 in on the valley floor (test reading), per winter: watches | warnings   [the count of the event itself; a watch upgraded to a warning is counted in both columns]')
FA = {}
for wy in range(2006, 2028):
    r = [x for x in rows if x['winter'] == wy]
    if not r: continue
    A = [x for x in r if x['kind'] == 'WS.A']; Wn = [x for x in r if x['kind'] in ('WS.W', 'BZ.W', 'HS.W')]
    FA[wy] = dict(watch=len(A), watch_no_floor_snow=sum(x['snow_in'] < 0.98 for x in A), watch_under_5in=sum(x['snow_in'] < 5 for x in A),
                  warning=len(Wn), warning_no_floor_snow=sum(x['snow_in'] < 0.98 for x in Wn), warning_under_5in=sum(x['snow_in'] < 5 for x in Wn))
    f = FA[wy]
    print(f"  {wy}: watches {f['watch']:2}, under 1 in {f['watch_no_floor_snow']:2}, under 5 in {f['watch_under_5in']:2} | warnings {f['warning']:2}, under 1 in {f['warning_no_floor_snow']:2}, under 5 in {f['warning_under_5in']:2}")
# ---- the neighbouring park zone since the split (comparability: the old big zone = today's valley zone + park zone + others)
print()
print('== since the valley got its own zone: winter products for the valley zone CAZ324 against the park zone CAZ323 "Yosemite NP outside of the valley"')
PK = N.events('CAZ323'); vk = {e['key'] for e in EV if e['zone'] == 'CAZ324'}
PARK = {}
for wy in range(2022, 2028):
    r = [e for e in PK if e['winter'] == wy]; v = [e for e in EV if e['winter'] == wy and e['zone'] == 'CAZ324']
    def n(L, kinds): return sum(1 for e in L if (e['ph'], e['sig']) in kinds)
    both = sum(1 for e in r if e['key'] in vk and (e['ph'], e['sig']) in N.WATCH + N.WARN)
    PARK[wy] = dict(park=dict(watch=n(r, N.WATCH), warning=n(r, N.WARN), advisory=n(r, N.ADV)), valley=dict(watch=n(v, N.WATCH), warning=n(v, N.WARN), advisory=n(v, N.ADV)),
                    park_watch_warning_also_valley=both)
    print(f"  {wy}: park zone watches {n(r, N.WATCH):2} warnings {n(r, N.WARN):2} advisories {n(r, N.ADV):2} | valley zone watches {n(v, N.WATCH):2} warnings {n(v, N.WARN):2} advisories {n(v, N.ADV):2} | park watch / warning events that also covered the valley zone: {both}")
N.jdump(dict(zone_history=ZH, per_winter=INV, by_era=ERA, floor_snow_per_winter=FA, park_zone=PARK, events=rows), 'results_inventory.json')
