#!/usr/bin/env python3
"""Builds the lookups email that follows a fly call: room, flights, car. Wording is fixed here, not written by a model.

  python3 lookup_block.py --dates DATES.json [--flights FLIGHTS.json] [--car CAR.json] [--stay STAY.json] [--site SITE.json] [--read "7:31 AM ET"]

DATES   = output of fly_dates.py.
FLIGHTS = output of flights_block.py build (uses its "text").
CAR     = output of turo_host.js (uses snow_list, page_text, two_wheel_drive_left_out, note).
STAY    = written by the session from the connector answers, numbers only, null where a search failed:
  {"expedia_valley": [{"name": "Yosemite Valley Lodge", "nightly": 480, "total": 2402, "url": "https://..."}, ...] | null,
   "tripadvisor_lodge_lowest": 1831 | 0 (found, no price) | null (not read), "tripadvisor_url": "https://..." | null,
   "el_portal": [{"name": "Cedar Lodge", "nightly": 239, "total": 1085, "url": "https://..."}, ...] | null,
   "el_portal_tonight": [...] | null        (only for a fly-today option: one night, tonight),
   "lodge_site": {"checked": "Fri 25 Dec, 6:20 PM ET", "checked_date": "2026-12-25",
                  "nights": [{"date": "2027-01-12", "lodge": "Open|Limited|No", "ahwahnee": "...", "curry": "..."}, ...]} | null}
   --site SITE.json gives lodge_site as a file instead (what site.sh fetches; "nights" may be a {date: {...}} map).
   lodge_site = the Lodge's OWN calendar, copied from the availability doc a Claude with a browser on Phil's side keeps
   (the cloud cannot read that site). Only the nights of the stay. It is shown with its age: it is not a live read.
A missing or broken part never stops the email: that part says it could not be read.
Prints {"subject", "body" (plain text), "html" (the same content laid out; null if it could not be made)}. Rules settled with Phil on 25 Dec 2026 (docs/tests/trip_lookups_proof_2026-12-25.md)."""
import sys, json, re, base64, urllib.parse, datetime as dt
D = dt.date.fromisoformat
def f(x): x = D(x) if isinstance(x, str) else x; return f"{x:%a} {x.day} {x:%b}"
def money(v):
    try: return "${:,.0f}".format(float(v))
    except Exception: return None
def load(a, key):
    if key not in a: return None, 'not given'
    try: return json.load(open(a[a.index(key) + 1])), None
    except Exception as e: return None, f"{type(e).__name__}: {str(e)[:60]}"

LODGE_URL = 'https://www.travelyosemite.com/stay/yosemite-valley-lodge'
VALLEY = ('Yosemite Valley Lodge', 'Curry Village', 'The Ahwahnee')

def link_ok(u): return isinstance(u, str) and u.startswith('https://') and len(u) < 600 and not any(c in u for c in '"<> \n')
# Exact-search links: route and day filled in. Phil tapped all four formats on 25 Dec 2026 and each opened the right search
# (Google and Expedia show the cloud browser a bot check, so a format can only be checked by him: do not change one untested).
def _vint(n):
    out = b''
    while True:
        b = n & 0x7f; n >>= 7
        if not n: return out + bytes([b])
        out += bytes([b | 0x80])
def _num(k, n): return _vint(k << 3) + _vint(n)
def _msg(k, body): body = body.encode() if isinstance(body, str) else body; return _vint((k << 3) | 2) + _vint(len(body)) + body
def google_url(o, d, day):
    """Google Flights, one way, one stop at most: its search is a small packed message in the "tfs" parameter"""
    air = lambda c: _num(1, 1) + _msg(2, c)
    leg = _msg(2, str(day)) + _num(5, 1) + _msg(13, air(o)) + _msg(14, air(d))
    body = _num(1, 28) + _num(2, 2) + _msg(3, leg) + _num(8, 1) + _num(9, 1) + _num(14, 1) + _msg(16, b'\x08' + b'\xff' * 9 + b'\x01') + _num(19, 2)
    return 'https://www.google.com/travel/flights/search?tfs=' + base64.urlsafe_b64encode(body).decode().rstrip('=') + '&hl=en&curr=USD'
