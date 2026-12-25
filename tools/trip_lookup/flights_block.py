#!/usr/bin/env python3
"""flights_block.py - Washington (DCA, IAD) <-> Fresno (FAT) flight lists from raw search files.

Pure standard library, no network.  Run with:  python3 -I flights_block.py <command> ...

Commands
  plan   --out YYYY-MM-DD [--home YYYY-MM-DD] [--one-way]
         JSON array of the first-round searches: [{file, params, why}]
  next   --dir RAW --out ... [--home ...] [--one-way]
         JSON array of the searches still needed ([] when nothing more is needed)
  build  --dir RAW --out ... [--home ...] [--one-way] [--text]
         JSON {lists: {out_DCA, out_IAD, home_DCA, home_IAD}, text}
  ingest --transcript FILE [--transcript FILE ...] --dir RAW [--out ... --home ...]
         optional helper: copy every flight search result found in a Claude Code
         transcript (.jsonl) into RAW under the right file names

Raw files: one file per search, holding the search tool's JSON answer exactly as returned.
  {ORIG}-{DEST}_{YYYY-MM-DD}_{AIRLINE|ALL}_{s1|sany}_{price|dur}_o{offset}.json
  s1 = number_of_stops 1, sany = no stops limit; price / dur = sort_type.
  A repeat of the same search may be saved with "-2" (or -3 ...) before ".json".

Rules: a listed flight has exactly one connection (two legs), lands the same calendar day,
layover <= 4 h.  Lowest fare per flight.  Sorted by arrival, then departure.
"""
import argparse
import datetime
import json
import os
import re
import sys

DEST = 'FAT'
HOME_AIRPORTS = ['DCA', 'IAD']
AIRLINES = ['AA', 'UA', 'AS', 'DL', 'WN']
CAP = 20              # the search never returns more than this many options for one slice
MAX_PRICE_PAGES = 8   # hard stop for paging one airline slice
MAX_DUR_PAGES = 4     # hard stop for paging one airline's second (duration) run
MAX_LAYOVER = 240     # minutes

AIRLINE_NAME = {'AA': 'American', 'UA': 'United', 'AS': 'Alaska', 'DL': 'Delta', 'WN': 'Southwest',
                'B6': 'JetBlue', 'F9': 'Frontier', 'NK': 'Spirit', 'G4': 'Allegiant', 'SY': 'Sun Country'}
CITY = {'DFW': 'Dallas', 'PHX': 'Phoenix', 'DEN': 'Denver', 'SFO': 'San Francisco', 'LAX': 'Los Angeles',
        'ORD': 'Chicago', 'SLC': 'Salt Lake City', 'SAN': 'San Diego', 'SEA': 'Seattle', 'LAS': 'Las Vegas',
        'CLT': 'Charlotte', 'IAH': 'Houston', 'ATL': 'Atlanta', 'MSP': 'Minneapolis'}
AIRPORT_LABEL = {'DCA': 'National (DCA)', 'IAD': 'Dulles (IAD)'}
QUERY_PLACE = {'FAT': 'Fresno', 'DCA': 'DCA', 'IAD': 'IAD'}

NAME_RE = re.compile(r'^([A-Z]{3})-([A-Z]{3})_(\d{4}-\d{2}-\d{2})_([A-Z0-9]{2}|ALL)_(s1|sany)_(price|dur)'
                     r'_o(\d+)(?:-(\d+))?\.json$')


# ---------------------------------------------------------------- names and params

def fname(o, d, date, air, stops, sort, off, tag=''):
    return '%s-%s_%s_%s_%s_%s_o%d%s.json' % (o, d, date, air or 'ALL', stops, sort, off, tag)


