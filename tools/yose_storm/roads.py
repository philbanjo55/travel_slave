#!/usr/bin/env python3
"""The state highways into Yosemite right now, for the storm message on days there is a call (Phil, 25 Dec 2026).
Source: Caltrans' public feeds (cwwp2.dot.ca.gov): chain controls and lane closures, districts 6 (41) and 10 (140, 120, 49).
  python3 roads.py > roads.json      {"read": true, "at": "...", "roads": {"140": {"state": "open|closed|chains|unread", "text": "..."}, ...}}
Information only: it never changes a call. A road it could not read says so; it is never shown as open."""
import sys, json, subprocess, tempfile, datetime as dt
B = 'https://cwwp2.dot.ca.gov/data/'
FEEDS = {'cc6': 'd6/cc/ccStatusD06.json', 'lcs6': 'd6/lcs/lcsStatusD06.json', 'cc10': 'd10/cc/ccStatusD10.json', 'lcs10': 'd10/lcs/lcsStatusD10.json'}
# road -> (its two feeds, the stretch that matters: south, north, west, east)
ROADS = {'140': ('cc10', 'lcs10', (37.2, 37.9, -120.45, -119.5)),      # Merced - Mariposa - El Portal
         '41': ('cc6', 'lcs6', (36.85, 37.9, -120.1, -119.4)),         # Fresno - Oakhurst - South Entrance
         '120': ('cc10', 'lcs10', (37.6, 38.0, -120.45, -119.5)),      # Groveland - Big Oak Flat Entrance
         '49': ('cc10', 'lcs10', (37.3, 37.6, -120.1, -119.5))}        # Oakhurst - Mariposa (the short cut from 41 to 140)

def fetch(tries=15):
    """All four feeds over ONE connection. The server leaves most new connections hanging and answers a good one in half a
    second, so: give up on a connection after 3 s, try again, and once one is open read everything through it."""
    F = {}
    with tempfile.TemporaryDirectory() as d:
        for k in range(tries):
            want = [n for n in FEEDS if n not in F]
            if not want: break
            subprocess.run(['curl', '-sS', '--http1.1', '--connect-timeout', '3', '-m', '15', '-A', 'storm-watch', '--fail', '--fail-early']
                           + [x for n in want for x in ('-o', f'{d}/{n}', B + FEEDS[n])], capture_output=True)
            for n in want:
                try: F[n] = json.load(open(f'{d}/{n}'))['data']
                except (OSError, ValueError, KeyError): pass
    for n in FEEDS:
        if n not in F: print(f'{n}: not read after {tries} tries', file=sys.stderr)
    return F

def inside(loc, box):
    try: la, lo = float(loc.get('latitude') or loc.get('beginLatitude')), float(loc.get('longitude') or loc.get('beginLongitude'))
    except (TypeError, ValueError): return False
    return box[0] <= la <= box[1] and box[2] <= lo <= box[3]
def yes(c, k): return str((c.get(k) or {}).get('is' + k[0].upper() + k[1:])).lower() == 'true'
def place(s): return ' '.join(w if w.isupper() and len(w) < 3 else w.capitalize() for w in str(s or '').split()) or 'an unnamed place'

def fresh(rows, now, hours=6):
    """the newest record time is recent: a feed that stopped updating is not a read"""
    t = []
    for x in rows:
        r = next(iter(x.values())).get('recordTimestamp') or {}
        try: t.append(dt.datetime.fromisoformat(f"{r['recordDate']} {r['recordTime']}"))
        except (KeyError, ValueError): pass
    return bool(t) and abs((now - max(t)).total_seconds()) < hours * 3600

def road(n, F, now):
    a, b, box = ROADS[n]; cc, lcs = F.get(a), F.get(b)
    shut, chains, ok = [], [], []
    if cc and fresh(cc, now):
        ok.append('cc')
        for x in cc:
            v = x['cc']; L = v['location']
            if L.get('route') != 'SR-' + n or not inside(L, box) or str(v.get('inService')).lower() != 'true': continue
            s = str(v['statusData'].get('status') or '').upper()
            if 'CLOSURE GATE IN PARK' in L['locationName'].upper(): continue      # Tioga Road, shut every winter
            if 'CLOSED' in s: shut.append('at ' + place(L['nearbyPlace']))
            elif s in ('R-1', 'R-2', 'R-3'): chains.append((s, 'the park gate' if 'PARK BOUNDARY' in L['locationName'].upper() else place(L['nearbyPlace'])))
            elif s != 'R-0': ok = [k for k in ok if k != 'cc']             # a status this script does not know is not "open"
    if lcs and fresh(lcs, now):
        ok.append('lcs')
        for x in lcs:
            v = x['lcs']; L = v['location']['begin']; E = v['location']['end']; c = v['closure']
            if L.get('beginRoute') != 'SR-' + n or not (inside(L, box) or inside({'latitude': E.get('endLatitude'), 'longitude': E.get('endLongitude')}, box)): continue
            if c.get('typeOfClosure') != 'Full' or c.get('typeOfWork') == 'Winter Closure': continue
            if not yes(c, 'code1097') or yes(c, 'code1098') or yes(c, 'code1022'): continue        # begun, not finished, not called off
            if 'ramp' in str(c.get('facility')).lower() or 'street' in str(c.get('facility')).lower() or 'connector' in str(c.get('facility')).lower(): continue
            p, q = place(L.get('beginNearbyPlace')), place(E.get('endNearbyPlace'))
            shut.append((f'between {p} and {q}' if p != q else f'near {p}') + f" ({str(c.get('typeOfWork') or 'no reason given').lower()})")
    if shut: return dict(state='closed', text='CLOSED ' + '; '.join(dict.fromkeys(shut)))
    if len(ok) < 2: return dict(state='unread', text='not read' + (f"; chain controls near {', '.join(dict.fromkeys(p for s, p in chains))}" if chains else ''))
    if chains:
        w = max(s for s, p in chains)
        return dict(state='chains', text={'R-1': 'open, chain control (snow tires or chains)', 'R-2': 'open, chain control (4WD / AWD with snow tires may pass, chains in the car)', 'R-3': 'open, chains on EVERY vehicle'}[w]
                    + ' near ' + ', '.join(dict.fromkeys(p for s, p in chains if s == w)))
    return dict(state='open', text='open, no chain control')

def lines(r):
    """-> (warnings that go up with the action, the line that goes last)"""
    if not r or not r.get('read'):
        return [], "Roads: I could not read the state's road feed. Check quickmap.dot.ca.gov before you drive."
    R = r['roads']; show = [n for n in ('140', '41', '120') if n in R] + [n for n in ('49',) if n in R and R[n]['state'] in ('closed', 'chains')]
    warn = [f"Warning: Highway {n} is closed right now, {R[n]['text'][7:]}. Check quickmap.dot.ca.gov before you pay for anything you cannot cancel." for n in show if R[n]['state'] == 'closed' and n != '49']
    return warn, f"Roads right now (the state's feed, {r['at']}): " + '. '.join(f"Highway {n} {R[n]['text']}" for n in show) + '.'

def read(F=None, now=None):
    if F is None:
        F = fetch()
    if now is None:
        from zoneinfo import ZoneInfo
        now = dt.datetime.now(ZoneInfo('America/Los_Angeles')).replace(tzinfo=None)
    R = {n: road(n, F, now) for n in ROADS}
    return dict(read=any(v['state'] != 'unread' for v in R.values()), at=f"{now:%-I:%M %p} Pacific", roads=R)

if __name__ == '__main__':
    print(json.dumps(read(), indent=1))