def kayak_url(o, d, day): return f'https://www.kayak.com/flights/{o}-{d}/{day}?sort=bestflight_a'
def united_url(o, d, day): return f'https://www.united.com/en/us/fsr/choose-flights?f={o}&t={d}&d={day}&tt=1&sc=7&px=1&taxng=1&idx=1'
def american_url(o, d, day):
    s = json.dumps([{'orig': o, 'origNearby': False, 'dest': d, 'destNearby': False, 'date': str(day)}], separators=(',', ':'))
    return 'https://www.aa.com/booking/search?' + urllib.parse.urlencode(dict(locale='en_US', pax=1, adult=1, type='OneWay', searchType='Revenue', cabin='', carriers='ALL', slices=s))
def airline_url(code, o, d, day):
    """the page a flight's airline name opens: its own site for United and American, else that day's Google Flights search"""
    return {'UA': united_url, 'AA': american_url}.get(str(code), google_url)(o, d, day)

def hotel_links(rows):
    """{lower-case name: url} for rows that carry a usable https link"""
    return {str(r['name']).strip().lower(): r['url'] for r in (rows or []) if isinstance(r, dict) and r.get('name') and link_ok(r.get('url'))}

def hotels(rows, want=None):
    """'Name $480 a night, $2,402 total · ...'; with want: every wanted name, 'not showing' when absent"""
    out = []; seen = {}
    for r in rows or []:
        if isinstance(r, dict) and r.get('name'): seen[str(r['name']).strip()] = r
    names = want or list(seen)
    for n in names:
        r = next((v for k, v in seen.items() if k.lower() == n.lower() or n.lower() in k.lower()), None)
        if not r: out.append(f"{n}: not showing"); continue
        ni, to = money(r.get('nightly')), money(r.get('total'))
        out.append(f"{n}: " + (f"{ni} a night" if ni else 'price not read') + (f", {to} total" if to else ''))
    return out

def site_rows(site, rin, rout, today=None):
    """the stay's nights from the Lodge's-own-calendar copy; None when there is nothing usable"""
    if not isinstance(site, dict) or not isinstance(site.get('nights'), (list, dict)): return None
    got = {}
    items = [dict(v, date=k) for k, v in site['nights'].items() if isinstance(v, dict)] if isinstance(site['nights'], dict) else site['nights']
    for n in items:
        try: got[D(str(n['date']))] = n
        except Exception: continue
    nights = [rin + dt.timedelta(days=k) for k in range((rout - rin).days)]
    def word(v):
        v = str(v or '?').strip().lower()
        return {'open': 'open', 'limited': 'few left', 'no': 'no rooms'}.get(v, v if v != '?' else 'not read')
    rows = [dict(date=x, lodge=word(got[x].get('lodge')), ahwahnee=word(got[x].get('ahwahnee')), curry=word(got[x].get('curry'))) for x in nights if x in got]
    if not rows: return None
    age = str(site.get('checked') or 'at an unknown time')
    try:
        days = (dt.date.today() - D(site['checked_date'])).days
        age += ' (today)' if days <= 0 else ' (yesterday)' if days == 1 else f' ({days} days ago: OLD)'
    except Exception: pass
    return dict(rows=rows, missing=[x for x in nights if x not in got], age=age)

def car_lines(car, d):
    if not isinstance(car, dict): return None
    L = []; text = car.get('page_text') or ((car.get('daytime_check') or {}).get('page_text')) or ''
    tot = {}
    for m in re.finditer(r'(\d{4}) \d+ \d+ [\d.]+ \((\d+)\) (?:\$[\d,]+)?\$([\d,]+) total', text):
        tot[(m.group(1), m.group(2))] = m.group(3)                      # (year, trips) -> total as shown
    rows = car.get('snow_list'); rows = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    text = text if isinstance(text, str) else ''
    for r in rows:
        yr = str(r.get('car', '')).split(' ')[0]; t = tot.get((yr, str(r.get('trips'))))
        price = f"${t} total" if t else (f"about {money(r['daily'])} a day" if r.get('daily') else 'price not read')
        L.append(f"  {r.get('drive', '?'):<4} {r.get('car', '?')}  {price}")
    if not rows: L.append("  None of her 4WD or AWD cars is free for these dates.")
    n2 = car.get('two_wheel_drive_left_out')
    if isinstance(n2, int) and n2 > 0: L.append(f"  Not listed: {n2} two-wheel-drive car{'s' if n2 != 1 else ''}.")
    if isinstance(car.get('note'), str) and car['note']: L.append("  " + car['note'])
    return L