def params(o, d, date, air, stops, sort, off):
    p = {'origin': o, 'destination': d, 'departure_date': date, 'adult_count': 1,
         'filter_nearby_airport': True}
    if air:
        p['airline_code'] = air
    if stops == 's1':
        p['number_of_stops'] = 1
    if sort == 'dur':
        p['sort_type'] = 'DURATION'
    p.update({'limit': 50, 'offset': off,
              'query_text': 'flights from %s to %s' % (QUERY_PLACE.get(o, o), QUERY_PLACE.get(d, d)),
              'user_location': {'country': 'US'}, 'user_locale': 'en-US',
              'client_device_info': {'device_type': 'desktop', 'agent_name': 'ClaudeCode'}})
    return p


def trip_lists(out, home):
    L = [('out_' + a, a, DEST, out) for a in HOME_AIRPORTS]
    if home:
        L += [('home_' + a, DEST, a, home) for a in HOME_AIRPORTS]
    return L


# ---------------------------------------------------------------- reading raw files

def parse_text(txt):
    """Return (answer dict, None) or (None, reason)."""
    s = txt.strip().lstrip('\ufeff')
    if not s:
        return None, 'empty file'
    if s.startswith('<persisted-output>'):
        return None, 'holds only the preview of a saved result, not the full answer'
    try:
        obj = json.loads(s)
    except Exception:
        return None, 'not valid JSON (cut off or retyped?)'
    for _ in range(4):   # unwrap {"content": [...]}, [{"type": "text", "text": "..."}], "json in a string"
        try:
            if isinstance(obj, dict) and 'options' not in obj and 'content' in obj:
                obj = obj['content']
            elif isinstance(obj, list) and obj and all(isinstance(x, dict) and 'text' in x for x in obj):
                obj = json.loads(''.join(x['text'] for x in obj))
            elif isinstance(obj, str):
                if obj.lstrip().startswith('<persisted-output>'):
                    return None, 'holds only the preview of a saved result, not the full answer'
                obj = json.loads(obj)
            else:
                break
        except Exception:
            return None, 'not valid JSON inside the wrapper'
    if not isinstance(obj, dict) or not isinstance(obj.get('options'), list):
        return None, 'no options list in the answer'
    return obj, None


