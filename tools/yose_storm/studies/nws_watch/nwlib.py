#!/usr/bin/env python3
"""NWS watch / warning / discussion study library (24 Dec 2026). Backtest only: nothing outside this folder is written.

Sources (all cached under cache/):
  cache/vtec_bypoint.json        every VTEC event that covered the valley point (Iowa State IEM), 2005-2026
  cache/events/<y>_<ph>_<sig>_<etn>.json   one file per winter event: issue times per zone, text of the first product
                                 and of every update
  cache/afd/<yyyy>-<mm>.txt      every AFDHNX (Hanford forecast discussion) of that month

Times: IEM's by-point list gives `issue` = the START of the hazard and `expire` = when the event ended (expired, was
cancelled or was upgraded). The time the product was SENT is `utc_product_issue` in the per-event file. All lead times
here use the time the product was sent.
"""
import os, re, sys, json, csv, glob, datetime as dt, collections
from zoneinfo import ZoneInfo
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
STUD = os.path.dirname(HERE)
CAM = os.path.join(STUD, 'camera_truth')
UTC = dt.timezone.utc
PT = ZoneInfo('America/Los_Angeles')
D = dt.date.fromisoformat
day = dt.timedelta(days=1)
VALLEY_ZONES = ('CAZ096', 'CAZ192', 'CAZ324')
WINTER = {('WS', 'A'), ('WS', 'W'), ('WW', 'Y'), ('BZ', 'W'), ('BZ', 'A'), ('SN', 'Y'), ('HS', 'W')}
FLOOR_FT = 4000

def ts(s):
    return None if not s else dt.datetime.strptime(s[:19].replace('T', ' ').rstrip('Z'), '%Y-%m-%d %H:%M:%S' if len(s) > 17 else '%Y-%m-%d %H:%M').replace(tzinfo=UTC)
def at4(d):
    """4 AM Pacific (= 7 AM Eastern) on date d, as UTC"""
    return dt.datetime(d.year, d.month, d.day, 4, 0, tzinfo=PT).astimezone(UTC)
def at_local(d, hour):
    return dt.datetime(d.year, d.month, d.day, hour, 0, tzinfo=PT).astimezone(UTC)
def local_date(t):
    return t.astimezone(PT).date()
def wyear(d):
    """winter label: Jul 2018 - Jun 2019 = 2019 (as chase.wyear)"""
    return d.year + 1 if d.month >= 7 else d.year

# ------------------------------------------------------------------ text parsing
ELEV = re.compile(r'(?<![\d,.])(\d{1,2},?\d{3})(?:\s*(?:TO|-|AND|OR)\s*(\d{1,2},?\d{3}))?\s*(?:FEET|FOOT|FT)\b', re.I)
def _n(s): return int(s.replace(',', ''))
ELEV_K = re.compile(r'(?<![\d,.])(\d{1,2}(?:\.\d)?)(?:\s*(?:TO|-|AND|OR)\s*(\d{1,2}(?:\.\d)?))?\s*(?:THOUSAND\s*(?:FEET|FOOT|FT)|K\s?(?:FEET|FT)\b|KFT\b)', re.I)
def elevations(text):
    """every height in feet named in the text, as (lowest of a range, highest of a range, start, end). Reads
    '4,500 feet', '4500 to 5500 FEET', '5 to 6 thousand ft', '4.5K feet'"""
    out = []
    for m in ELEV.finditer(text):
        a = _n(m.group(1)); b = _n(m.group(2)) if m.group(2) else a
        if 1000 <= a <= 14500 and 1000 <= b <= 14500: out.append((min(a, b), max(a, b), m.start(), m.end()))
    for m in ELEV_K.finditer(text):
        a = float(m.group(1)) * 1000; b = float(m.group(2)) * 1000 if m.group(2) else a
        if 1000 <= a <= 14500 and 1000 <= b <= 14500: out.append((int(min(a, b)), int(max(a, b)), m.start(), m.end()))
    return out
def flat(text):
    return re.sub(r'\s+', ' ', text)
SNOWLVL = re.compile(r'SNOW\s+LEVELS?', re.I)
def snow_levels(text):
    """heights named within the same sentence as the words 'snow level' (the forecaster's rain / snow line). Returns
    the list of (low, high) pairs in text order"""
    out = []
    for s in sentences(text):
        if SNOWLVL.search(s):
            out += [(a, b) for a, b, _, _ in elevations(s)]
    return out