def build(d, flights=None, car=None, stay=None, read=None, errs=None):
    errs = errs or {}
    out, home, rin, rout = D(d['out']), D(d['home']), D(d['room_in']), D(d['room_out'])
    nights = (rout - rin).days; test = bool(d.get('test')); today_opt = bool(d.get('first_night_outside'))
    L = []
    if test: L.append("THIS IS A TEST of the lookups email. The dates are made up: there is no storm call behind it.")
    L.append("Storm watch lookups" + (f", read {read}" if read else '') + ". Prices move. You book; I only look.")
    L.append((f"Fly today ({f(out)})" if today_opt else f"Fly {f(out)}") + f", home {f(home)} or later. Valley room {f(rin)} to {f(rout)} ({nights} night{'s' if nights != 1 else ''}).")
    L.append("Book in this order: room, then flight, then car. No room that works: no trip.")
    L.append('')
    # ---------------------------------------------------------------- room
    L.append("ROOM")
    L.append("1. Yosemite Valley Lodge, its own site. The only place with its real rooms; I cannot read it, you can:")
    L.append("   " + LODGE_URL)
    L.append(f"   Pick: arrive {f(rin)}, leave {f(rout)}, 1 adult.")
    s = stay if isinstance(stay, dict) else {}
    ls = site_rows(s.get('lodge_site'), rin, rout)
    if ls:
        L.append(f"   The Lodge's own calendar, read {ls['age']} through your browser (not live: check before you count on it):")
        for r in ls['rows']: L.append(f"   {f(r['date'])}: Lodge {r['lodge']}; Ahwahnee {r['ahwahnee']}; Curry Village {r['curry']}")
        if ls['missing']: L.append(f"   Not in that read: {', '.join(f(x) for x in ls['missing'])}.")
    L.append("2. Booking sites (they hold only a share of the rooms: empty here does not mean full):")
    ev = s.get('expedia_valley')
    L.append("   Expedia, in the valley: " + ('; '.join(hotels(ev, VALLEY)) + '.' if isinstance(ev, list) else "could not be read."))
    ta = s.get('tripadvisor_lodge_lowest')
    L.append("   Tripadvisor, the Lodge: " + ("could not be read." if ta is None else "no price showing." if not ta else f"from {money(ta)} for the stay, before taxes."))
    ep = s.get('el_portal')
    L.append("3. If the valley is full: El Portal, just outside the west gate on Highway 140 (ordinary hotels, real prices):")
    L.append("   " + ('; '.join(hotels(ep)) + '.' if isinstance(ep, list) and ep else "none showing." if isinstance(ep, list) else "could not be read."))
    if today_opt:
        et = s.get('el_portal_tonight')
        L.append(f"Tonight ({f(out)}) you sleep outside the park. El Portal tonight: " + ('; '.join(hotels(et)) + '.' if isinstance(et, list) and et else "none showing; try Mariposa or Fresno." if isinstance(et, list) else "could not be read; try El Portal, Mariposa or Fresno."))
    L.append('')
    # ---------------------------------------------------------------- flights
    L.append("FLIGHTS")
    ft = flights_text(flights, out, home, today_opt)
    L.append(ft if ft else "The flight lists could not be read" + (f" ({errs['flights']})" if errs.get('flights') else '') + ". Check the airlines yourself: National first, then Dulles, to Fresno.")
    L.append("Prices are the lowest fare on each flight; the changeable fare costs more and is not in my feed.")
    L.append('')
    # ---------------------------------------------------------------- car
    L.append(f"CAR (your Turo host, airport pickup {f(out)}, return {f(home)})")
    cl = car_lines(car, d)
    if cl is None: L.append("  Her cars could not be read" + (f" ({errs['car']})" if errs.get('car') else '') + ". Open her page in the Turo app.")
    else: L.extend(cl)
    if isinstance(car, dict) and link_ok(car.get('host_url')): L.append("  Her cars for these dates: " + car['host_url'])
    L.append("  Add the chains extra when you book ($25 when you last paid). Every car of hers can have them.")
    L.append("  Any pickup or return hour is fine with her (lockbox, car parked at the airport). If Turo will not take your hour, book the nearest one and message her the real time.")
    if test: L += ['', "End of test. Nothing here is a call to fly."]
    sub = ("TEST: " if test else '') + f"Storm watch lookups: room, flights, car for {f(out)}"
    return dict(subject=sub, body='\n'.join(L))