def load_raw(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return parse_text(f.read())
    except Exception as e:
        return None, 'cannot be read (%s)' % type(e).__name__


class Raw(object):
    def __init__(self, d):
        self.files = {}      # key -> [(name, answer or None, reason)]
        try:
            names = os.listdir(d)
        except Exception:
            names = []
        found = []
        for n in names:
            m = NAME_RE.match(n)
            if m:
                o, dst, date, air, st, sort, off, tag = m.groups()
                found.append(((o, dst, date, None if air == 'ALL' else air, st, sort, int(off)), int(tag or 1), n))
        for key, tag, n in sorted(found, key=lambda x: (x[2].split('_o')[0], x[0][6], x[1])):
            obj, err = load_raw(os.path.join(d, n))
            self.files.setdefault(key, []).append((n, obj, err))

    def variants(self, key):
        return self.files.get(key, [])


def ptime(s):
    s = re.sub(r'[\s\u202f\u00a0\u2009\u2007]+', ' ', str(s)).strip().upper().replace('.', '')
    m = re.match(r'^(\d{1,2}):(\d{2}) ?([AP])M$', s)
    if m:
        return (int(m.group(1)) % 12 + (12 if m.group(3) == 'P' else 0)) * 60 + int(m.group(2))
    m = re.match(r'^(\d{1,2}):(\d{2})$', s)
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    raise ValueError('time %r' % s)


def pdur(s):
    m = re.match(r'^\s*(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*$', re.sub(r'[\u202f\u00a0]', ' ', str(s or '')))
    if not m or (m.group(1) is None and m.group(2) is None):
        return None
    return int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


def parse_option(o):
    s = o['slices'][0]
    legs = s['legs']
    codes = []
    for l in legs:
        c = l.get('marketing_airline_code') or '??'
        if c not in codes:
            codes.append(c)
    dd = s.get('departure_arrival_day_difference')
    if dd is None:
        dd = (datetime.date.fromisoformat(s['arrival_date']) - datetime.date.fromisoformat(s['departure_date'])).days
    stops = s.get('stops') or []
    lay = None
    if len(legs) >= 2 and len(stops) == len(legs) - 1:
        parts = [pdur(x.get('connection_time')) for x in stops]
        if all(p is not None for p in parts):
            lay = sum(parts)
    ch = ((o.get('refund_penalties') or [{}])[0] or {}).get('pre_trip_change') or {}
    allowed, restr = str(ch.get('allowed', '')).upper(), str(ch.get('restriction', '')).upper()
    fee = None
    try:
        fee = float(ch['penalty']['value'])
    except Exception:
        pass
    if allowed == 'NO':
        change = 'no'
    elif allowed == 'YES' and (restr == 'FEE_APPLIES' or (fee and restr != 'NO_FEE')):
        change = 'fee'
    elif allowed == 'YES' and restr == 'NO_FEE':
        change, fee = 'free', None
    else:
        change, fee = 'unknown', None
    fares = o.get('fare_options') or [{}]
    x = {'airline': '/'.join(codes),
         'airline_name': (legs[0].get('marketing_airline_name') or '') if len(codes) == 1 else '',
         'dep': ptime(s['departure_time']), 'arr': ptime(s['arrival_time']), 'dd': int(dd),
         'nlegs': len(legs), 'label_stops': s.get('number_of_stops'),
         'via': tuple(l.get('arrival_airport_code') or '?' for l in legs[:-1]),
         'layover': lay, 'price': float(o['price']['total_price']['value']),
         'fare_name': (fares[0] or {}).get('fare_name') or '', 'change': change, 'change_fee': fee}
    x['id'] = (x['airline'], x['dep'], x['arr'], x['dd'], x['via'])
    if x['nlegs'] >= 3:
        x['cat'] = 'two_stop' if (x['label_stops'] or 0) >= 2 else 'through'
    elif x['nlegs'] == 1:
        x['cat'] = 'nonstop'
    elif x['dd'] != 0:
        x['cat'] = 'next_day'
    elif lay is not None and lay > MAX_LAYOVER:
        x['cat'] = 'long_layover'
    else:
        x['cat'] = 'keep'
    return x


def parse_options(obj):
    good, bad = [], 0
    for o in obj.get('options') or []:
        try:
            good.append(parse_option(o))
        except Exception:
            bad += 1
    return good, bad


def page_kind(obj):
    """options | end (tool says all results were returned) | none (no flights) | error"""
    if obj.get('options'):
        return 'options'
    errs = [e for e in (obj.get('errors') or []) if isinstance(e, dict)]
    desc = ' '.join(str(e.get('description', '')) for e in errs)
    fu = str(obj.get('follow_up_instructions', ''))
    if 'All results have been returned' in fu or 'No additional' in desc:
        return 'end'
    if 'No flights found' in desc or any(e.get('code') == 'NO_RESULTS' for e in errs):
        return 'none'
    return 'error'


# ---------------------------------------------------------------- the proof protocol

def aname(code):
    return AIRLINE_NAME.get(code, code)


def analyse(raw, o, d, date):
    """Everything known about one list: slices, rows, reasons it is not proven, searches still needed."""
    need, why = [], []

    def want(key, reason):
        """ok | asked (a search was added to need) | giveup"""
        v = raw.variants(key)
        if any(obj is not None for _, obj, _ in v):
            return 'ok'
        if not v:
            need.append({'file': fname(*key), 'params': params(*key), 'why': reason})
            why.append('search file missing: %s' % fname(*key))
            return 'asked'
        why.append('search file unreadable: %s (%s)' % (v[0][0], v[0][2]))
        if len(v) >= 2:
            return 'giveup'
        need.append({'file': fname(*key, tag='-2'), 'params': params(*key),
                     'why': reason + '; run again, the saved file %s is unreadable' % v[0][0]})
        return 'asked'

    # read every file of this list
    pages = {}     # key -> [(name, answer, options)]
    best = {}      # id -> cheapest offer seen anywhere
    offers = {}    # id -> every distinct (price, fare name, change rule) seen for that flight
    for key in sorted(raw.files, key=lambda k: (str(k[3]), k[4], k[5], k[6])):
        if key[:3] != (o, d, date):
            continue
        for n, obj, err in raw.files[key]:
            if obj is None:
                continue
            ol, bad = parse_options(obj)
            if bad:
                why.append('%d option(s) unreadable in %s' % (bad, n))
            pages.setdefault(key, []).append((n, obj, ol))
            for x in ol:
                offers.setdefault(x['id'], set()).add((x['price'], x['fare_name'], x['change']))
                if x['id'] not in best or x['price'] < best[x['id']]['price']:
                    best[x['id']] = x

    airlines = list(AIRLINES)
    for key in sorted(pages, key=str):
        if key[3] is None:
            for _, _, ol in pages[key]:
                for x in ol:
                    if x['nlegs'] == 2 and re.match(r'^[A-Z0-9]{2}$', x['airline']) and x['airline'] not in airlines:
                        airlines.append(x['airline'])

    # 1. airline slices, paged until the tool says all results were returned
    slices = {}
    for a in airlines:
        s = {'count': 0, 'state': None, 'ids': set(), 'later': [], 'npages': 0}
        slices[a] = s
        off = 0
        while True:
            key = (o, d, date, a, 's1', 'price', off)
            g = pages.get(key)
            if not g:
                st = want(key, 'first search for %s' % a if off == 0 else
                          '%s returned %d so far; ask for more until the tool says all results were returned' % (a, off))
                s['state'] = 'need' if st == 'asked' else 'unreadable'
                break
            for _, _, ol in g:
                s['ids'].update(x['id'] for x in ol)
                if off > 0:
                    s['later'] += ol
            kind = page_kind(g[0][1])
            if kind == 'options':
                s['count'] += len(g[0][1]['options'])
                s['npages'] += 1
                if s['count'] >= CAP:
                    s['state'] = 'capped'
                    break
                if s['npages'] >= MAX_PRICE_PAGES:
                    s['state'] = 'unfinished'
                    why.append('%s search not finished after %d pages' % (aname(a), s['npages']))
                    break
                off = s['count']
                continue
            if off == 0 and kind in ('none', 'end'):
                s['state'] = 'empty'
            elif kind == 'end':
                s['state'] = 'complete'
            else:
                s['state'] = 'error'
                why.append('unexpected answer in %s' % g[0][0])
            break
    all_price_ids = set()
    for s in slices.values():
        all_price_ids |= s['ids']

    # 2. second run: all airlines sorted by duration, plus per-airline duration runs where needed
    all_dur_ok = want((o, d, date, None, 's1', 'dur', 0), 'second run: all airlines, one stop, sorted by duration') == 'ok'
    dur_opts = {}
    for key, g in pages.items():
        if key[4] == 's1' and key[5] == 'dur':
            for _, _, ol in g:
                for x in ol:
                    if key[3] is None or key[3] == x['airline']:
                        dur_opts.setdefault(x['airline'], {})[x['id']] = x
    for a in airlines:
        s = slices[a]
        conf = dur_opts.get(a, {})
        s['extras'] = dict((x['id'], x) for x in s['later'])
        if s['state'] == 'capped':
            for i, x in conf.items():
                if i not in s['ids']:
                    s['extras'][i] = x
            if all_dur_ok and not pages.get((o, d, date, a, 's1', 'dur', 0)):
                v = raw.variants((o, d, date, a, 's1', 'dur', 0))
                if not v:
                    need.append({'file': fname(o, d, date, a, 's1', 'dur', 0),
                                 'params': params(o, d, date, a, 's1', 'dur', 0),
                                 'why': '%s hit the %d cap; one duration-sorted run shows what the cap cut' % (a, CAP)})
            continue
        if s['state'] not in ('complete', 'empty') or not all_dur_ok:
            continue
        missing = s['ids'] - set(conf)
        extra = set(conf) - s['ids']
        if missing:
            off, n_pages, st = 0, 0, 'done'
            while True:
                key = (o, d, date, a, 's1', 'dur', off)
                g = pages.get(key)
                if not g:
                    st = want(key, 'second run for %s: %d flight(s) not yet confirmed' % (a, len(missing)))
                    break
                n = len(g[0][1].get('options') or [])
                n_pages += 1
                if n == 0 or off + n >= CAP or n_pages >= MAX_DUR_PAGES:
                    break
                off += n
            if st == 'done':
                why.append('%s: the two runs differ (%d flight(s) not seen in the second run)' % (aname(a), len(missing)))
        if extra:
            why.append('%s: the two runs differ (%d flight(s) only in the second run)' % (aname(a), len(extra)))

    # 3. cross-check against searches with no stops limit
    want((o, d, date, None, 'sany', 'price', 0), 'cross-check: all airlines, no stops limit')
    missed = {}
    for key, g in pages.items():
        if key[4] != 'sany':
            continue
        for _, _, ol in g:
            for x in ol:
                if x['nlegs'] != 2 or x['id'] in all_price_ids:
                    continue
                s = slices.get(x['airline'])
                if s is not None and s['state'] == 'capped':
                    s['extras'][x['id']] = x
                elif s is None or s['state'] in ('complete', 'empty'):
                    missed.setdefault(x['airline'], set()).add(x['id'])
    for a in sorted(missed):
        if a in slices:
            why.append('cross-check found %d %s flight(s) the %s search did not return' % (len(missed[a]), aname(a), aname(a)))
        else:
            why.append('cross-check found %d flight(s) sold as %s that no airline search covers' % (len(missed[a]), a))

    # capped slices (said last, in plain words)
    capped_notes = []
    for a in airlines:
        s = slices[a]
        if s['state'] != 'capped':
            continue
        note = '%s has more than the search returns' % aname(a)
        ex = list(s['extras'].values())
        if ex:
            note += '; the extra ones seen cost $%s+' % format(int(round(min(x['price'] for x in ex))), ',')
            cats = set(x['cat'] for x in ex)
            if cats == {'long_layover'}:
                note += ' with long layovers'
            elif cats == {'next_day'}:
                note += ' and land the next day'
            elif 'keep' not in cats:
                note += ' with long layovers or next-day arrival'
        capped_notes.append(note)
    why = capped_notes + why

    rows = sorted((x for x in best.values() if x['cat'] == 'keep'), key=lambda x: (x['arr'], x['dep'], x['airline']))
    for x in rows:
        x['other_offers'] = [{'price': p, 'fare_name': f, 'change': c} for p, f, c in sorted(offers[x['id']])
                             if (p, f, c) != (x['price'], x['fare_name'], x['change'])]
    left = {'two_stop': 0, 'over_4h_layover': 0, 'next_day_arrival': 0, 'three_leg_through': 0, 'nonstop': 0}
    catmap = {'two_stop': 'two_stop', 'long_layover': 'over_4h_layover', 'next_day': 'next_day_arrival',
              'through': 'three_leg_through', 'nonstop': 'nonstop'}
    for x in best.values():
        if x['cat'] in catmap:
            left[catmap[x['cat']]] += 1
    seen_why, uniq = set(), []
    for w in why:
        if w not in seen_why:
            seen_why.add(w)
            uniq.append(w)
    return {'rows': rows, 'why': uniq, 'need': need, 'left_out': left,
            'slices': dict((a, {'returned': slices[a]['count'], 'state': slices[a]['state']}) for a in airlines)}


# ---------------------------------------------------------------- text

def t12(m):
    h, mi = divmod(m, 60)
    return '%d:%02d %s' % ((h + 11) % 12 + 1, mi, 'AM' if h < 12 else 'PM')


def t24(m):
    return '%02d:%02d' % divmod(m, 60)


def dur_text(m):
    if m is None:
        return 'layover not given'
    h, mi = divmod(m, 60)
    return ('%dh %dm' % (h, mi)) if h and mi else ('%dh' % h if h else '%dm' % mi)


def change_text(x):
    if x['change'] == 'no':
        return 'no changes'
    if x['change'] == 'free':
        return 'free changes'
    if x['change'] == 'fee':
        return 'change fee $%d' % round(x['change_fee']) if x['change_fee'] else 'change fee'
    return 'change rule not given'


def row_text(x):
    name = AIRLINE_NAME.get(x['airline']) or x['airline_name'] or x['airline']
    via = ' and '.join(CITY.get(c, c) for c in x['via'])
    return '  lands %s  leaves %s  %s  via %s %s  $%s  %s' % (
        t12(x['arr']), t12(x['dep']), name, via, dur_text(x['layover']),
        format(int(round(x['price'])), ','), change_text(x))


def day_text(date):
    try:
        dt = datetime.date.fromisoformat(date)
        return '%s %d %s' % (dt.strftime('%a'), dt.day, dt.strftime('%b'))
    except Exception:
        return date


def list_text(direction, airport, info):
    n = len(info['rows'])
    head = '%s %s: ' % ('From' if direction == 'out' else 'To', AIRPORT_LABEL.get(airport, airport))
    head += 'none found' if n == 0 else '%d flight%s' % (n, '' if n == 1 else 's')
    head += ', list proven complete' if not info['why'] else ', NOT proven complete (%s)' % '; '.join(info['why'])
    return [head] + [row_text(x) for x in info['rows']]


def build(raw, out, home):
    res = {'out': out, 'home': home, 'lists': {}}
    text = []
    for name, o, d, date in trip_lists(out, home):
        direction, airport = name.split('_')
        try:
            info = analyse(raw, o, d, date)
        except Exception as e:      # never crash: an unexpected problem makes the list not proven
            info = {'rows': [], 'why': ['could not read this list (%s: %s)' % (type(e).__name__, e)], 'need': [],
                    'left_out': {}, 'slices': {}}
        lines = list_text(direction, airport, info)
        if airport == HOME_AIRPORTS[0]:
            if direction == 'out':
                text.append('Flights to Fresno, %s (one connection, lands the same day; lowest fare; by arrival)'
                            % day_text(date))
            else:
                text.append('Flights home, %s' % day_text(date))
        text += lines
        res['lists'][name] = {
            'from': o, 'to': d, 'date': date, 'proven': not info['why'], 'why': info['why'],
            'rows': [{'arrive': t24(x['arr']), 'depart': t24(x['dep']), 'airline': x['airline'],
                      'via': '/'.join(x['via']), 'layover_min': x['layover'], 'price': x['price'],
                      'fare_name': x['fare_name'], 'change': x['change'], 'change_fee': x['change_fee'],
                      'other_offers': x.get('other_offers', [])}
                     for x in info['rows']],
            'left_out': info['left_out'], 'slices': info['slices'], 'text': '\n'.join(lines)}
    res['text'] = '\n'.join(text)
    return res


# ---------------------------------------------------------------- optional: ingest from a transcript

def ingest(transcripts, rawdir, out, home):
    wanted = set((o, d, date) for _, o, d, date in trip_lists(out, home)) if out else None
    uses, order, results = {}, [], {}
    for t in transcripts:
        with open(t, encoding='utf-8', errors='replace') as f:
            for line in f:
                try:
                    e = json.loads(line)
                except Exception:
                    continue
                c = (e.get('message') or {}).get('content') if isinstance(e, dict) else None
                if not isinstance(c, list):
                    continue
                for b in c:
                    if not isinstance(b, dict):
                        continue
                    if b.get('type') == 'tool_use' and str(b.get('name', '')).endswith('search_flights'):
                        uses[b.get('id')] = b.get('input') or {}
                        order.append(b.get('id'))
                    elif b.get('type') == 'tool_result' and b.get('tool_use_id') in uses:
                        cc = b.get('content')
                        txt = cc if isinstance(cc, str) else ''.join(
                            x.get('text', '') for x in (cc or []) if isinstance(x, dict))
                        m = re.search(r'Full output saved to: (\S+)', txt)
                        if m and os.path.isfile(m.group(1)):
                            with open(m.group(1), encoding='utf-8', errors='replace') as g:
                                txt = g.read()
                        results[b['tool_use_id']] = txt
    os.makedirs(rawdir, exist_ok=True)
    written, skipped = [], []
    for i in order:
        p, txt = uses[i], results.get(i)
        stops, sort = p.get('number_of_stops'), (p.get('sort_type') or 'PRICE').upper()
        key3 = (p.get('origin'), p.get('destination'), p.get('departure_date'))
        odd = [k for k in ('return_date', 'filter_basic_economy', 'price_min', 'price_max', 'children_age_list',
                           'infants_in_lap_count', 'infants_in_seat_count', 'filter_split_tickets') if p.get(k)]
        if p.get('cabin_class') not in (None, 'ECONOMY') or p.get('adult_count') not in (None, 1):
            odd.append('cabin/adults')
        if (txt is None or odd or stops not in (None, 1) or sort not in ('PRICE', 'DURATION')
                or not all(isinstance(v, str) for v in key3) or (wanted is not None and key3 not in wanted)
                or parse_text(txt)[0] is None):
            skipped.append(i)
            continue
        base = fname(key3[0], key3[1], key3[2], p.get('airline_code'), 's1' if stops == 1 else 'sany',
                     'price' if sort == 'PRICE' else 'dur', int(p.get('offset') or 0))
        if not NAME_RE.match(base):
            skipped.append(i)
            continue
        name, k = base, 1
        while os.path.exists(os.path.join(rawdir, name)):
            with open(os.path.join(rawdir, name), encoding='utf-8', errors='replace') as g:
                if g.read() == txt:
                    name = None
                    break
            k += 1
            name = base[:-5] + '-%d.json' % k
        if name:
            with open(os.path.join(rawdir, name), 'w', encoding='utf-8') as g:
                g.write(txt)
            written.append(name)
    return {'written': len(written), 'skipped': len(skipped), 'files': written}


# ---------------------------------------------------------------- command line

def main(argv=None):
    ap = argparse.ArgumentParser(description='Washington <-> Fresno flight lists from raw search files')
    sub = ap.add_subparsers(dest='cmd')
    for c in ('plan', 'next', 'build', 'ingest'):
        sp = sub.add_parser(c)
        sp.add_argument('--out', required=(c != 'ingest'), help='outbound date YYYY-MM-DD')
        sp.add_argument('--home', help='return date YYYY-MM-DD')
        sp.add_argument('--one-way', action='store_true')
        if c != 'plan':
            sp.add_argument('--dir', required=True, help='folder with the raw search files')
        if c == 'build':
            sp.add_argument('--text', action='store_true', help='print only the text block')
        if c == 'ingest':
            sp.add_argument('--transcript', action='append', required=True)
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    home = None if a.one_way else a.home
    for v in (a.out, home):
        if v:
            datetime.date.fromisoformat(v)
    if a.cmd == 'plan':
        res = [{'file': fname(o, d, date, air, 's1', 'price', 0), 'params': params(o, d, date, air, 's1', 'price', 0),
                'why': 'first search for %s' % air}
               for _, o, d, date in trip_lists(a.out, home) for air in AIRLINES]
    elif a.cmd == 'next':
        raw = Raw(a.dir)
        res, seen = [], set()
        for _, o, d, date in trip_lists(a.out, home):
            try:
                todo = analyse(raw, o, d, date)['need']
            except Exception:
                todo = []
            for r in todo:
                if r['file'] not in seen:
                    seen.add(r['file'])
                    res.append(r)
    elif a.cmd == 'build':
        res = build(Raw(a.dir), a.out, home)
        if a.text:
            print(res['text'])
            return 0
    else:
        res = ingest(a.transcript, a.dir, a.out, home)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