def sentences(t):
    """paragraphs (blank lines, '&&', section heads) first, then split on '. ' (also before a digit or a bullet);
    NWS '...' stays inside the sentence"""
    t = re.sub(r'\n\s*&&\s*\n', '\n\n', t)
    t = re.sub(r'(?m)^\.([A-Z][A-Z /\-]+)\.\.\.', '\n\n', t)
    out = []
    for para in re.split(r'\n\s*\n', t):
        p = flat(para).strip()
        if not p: continue
        parts = re.split(r'(?<=[a-zA-Z0-9\)])\.(?:\s+|$)(?=[A-Z0-9*\.]|$)|\s\*\s', p)
        out += [x.strip() for x in parts if x and x.strip()]
    return out
AMT = re.compile(r'(\d+(?:\.\d+)?)\s*(?:TO|-)\s*(\d+(?:\.\d+)?)\s*(INCH(?:ES)?|FEET|FOOT|FT)\b|(?:UP TO|AROUND|NEAR|ABOUT|EXCEED)\s*(\d+(?:\.\d+)?)\s*(INCH(?:ES)?|FEET|FOOT|FT)\b|\b(A|ONE|TWO|THREE|FOUR|FIVE|SIX)\s+(?:TO\s+(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT)\s+)?(INCH(?:ES)?|FEET|FOOT)\b', re.I)
WORDS = dict(A=1, ONE=1, TWO=2, THREE=3, FOUR=4, FIVE=5, SIX=6, SEVEN=7, EIGHT=8)
def amounts(text):
    """snow amounts named in the text as (low inches, high inches, start, end). Heights (1,000 ft+) are not matched
    because an amount is at most 2 digits before the unit"""
    out = []
    for m in AMT.finditer(text):
        if m.group(1):
            a, b, u = float(m.group(1)), float(m.group(2)), m.group(3)
        elif m.group(4):
            a = b = float(m.group(4)); u = m.group(5)
        else:
            a = WORDS[m.group(6).upper()]; b = WORDS[m.group(7).upper()] if m.group(7) else a; u = m.group(8)
        if a > 30 or b > 30: continue
        k = 12.0 if u.upper().startswith('F') else 1.0
        out.append((a * k, b * k, m.start(), m.end()))
    return out
def floor_amount(text, cap=4500):
    """best effort: the amount the text gives for the lowest height it names (if that height is at or under `cap`).
    Looks inside the clause that holds the lowest height and takes the amount written nearest to it: '1 to 2 feet down
    to 4,000 feet', '6 to 12 inches will be possible above 4000 feet'. Returns (low in, high in, clause) or None"""
    best = None
    for s in sentences(text):
        for clause in re.split(r'\.\.\.|;|\bWITH\b|\bWHILE\b|,\s', s, flags=re.I):
            el = [e for e in elevations(clause) if e[0] <= cap]
            am = amounts(clause)
            if el and am:
                lo = min(el, key=lambda e: e[0])
                a = min(am, key=lambda x: min(abs(x[2] - lo[3]), abs(x[3] - lo[2])))
                if best is None or lo[0] < best[3]: best = (a[0], a[1], clause.strip(), lo[0])
    return best[:3] if best else None
BODY = re.compile(r'^\.\.\.|^\* WHAT|^\.[A-Z]', re.M)
def body_of(seg):
    """the segment without its zone / city header (the first line that starts the headline or the bullets)"""
    lines = seg.split('\n'); k = 0
    for i, l in enumerate(lines):
        if re.match(r'^(\.\.\.|\* ?WHAT|\*\s)', l): k = i; break
        if re.match(r'^\d{3,4} (AM|PM) [A-Z]{3} ', l, re.I): k = i + 1
    return '\n'.join(lines[k:])
UGCLINE = re.compile(r'^([A-Z]{2}[ZC]\d{3}[0-9A-Z>\-\n]*?-\d{6}-)\s*$', re.M)
def expand_ugc(s):
    """'CAZ318-320-322>331-333-140415-' -> {'CAZ318','CAZ320','CAZ322',...}"""
    s = s.replace('\n', ''); parts = s.split('-'); out = set(); pre = None
    for p in parts:
        if not p or re.fullmatch(r'\d{6}', p): continue
        m = re.fullmatch(r'([A-Z]{2}[ZC])?(\d{3})(?:>(\d{3}))?', p)
        if not m: continue
        if m.group(1): pre = m.group(1)
        a = int(m.group(2)); b = int(m.group(3)) if m.group(3) else a
        for k in range(a, b + 1): out.add(f'{pre}{k:03d}')
    return out