# ---------------------------------------------------------------------------------------------- the same content as HTML
import html as _H
AIRLINE = {'AA': 'American', 'UA': 'United', 'AS': 'Alaska', 'DL': 'Delta', 'WN': 'Southwest'}
CITY = {'DFW': 'Dallas', 'PHX': 'Phoenix', 'DEN': 'Denver', 'SFO': 'San Francisco', 'LAX': 'Los Angeles', 'ORD': 'Chicago', 'SLC': 'Salt Lake City',
        'SAN': 'San Diego', 'SEA': 'Seattle', 'LAS': 'Las Vegas', 'CLT': 'Charlotte', 'IAH': 'Houston', 'ATL': 'Atlanta', 'MSP': 'Minneapolis'}
def e_(s): return _H.escape(str(s), quote=False)
def t12(s):
    m = re.match(r'^\s*(\d{1,2}):(\d{2})\s*([AaPp][Mm])?\s*$', str(s).replace('\u202f', ' '))
    if not m: return str(s)
    h, mi, ap = int(m.group(1)), m.group(2), m.group(3)
    if ap: return f"{h}:{mi} {ap.upper()}"
    return f"{h % 12 or 12}:{mi} {'AM' if h < 12 else 'PM'}"
def lay(v):
    try: v = int(v)
    except Exception: return 'layover not given'
    return f"{v // 60}h {v % 60:02d}m" if v >= 60 else f"{v}m"
def change_words(r):
    c = str(r.get('change') or 'unknown')
    if c == 'no': return 'no changes'
    if c == 'free': return 'free changes'
    if c == 'fee': return 'change fee ' + (money(r.get('change_fee')) or '')
    return 'change rule not given'

H2 = 'font-size:13px;letter-spacing:1px;text-transform:uppercase;color:#5f6670;font-weight:700;margin:22px 0 8px 0;border-bottom:2px solid #d9dde2;padding:0 0 4px 0;'
G = '<font color="#667085">'          # grey second line; short tags keep the email small enough to pass on exactly
def table(rows):
    """rows of cells (html, attrs); compact markup on purpose: one flight row is about 200 bytes"""
    return '<table width="100%" cellpadding="5" cellspacing="0" style="font-size:14px;border-collapse:collapse">' + ''.join(
        '<tr valign="top">' + ''.join(f'<td{" " + at if at else ""}>{c}</td>' for c, at in r) + '</tr>' for r in rows) + '</table>'

def mins(s):
    m = re.match(r'^(\d{1,2}):(\d{2})$', t24(s)); return int(m.group(1)) * 60 + int(m.group(2)) if m else None
def t24(s):
    m = re.match(r'^\s*(\d{1,2}):(\d{2})\s*([AaPp])?', str(s).replace('\u202f', ' '))
    if not m: return ''
    h = int(m.group(1)); h = h % 12 + (12 if m.group(3).lower() == 'p' else 0) if m.group(3) else h
    return f"{h:02d}:{m.group(2)}"

def flight_cost(r, home):
    """What a flight costs him, in dollars: the fare plus a price on what makes it worse. Lower is better.
    Phil, 25 Dec 2026: "Just give the best like 3 options not all of them"; National before Dulles is his; the dollar
    weights are Claude's, chosen for a storm trip (about 2 to 2.5 h by road between Fresno airport and the valley)."""
    c = float(r['price']); a, dp, lay_ = mins(r['arrive']), mins(r['depart']), r.get('layover_min')
    if r['port'] == 'IAD': c += 60                                                  # National first
    if not isinstance(lay_, (int, float)): c += 50
    elif lay_ < 45: c += 75                                                         # a tight connection can lose the trip
    elif lay_ > 180: c += 30
    if home:
        if dp < 9 * 60: c += 100                                                    # out of the valley in the middle of the night
    else:
        c += 15 * max(0, a - 13 * 60) / 60                                          # every hour later into Fresno
        if a >= 20 * 60: c += 60                                                    # a mountain road late at night
        if dp < 6 * 60: c += 40
    return c

def best_flights(flights, home, n=3, not_before=0):
    """(the n best of both airports, best first; how many were found; the airports whose list may be missing some)"""
    Ls = (flights or {}).get('lists') if isinstance(flights, dict) else None
    if not isinstance(Ls, dict): return None
    rows = []; short = []; seen = 0
    for port in ('DCA', 'IAD'):
        L = Ls.get(('home_' if home else 'out_') + port)
        if isinstance(L, dict): seen += 1
        if not isinstance(L, dict) or not L.get('proven'): short.append(port)
        for r in ((L.get('rows') if isinstance(L, dict) else None) or []):
            try: float(r['price']); ok = mins(r['arrive']) is not None and mins(r['depart']) is not None
            except Exception: ok = False
            if ok and mins(r['depart']) >= not_before: rows.append(dict(r, port=port))
    if not seen: return None
    rows.sort(key=lambda r: (flight_cost(r, home), r['arrive'], r['depart']))
    picks = []
    for r in rows:                                                                  # same last flight = same option: keep the better way to it
        if not any((r['airline'], r['via'], r['arrive']) == (q['airline'], q['via'], q['arrive']) and r['port'] == q['port'] for q in picks): picks.append(r)
        if len(picks) == n: break
    if rows:
        lo = min(float(r['price']) for r in rows); first = min(mins(r['arrive']) for r in rows)
        for r in picks: r['tag'] = ', '.join(x for x, y in (('cheapest', float(r['price']) == lo), ('lands first', mins(r['arrive']) == first)) if y)
    return picks, len(rows), short
PORT = {'DCA': 'National', 'IAD': 'Dulles'}
TODAY_FROM = 9 * 60 + 30          # a fly-today option: the email lands about 7:30 AM, so nothing leaving before 9:30 AM is offered
def pick_head(n, total, short):
    s = f"best {n} of {total} found" if total > n else f"{n} found"
    return s + (f"; the {' and '.join(PORT[x] for x in short)} search may have missed some" if short else '')

def flights_text(flights, out, home, today=False):
    L = []
    for back, day in ((False, out), (True, home)):
        b = best_flights(flights, back, not_before=TODAY_FROM if today and not back else 0)
        if b is None: return None
        picks, total, short = b
        L.append(f"{'Home' if back else 'To Fresno'}, {f(day)}: " + ('none found' if not picks else pick_head(len(picks), total, short)))
        for k, r in enumerate(picks, 1):
            o, d2 = ('FAT', r['port']) if back else (r['port'], 'FAT')
            L.append(f"  {k}. {AIRLINE.get(r['airline'], r['airline'])} {o} {t12(r['depart'])} to {d2} {t12(r['arrive'])}, via {CITY.get(str(r['via']), r['via'])} {lay(r.get('layover_min'))}, {money(r['price'])}, {change_words(r)}" + (f" ({r['tag']})" if r.get('tag') else ''))
            L.append(f"     {airline_url(r['airline'], o, d2, day)}")
        for port in ('DCA', 'IAD'):
            o, d2 = ('FAT', port) if back else (port, 'FAT')
            L.append(f"  All flights, {PORT[port]}: Google {google_url(o, d2, day)} ; Kayak {kayak_url(o, d2, day)}")
    return '\n'.join(L)