def split_product(text):
    """(overview before the first zone segment, [(set of zones, segment text)])"""
    segs = text.split('$$')
    out = []; overview = ''
    for k, seg in enumerate(segs):
        m = UGCLINE.search(seg)
        if not m: continue
        z = expand_ugc(m.group(1))
        if k == 0 or not overview:
            head = seg[:m.start()]
            ov = re.search(r'^\.(?!\.)(.+?)(?=\n\n)', head, re.S | re.M)
            if ov: overview = ov.group(0)
        out.append((z, seg[m.start():]))
    return overview, out
def valley_text(text, zone):
    """the text that applies to the valley's zone: the overview plus that zone's segment (without the city list)"""
    ov, segs = split_product(text)
    for z, seg in segs:
        if zone in z: return (ov + '\n' + body_of(seg)).strip(), True
    return (text, False)
def vtec_actions(seg, ph, sig, etn):
    return re.findall(r'/O\.([A-Z]{3})\.KHNX\.%s\.%s\.%04d\.' % (ph, sig, etn), seg)
def parse_text(vt):
    """facts read from the valley's text"""
    el = elevations(vt); sl = snow_levels(vt)
    fa = floor_amount(vt)
    body = vt
    return dict(min_elev=min((e[0] for e in el), default=None), elevs=sorted({e[0] for e in el}),
                snow_level_min=min((a for a, b in sl), default=None), snow_levels=[list(x) for x in sl],
                floor_amt=(fa[0], fa[1]) if fa else None, floor_clause=fa[2] if fa else None,
                names_valley=bool(re.search(r'YOSEMITE\s+VALLEY', body, re.I)), names_yosemite=bool(re.search(r'YOSEMITE', body, re.I)))

# ------------------------------------------------------------------ events
_EV = {}
def events(which='point'):
    """every winter event that covered the valley point (which='point': the zone that held the valley at the time), or
    every winter event of the neighbouring park zone CAZ323 'Yosemite NP outside of the valley' (which='CAZ323',
    2021 on). One dict per event:
       key, ph, sig, etn, year, zone, sent (product issue), begin (hazard start), init_end, end (when it stopped being in
       effect: expired, cancelled or upgraded), status, products = [(sent, action, valley text, found_segment)] in time
       order, facts = parse of the first product, min_elev_all = lowest height over every product"""
    if which in _EV: return _EV[which]
    f0 = 'vtec_bypoint.json' if which == 'point' else f'vtec_byugc_{which}.json'
    pts = json.load(open(os.path.join(CACHE, f0)))['events']
    out = []; done = set()
    for e in pts:
        if (e['phenomena'], e['significance']) not in WINTER: continue
        m = re.search(r'year=(\d+)&wfo=KHNX&phenomena=(\w+)&significance=(\w)&eventid=(\d+)', e['url'])
        y, ph, sg, etn = int(m.group(1)), m.group(2), m.group(3), int(m.group(4))
        if (y, ph, sg, etn) in done: continue          # the by-point list repeats 9 events (identical rows)
        done.add((y, ph, sg, etn))
        f = os.path.join(CACHE, 'events', f'{y}_{ph}_{sg}_{etn:04d}.json')
        if not os.path.exists(f): continue
        j = json.load(open(f))
        u = [x for x in j['ugcs'] if x['ugc'] == e['ugc']]
        if not u: continue
        u = u[0]
        prods = []
        for p in [j['report']] + list(j.get('svs') or []):
            if not p or not p.get('text'): continue
            pid = p.get('product_id') or ''
            sent = dt.datetime.strptime(pid[:12], '%Y%m%d%H%M').replace(tzinfo=UTC) if re.match(r'\d{12}', pid) else (ts(p.get('valid')) if p.get('valid') else ts(u['utc_product_issue']))
            vt, found = valley_text(p['text'], e['ugc'])
            ov, segs = split_product(p['text'])
            act = []
            for z, seg in segs:
                if e['ugc'] in z: act = vtec_actions(seg, ph, sg, etn)
            prods.append(dict(sent=sent, action=','.join(act), text=vt, found=found, pid=pid))
        prods.sort(key=lambda p: p['sent'])
        ev = dict(key=f'{y}_{ph}_{sg}_{etn:04d}', ph=ph, sig=sg, etn=etn, year=y, zone=e['ugc'], name=e['name'],
                  sent=ts(u['utc_product_issue']), begin=ts(u['utc_issue']), init_end=ts(u['utc_init_expire']), end=ts(u['utc_expire']),
                  status=u['status'], products=prods)
        ev['winter'] = wyear(local_date(ev['begin']))
        first = [p for p in prods if p['found']]
        ev['facts'] = parse_text(first[0]['text']) if first else parse_text(prods[0]['text']) if prods else parse_text('')
        ev['facts_n'] = len(first)
        allf = [parse_text(p['text']) for p in first]
        ev['min_elev_all'] = min((f['min_elev'] for f in allf if f['min_elev']), default=None)
        ev['snow_level_min_all'] = min((f['snow_level_min'] for f in allf if f['snow_level_min']), default=None)
        ev['names_valley_any'] = any(f['names_valley'] for f in allf)
        out.append(ev)
    out.sort(key=lambda e: (e['sent'], e['key']))
    _EV[which] = out
    return out
def floor_ok(ev, f, cap=4500):
    """the product speaks for the valley floor: its text names a height at or under `cap`, or it is a product of the
    valley's own zone (CAZ324, late 2021 on) that names no height at all (then the zone itself is the statement)"""
    if f is None: return False
    if f['min_elev'] is not None: return f['min_elev'] <= cap
    return ev['zone'] == 'CAZ324'
def floor_ok_any(ev, cap=4500, before=None):
    for p in ev['products']:
        if not p['found'] or (before is not None and p['sent'] >= before): continue
        if floor_ok(ev, parse_text(p['text']), cap): return True
    return False
def facts_at(ev, t):
    """parse of the newest product of the event sent at or before t (None if none)"""
    ps = [p for p in ev['products'] if p['sent'] <= t and p['found']]
    return (parse_text(ps[-1]['text']), ps[-1]) if ps else (None, None)
def in_effect(ev, t):
    """the event had been sent and had not ended (expired / cancelled / upgraded) at time t"""
    return ev['sent'] <= t < max(ev['end'], ev['sent'])
def out_at(t, kinds=(('WS', 'A'),), ahead_only=False, which='point'):
    """events of the given kinds in effect at t. ahead_only: only those whose hazard has not started yet at t"""
    r = [e for e in events(which) if (e['ph'], e['sig']) in kinds and in_effect(e, t)]
    if ahead_only: r = [e for e in r if e['begin'] > t]
    return r
WATCH = (('WS', 'A'), ('BZ', 'A'))
WARN = (('WS', 'W'), ('BZ', 'W'), ('HS', 'W'))
ADV = (('WW', 'Y'), ('SN', 'Y'))

# ------------------------------------------------------------------ storms (camera table)
def storms():
    """camera_truth/storms.csv joined with storm_table.json (camera yes / near mornings) and misses_classified.json.
    F = first morning report of 1 in+ (either station). S0 = F - 1 = the first snow DAY (the project's convention: the
    report of day d+1 holds the snow of day d). tot = the larger of the two station totals (as the camera study)."""
    ST = list(csv.DictReader(open(os.path.join(CAM, 'storms.csv'))))
    tab = {r['sid']: r for r in json.load(open(os.path.join(CAM, 'storm_table.json')))}
    mis = {r['sid']: r for r in json.load(open(os.path.join(CAM, 'checks', 'misses_classified.json')))}
    out = []
    for s in ST:
        t = tab.get(s['storm'], {}); m = mis.get(s['storm'])
        F = D(s['first_snow_report']); Lr = D(s['last_snow_report'])
        val = float(s['valley_in'] or 0); het = float(s['hetch_in'] or 0)
        out.append(dict(sid=s['storm'], winter=int(s['winter']), F=F, Lr=Lr, S0=F - day, val=val, het=het, tot=max(val, het), station=s['station'],
                        vmiss=int(s['valley_reports_missing']), seen=t.get('seen', 0), shot=bool(t.get('yes')), yes=t.get('yes', []), near=t.get('near', []),
                        covA=bool(m and m['covA']), covB=bool(m and m['covB']), yesA=bool(m and m['yesA']), yesB=bool(m and m['yesB']), cat=(m or {}).get('cat'),
                        mis=m))
    return out
def storm_window(s):
    """(start, end) of the storm in UTC: 4 AM Pacific on the first snow day to 10 AM Pacific on the last report day"""
    return at4(s['S0']), at_local(s['Lr'], 10)
def events_for(s, kinds, pad_h=12, which='point'):
    """events whose hazard period (begin .. first-stated end) overlaps the storm (padded pad_h hours each side)"""
    a, b = storm_window(s); pad = dt.timedelta(hours=pad_h)
    return [e for e in events(which) if (e['ph'], e['sig']) in kinds and e['begin'] <= b + pad and max(e['init_end'] or e['end'], e['begin']) >= a - pad]

# ------------------------------------------------------------------ the camera's mornings
_LAB = None
def cam():
    global _LAB
    if _LAB is None: _LAB = {r['date']: r for r in csv.DictReader(open(os.path.join(CAM, 'merged_all.csv')))}
    return _LAB