def picks_html(flights, back, day, today=False):
    b = best_flights(flights, back, not_before=TODAY_FROM if today and not back else 0)
    title = f"{'Home' if back else 'To Fresno'}, {e_(f(day))}"
    if b is None: return None
    picks, total, short = b
    h = f'<p style="margin:14px 0 4px 0;"><b>{title}</b> <span style="color:#5f6670;">({e_(pick_head(len(picks), total, short)) if picks else "none found"})</span></p>'
    body = []
    for r in picks:
        o, d2 = ('FAT', r['port']) if back else (r['port'], 'FAT')
        tag = f'<br><font color="#1b7a43"><b>{e_(r["tag"])}</b></font>' if r.get('tag') else ''
        body.append([(f'<b>{e_(t12(r["depart"]))} {o}</b><br><b>{e_(t12(r["arrive"]))} {d2}</b>', 'nowrap'),
                     (f'<b><a href="{e_(airline_url(r["airline"], o, d2, day))}">{e_(AIRLINE.get(r["airline"], r["airline"]))}</a></b><br>via {e_(CITY.get(str(r["via"]), r["via"]))}, {e_(lay(r.get("layover_min")))}', ''),
                     (f'<b>{e_(money(r["price"]))}</b><br>{e_(change_words(r))}{tag}', 'align="right" nowrap')])
    if body: h += table(body)
    links = []
    for port in ('DCA', 'IAD'):
        o, d2 = ('FAT', port) if back else (port, 'FAT')
        links.append(f'{PORT[port]}: <a href="{e_(google_url(o, d2, day))}">Google</a>, <a href="{e_(kayak_url(o, d2, day))}">Kayak</a>')
    return h + '<p style="margin:2px 0 8px 0;font-size:14px;color:#5f6670;">All flights. ' + ' &nbsp; '.join(links) + '</p>'

def build_html(d, flights=None, car=None, stay=None, read=None, errs=None):
    errs = errs or {}
    out, home, rin, rout = D(d['out']), D(d['home']), D(d['room_in']), D(d['room_out'])
    nights = (rout - rin).days; test = bool(d.get('test')); today_opt = bool(d.get('first_night_outside'))
    P = 'margin:0 0 8px 0;'
    o = ['<div style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;font-size:16px;line-height:1.45;color:#1a1d21;max-width:600px;">']
    if test: o.append('<div style="background:#f3e8ff;border-left:4px solid #7a3fb0;border-radius:6px;padding:10px 12px;margin:0 0 12px 0;"><b>THIS IS A TEST</b> of the lookups email. The dates are made up: there is no storm call behind it.</div>')
    o.append('<div style="background:#14506b;color:#ffffff;border-radius:10px;padding:14px 16px;margin:0 0 14px 0;">'
             '<div style="font-size:12px;letter-spacing:1px;text-transform:uppercase;opacity:0.85;margin:0 0 4px 0;">Storm watch lookups</div>'
             f'<div style="font-size:19px;font-weight:700;line-height:1.3;">Room, flights and car for {e_(f(out))}</div></div>')
    o.append(f'<p style="{P}">' + (f'Fly today ({e_(f(out))})' if today_opt else f'Fly <b>{e_(f(out))}</b>') + f', home <b>{e_(f(home))}</b> or later. Valley room {e_(f(rin))} to {e_(f(rout))} ({nights} night{"s" if nights != 1 else ""}).</p>')
    o.append('<div style="background:#e9f5ee;border-left:4px solid #1b7a43;border-radius:6px;padding:10px 12px;margin:0 0 6px 0;"><b>Book in this order:</b> room, then flight, then car. No room that works: no trip.</div>')
    o.append(f'<p style="margin:6px 0 0 0;font-size:13px;color:#5f6670;">' + (f'Read {e_(read)}. ' if read else '') + 'Prices move. You book; I only look.</p>')
    # room
    s = stay if isinstance(stay, dict) else {}
    o.append(f'<div style="{H2}">1. Room</div>')
    o.append(f'<p style="{P}"><b>Yosemite Valley Lodge, its own site.</b> The only place with its real rooms. I cannot read it; you can:</p>')
    o.append(f'<p style="margin:0 0 6px 0;"><a href="{LODGE_URL}" style="display:inline-block;background:#14506b;color:#ffffff;text-decoration:none;font-weight:700;border-radius:8px;padding:10px 16px;">Open the Lodge\'s booking page</a></p>')
    o.append(f'<p style="{P}">Pick: arrive <b>{e_(f(rin))}</b>, leave <b>{e_(f(rout))}</b>, 1 adult.</p>')
    ls = site_rows(s.get('lodge_site'), rin, rout)
    if ls:
        col = lambda w: '#1b7a43' if w == 'open' else '#b25a00' if w == 'few left' else '#a8261f' if w == 'no rooms' else '#5f6670'
        o.append(f'<p style="margin:12px 0 4px 0;"><b>The Lodge\'s own calendar</b> <span style="color:#5f6670;">(read {e_(ls["age"])} through your browser; not live, so check before you count on it)</span></p>')
        rows_ = [[('<b>Night</b>', ''), ('<b>Lodge</b>', ''), ('<b>Ahwahnee</b>', ''), ('<b>Curry</b>', '')]]
        for r in ls['rows']:
            rows_.append([(e_(f(r['date'])), 'nowrap')] + [(f'<font color="{col(r[k])}"><b>{e_(r[k])}</b></font>', '') for k in ('lodge', 'ahwahnee', 'curry')])
        o.append(table(rows_))
        if ls['missing']: o.append(f'<p style="{P}color:#5f6670;">Not in that read: {e_(", ".join(f(x) for x in ls["missing"]))}.</p>')
    ev = s.get('expedia_valley'); ta = s.get('tripadvisor_lodge_lowest'); ep = s.get('el_portal')
    o.append(f'<p style="margin:12px 0 4px 0;"><b>Booking sites</b> <span style="color:#5f6670;">(only a share of the rooms: empty here does not mean full)</span></p>')
    rows = []
    if isinstance(ev, list):
        hl = hotel_links(ev)
        for x in hotels(ev, VALLEY):
            n, v = x.split(': ', 1); u = next((hl[k] for k in hl if k == n.lower() or n.lower() in k), None)
            rows.append([((f'<a href="{u}">{e_(n)}</a>' if u else e_(n)) + f'<br>{G}Expedia</font>', ''), (e_(v), 'align="right"')])
    else: rows.append([('Expedia, in the valley', ''), ('<font color="#a8261f">could not be read</font>', 'align="right"')])
    tu = s.get('tripadvisor_url')
    rows.append([((f'<a href="{tu}">Yosemite Valley Lodge</a>' if link_ok(tu) else 'Yosemite Valley Lodge') + f'<br>{G}Tripadvisor</font>', ''),
                 (('<font color="#a8261f">could not be read</font>', 'align="right"') if ta is None else ('no price showing', 'align="right"') if not ta else (f'from {e_(money(ta))} for the stay, before taxes', 'align="right"'))])
    o.append(table(rows))
    o.append(f'<p style="margin:12px 0 4px 0;"><b>If the valley is full: El Portal</b> <span style="color:#5f6670;">(just outside the west gate on Highway 140; ordinary hotels, real prices)</span></p>')
    if isinstance(ep, list) and ep:
        hl = hotel_links(ep)
        o.append(table([[((f'<a href="{hl[x.split(": ", 1)[0].lower()]}">{e_(x.split(": ", 1)[0])}</a>' if x.split(': ', 1)[0].lower() in hl else e_(x.split(': ', 1)[0])), ''), (e_(x.split(': ', 1)[1]), 'align="right"')] for x in hotels(ep)]))
    else: o.append(f'<p style="{P}color:#5f6670;">' + ('None showing.' if isinstance(ep, list) else 'Could not be read.') + '</p>')
    if today_opt:
        et = s.get('el_portal_tonight')
        o.append(f'<p style="margin:12px 0 4px 0;"><b>Tonight ({e_(f(out))}) you sleep outside the park.</b> El Portal tonight:</p>')
        if isinstance(et, list) and et: o.append(table([[(e_(x.split(': ', 1)[0]), ''), (e_(x.split(': ', 1)[1]), 'align="right"')] for x in hotels(et)]))
        else: o.append(f'<p style="{P}color:#5f6670;">' + ('None showing; try Mariposa or Fresno.' if isinstance(et, list) else 'Could not be read; try El Portal, Mariposa or Fresno.') + '</p>')
    # flights
    o.append(f'<div style="{H2}">2. Flights</div>')
    go, back = picks_html(flights, False, out, today_opt), picks_html(flights, True, home)
    if go and back:
        o.append('<p style="margin:0;">Best first. Tap the airline to open that route and day.</p>'); o.append(go); o.append(back)
    else:
        o.append(f'<p style="{P}color:#a8261f;">The flight lists could not be read' + (f' ({e_(errs["flights"])})' if errs.get('flights') else '') + '. Check the airlines yourself: National first, then Dulles, to Fresno.</p>')
    o.append('<p style="margin:6px 0 0 0;font-size:13px;color:#5f6670;">Prices are the lowest fare on each flight; the changeable fare costs more and is not in my feed.</p>')
    # car
    o.append(f'<div style="{H2}">3. Car</div>')
    o.append(f'<p style="{P}">Your Turo host, airport pickup {e_(f(out))}, return {e_(f(home))}.</p>')
    cl = car_lines(car, d)
    if cl is None: o.append(f'<p style="{P}color:#a8261f;">Her cars could not be read' + (f' ({e_(errs["car"])})' if errs.get('car') else '') + '. Open her page in the Turo app.</p>')
    else:
        rows = []; notes = []
        for ln in cl:
            m = re.match(r'^\s*(4WD|AWD)\s+(.*?)\s{2}(.*)$', ln)
            if m: rows.append([(f'<b>{m.group(1)}</b>', 'nowrap'), (e_(m.group(2)), ''), (f'<b>{e_(m.group(3))}</b>', 'align="right" nowrap')])
            else: notes.append(ln.strip())
        if rows: o.append(table(rows))
        for n in notes: o.append(f'<p style="{P}color:#5f6670;">{e_(n)}</p>')
    if isinstance(car, dict) and link_ok(car.get('host_url')):
        o.append(f'<p style="margin:2px 0 8px 0;"><a href="{car["host_url"]}" style="display:inline-block;background:#14506b;color:#ffffff;text-decoration:none;font-weight:700;border-radius:8px;padding:8px 12px;margin:2px 4px 6px 0;font-size:14px;">Open her cars for these dates</a></p>')
    o.append(f'<p style="{P}"><b>Chains:</b> add the chains extra when you book ($25 when you last paid). Every car of hers can have them.</p>')
    o.append(f'<p style="{P}"><b>Hours:</b> any pickup or return hour is fine with her (lockbox, car parked at the airport). If Turo will not take your hour, book the nearest one and message her the real time.</p>')
    if test: o.append('<p style="margin:16px 0 0 0;color:#7a3fb0;"><b>End of test.</b> Nothing here is a call to fly.</p>')
    o.append('</div>')
    return '\n'.join(o)