def cam_days(days):
    """(yes days, labelled-and-usable days, all days) for a list of dates"""
    L = cam(); yes = []; seen = []
    for d in days:
        r = L.get(str(d))
        if r and r['usable'] in ('yes', 'late'):
            seen.append(d)
            if r['prize'] == 'yes': yes.append(d)
    return yes, seen

# ------------------------------------------------------------------ forecast discussions
AFD_SPLIT = re.compile(r'\x01|\x03')
_AFD = None
def afds():
    """every cached AFDHNX as (sent UTC, text), in time order"""
    global _AFD
    if _AFD is not None: return _AFD
    out = {}
    for f in sorted(glob.glob(os.path.join(CACHE, 'afd', '*.txt'))):
        ym = os.path.basename(f)[:7]; y, mth = int(ym[:4]), int(ym[5:7])
        raw = open(f, errors='replace').read()
        for p in AFD_SPLIT.split(raw):
            m = re.search(r'^F[XO]US\d\d KHNX (\d\d)(\d\d)(\d\d)', p, re.M)
            if not m or 'AFDHNX' not in p: continue
            dd, hh, mi = int(m.group(1)), int(m.group(2)), int(m.group(3))
            yy, mm = y, mth
            try: t = dt.datetime(yy, mm, dd, hh, mi, tzinfo=UTC)
            except ValueError: continue
            out[(t, len(p))] = (t, p.strip())
    _AFD = sorted(out.values(), key=lambda x: x[0])
    return _AFD
def afd_before(t, within_h=30):
    """the newest discussion sent at or before t (None if older than within_h hours)"""
    import bisect
    A = afds(); k = bisect.bisect_right([a[0] for a in A], t) - 1
    if k < 0 or (t - A[k][0]).total_seconds() > within_h * 3600: return None
    return A[k]
DROP_SEC = re.compile(r'^\s*\.(AVIATION|AIR QUALITY|CERTAINTY|HNX WATCHES|FIRE WEATHER|MARINE|CLIMATE)', re.I)
def afd_body(text):
    """the discussion without its aviation / air-quality / certainty / product-list sections. The product is a chain of
    sections separated by '&&'; an update often puts .AVIATION first and the forecast under .PREV DISCUSSION, so the
    sections are dropped one by one, never everything after the first aviation head"""
    secs = re.split(r'\n\s*&&\s*(?=\n|$)', text)
    keep = []
    for sec in secs:
        if DROP_SEC.match(sec): continue
        # a section can also hold a dropped head further down without '&&' before it: cut from there to its end
        m = re.search(r'\n\.(AVIATION|AIR QUALITY|CERTAINTY|HNX WATCHES|FIRE WEATHER)[^\n]*\n', sec, re.I)
        if m:
            rest = sec[m.end():]
            nxt = re.search(r'\n\.[A-Z][A-Z /]+\.\.\.', rest)
            sec = sec[:m.start()] + (rest[nxt.start():] if nxt else '')
        keep.append(sec)
    return '\n\n'.join(keep)
KEY_SNOW = re.compile(r'\bSNOW', re.I)
def afd_sentences(text, pat):
    return [s for s in sentences(afd_body(text)) if pat.search(s)]
def afd_facts(text):
    """what a discussion says: lowest snow level named (heights in sentences with 'snow level'), lowest height named
    in any sentence with 'snow', whether it names Yosemite Valley with snow, and 'significant snow' wording"""
    b = afd_body(text); S = sentences(b)
    sl = []; el = []; yv = False; big = False; yv_s = []; sl_s = []
    for s in S:
        if not KEY_SNOW.search(s): continue
        e = [x[0] for x in elevations(s)]
        el += e
        if SNOWLVL.search(s): sl += e; sl_s.append(s)
        if re.search(r'YOSEMITE\s+VALLEY|VALLEY\s+FLOOR', s, re.I) and not re.search(r'SAN JOAQUIN VALLEY FLOOR', s, re.I): yv = True; yv_s.append(s)
        if re.search(r'HEAVY SNOW|FEET OF (NEW )?SNOW|FOOT OF (NEW )?SNOW|SIGNIFICANT (MOUNTAIN )?SNOW|WINTER STORM (WATCH|WARNING)|MAJOR WINTER STORM|SNOW ACCUMULATIONS? OF', s, re.I): big = True
    return dict(sl_min=min(sl, default=None), el_min=min(el, default=None), valley=yv, big=big, valley_sent=yv_s, sl_sent=sl_s, n_snow=sum(1 for s in S if KEY_SNOW.search(s)))

def jdump(obj, name):
    json.dump(obj, open(os.path.join(HERE, name), 'w'), indent=1, default=str)