def main():
    a = sys.argv[1:]
    d, e = load(a, '--dates')
    if not isinstance(d, dict) or not d.get('lookups'):
        print(json.dumps(dict(subject=None, body=None, error='no usable dates: ' + str(e or (d or {}).get('why'))))); sys.exit(1)
    errs = {}
    fl, errs['flights'] = load(a, '--flights'); car, errs['car'] = load(a, '--car'); stay, errs['stay'] = load(a, '--stay')
    site, _ = load(a, '--site')
    if isinstance(site, dict) and site.get('nights'):
        stay = dict(stay) if isinstance(stay, dict) else {}
        stay['lodge_site'] = site
    read = a[a.index('--read') + 1] if '--read' in a else None
    try:
        m = build(d, fl, car, stay, read, errs)
        try: m['html'] = build_html(d, fl, car, stay, read, errs)
        except Exception: m['html'] = None          # the plain text still goes out
    except Exception as ex:
        m = dict(subject='Storm watch lookups: could not be built', body=f"The lookups could not be put together ({type(ex).__name__}: {str(ex)[:80]}). The fly call you got stands as it was. Check the Lodge ({LODGE_URL}), the airlines and your Turo host yourself.")
    print(json.dumps(m, indent=1))

if __name__ == '__main__':
    main()
