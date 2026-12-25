import json, math, collections, itertools, sys, os, re
ELEV = json.load(open('elev.json')) if os.path.exists('elev.json') else {}
# a stand spot on a hard surface leaves no tracks: nothing has to be shot before it
HARD = re.compile(r'bridge deck|bridge railing|boardwalk|platform|parking lot|road\b|drive\b|turnout|pullout', re.I)
PINS = {r['name']: r for r in json.load(open('pins.json'))} if os.path.exists('pins.json') else {}
HARD_CODES = set(json.load(open('hard.json'))) if os.path.exists('hard.json') else set()
R = math.pi / 180
FILM = {'4x5': (120, 96), '6x17': (168, 56), '6x9': (82.6, 56), '5x7': (170, 120), '8x10': (245, 194)}
def lensinfo(l):
    if l is None: return None
    if l == 'gw690': return ('6x9', 90)
    if '-' in l:
        a, f = l.split('-'); return ({'617': '6x17', '57': '5x7', '810': '8x10'}.get(a, a), int(f))
    return ('4x5', int(l))
def load():
    d = json.load(open('shots_all.json')); by = collections.OrderedDict()
    for r in d:
        if not r['on_day'] or r['code'] is None: continue
        by.setdefault(r['stop'], {})[r['vid']] = r      # same place on several days: one set
    return {k: list(v.values()) for k, v in by.items()}
START = [None]   # where the walk begins: the stop's own pin (parking)
def prep(shots):
    lat0 = sum(s['lat'] for s in shots) / len(shots); kx = 111320 * math.cos(lat0 * R); lng0 = shots[0]['lng']
    pin = PINS.get(shots[0]['stop'])
    START[0] = {'x': (pin['lng'] - lng0) * kx, 'y': (pin['lat'] - lat0) * 111132, 'z': pin.get('z', 0.0)} if pin else None
    for s in shots:
        s['x'] = (s['lng'] - lng0) * kx; s['y'] = (s['lat'] - lat0) * 111132
        fr = []
        main = lensinfo(s['lens'])
        if s['framed'] and main: fr.append({'back': main[0], 'f': main[1], 'orient': s['orient'] or 'landscape', 'h': s['h'], 'p': s['pitch'] or 0})
        for m in (s['more'] or []):
            li = lensinfo(m.get('lens'))
            if li: fr.append({'back': li[0], 'f': li[1], 'orient': m.get('orient') or 'landscape', 'h': m.get('heading', s['h']), 'p': m.get('pitch') or 0})
        if not fr:   # not framed: aim at the subject, lens unknown
            hb = None
            if s['slat'] is not None: hb = (math.atan2((s['slng'] - s['lng']) * kx, (s['slat'] - s['lat']) * 111132) / R) % 360
            fr.append({'back': None, 'f': None, 'orient': 'landscape', 'h': hb, 'p': 3})
        s['fr'] = fr; s['eyeM'] = s['eye'] or 1.73; s['z'] = ELEV.get(s['vid'], 0.0)
        s['hard'] = bool(HARD.search(s['name'] or '')) or s['code'] in HARD_CODES
    return shots
def fov(fr):
    if fr['f'] is None: return 48.0, 39.0
    L, Sh = FILM[fr['back']]; fw, fh = (Sh, L) if fr['orient'] == 'portrait' else (L, Sh)
    return 2 * math.atan(fw / 2 / fr['f']) / R, 2 * math.atan(fh / 2 / fr['f']) / R
def sees(a, b):
    """b's stand spot is on the ground inside one of a's frames (flat ground, within 400 m)"""
    dx, dy = b['x'] - a['x'], b['y'] - a['y']; dist = math.hypot(dx, dy)
    if dist < 1.5 or dist > 400 or b.get('hard'): return None
    brg = math.atan2(dx, dy) / R % 360
    for fr in a['fr']:
        if fr['h'] is None: continue
        hf, vf = fov(fr); off = abs(((brg - fr['h']) + 540) % 360 - 180)
        low = fr['p'] - vf / 2                      # lowest angle the frame sees
        ang = math.atan((b.get('z', 0) - a.get('z', 0) - a['eyeM']) / dist) / R      # the ground at b, seen from a
        if off <= hf / 2 * 1.04 and ang >= low - 0.3 and ang <= fr['p'] + vf / 2: return round(dist)
    return None
def solve(shots):
    n = len(shots); pre = {}   # pre[(i,j)] = i must come before j
    for i in range(n):
        for j in range(n):
            if i != j:
                d = sees(shots[i], shots[j])
                if d: pre[(i, j)] = d
    dropped = []
    for (i, j) in list(pre):   # both see each other: keep the nearer-ground rule out, note it
        if (j, i) in pre and (i, j) in pre:
            if i < j: dropped.append((i, j)); del pre[(i, j)]; del pre[(j, i)]
    star = next((i for i, s in enumerate(shots) if s['star']), None)
    def step(st, s, perm):   # gear cost of shooting s's framings in this order from gear state st
        c = 0.0
        for k in perm:
            fr = s['fr'][k]
            if fr['f'] is not None:
                if st[0] is not None and fr['f'] != st[0] and fr['back'] != '6x9' and st[1] != '6x9': c += 1.0
                if st[1] is not None and fr['back'] != st[1]: c += 0.7
                st = (fr['f'] if fr['back'] != '6x9' else st[0], fr['back'])
        return c, st
    # the starred shot opens with its own main framing (the priority picture), then its other framings
    PERMS = [[p for p in itertools.permutations(range(len(s['fr']))) if not (s['star'] and s['framed'] and p[0] != 0)] for s in shots]
    best = None
    for order in itertools.permutations(range(n)):
        pos = {v: k for k, v in enumerate(order)}
        if any(pos[i] > pos[j] for (i, j) in pre): continue
        base = 0.0
        if START[0]:
            f0 = shots[order[0]]; base += math.hypot(f0['x'] - START[0]['x'], f0['y'] - START[0]['y']) / 100 + (max(0.0, f0.get('z', 0) - START[0]['z']) / 10 if ELEV else 0)
        for k, i in enumerate(order):
            if k:   # walking: 100 m on the flat costs as much as a lens change, and every 10 m climbed the same again
                pv = shots[order[k - 1]]; base += math.hypot(shots[i]['x'] - pv['x'], shots[i]['y'] - pv['y']) / 100 + max(0.0, shots[i].get('z', 0) - pv.get('z', 0)) / 10
        if star is not None: base += 50 * pos[star]   # the starred shot leads unless footprints forbid it
        if best is not None and base >= best[0]: continue
        states = {(None, None): (0.0, [])}   # gear state -> (cost, framing orders so far): looks ahead across shots
        for i in order:
            nxt = {}
            for st, (c, pl) in states.items():
                for perm in PERMS[i]:
                    dc, st2 = step(st, shots[i], perm)
                    if st2 not in nxt or c + dc < nxt[st2][0] - 1e-9: nxt[st2] = (c + dc, pl + [perm])
            states = nxt
        gc, pl = min(states.values(), key=lambda v: v[0])
        cost = base + gc
        if best is None or cost < best[0] - 1e-9: best = (cost, order, pl)
    return best, pre, dropped
def describe(shots, best, pre):
    cost, order, perms = best; out = []; st = (None, None); lens_ch = back_ch = 0
    for k, i in enumerate(order):
        s = shots[i]
        for q in perms[k]:
            fr = s['fr'][q]; note = []
            if fr['f'] is not None:
                if st[0] is not None and fr['f'] != st[0] and fr['back'] != '6x9' and st[1] != '6x9': lens_ch += 1; note.append(f"lens to {fr['f']}")
                if st[1] is not None and fr['back'] != st[1]: back_ch += 1; note.append(f"{fr['back']} back" if fr['back'] != '6x9' else 'the Fuji 6x9')
                st = (fr['f'] if fr['back'] != '6x9' else st[0], fr['back'])
            walk = round(math.hypot(s['x'] - shots[order[k - 1]]['x'], s['y'] - shots[order[k - 1]]['y'])) if k and q == perms[k][0] else 0
            out.append({'code': s['code'], 'name': s['name'], 'star': bool(s['star']), 'framed': s['framed'], 'f': fr['f'], 'back': fr['back'], 'orient': fr['orient'], 'change': note, 'walk': walk})
    return out, lens_ch, back_ch
if __name__ == '__main__':
    places = load(); res = {}
    for name, shots in places.items():
        if len(shots) < 2: continue
        shots = prep(shots); best, pre, dropped = solve(shots)
        steps, lc, bc = describe(shots, best, pre)
        rules = [f"{shots[i]['code']} before {shots[j]['code']} ({d} m in front)" for (i, j), d in pre.items()]
        res[name] = {'order': [shots[i]['code'] for i in best[1]], 'vids': [shots[i]['vid'] for i in best[1]], 'steps': steps, 'lens_changes': lc, 'back_swaps': bc, 'rules': rules,
                     'both_ways': [f"{shots[i]['code']} and {shots[j]['code']}" for i, j in dropped], 'was': [s['code'] for s in sorted(shots, key=lambda s: (s['ppos'], s['code']))]}
        print(f"\n{name}\n  was: {' '.join(res[name]['was'])}\n  now: {' '.join(res[name]['order'])}   lens changes {lc}, back swaps {bc}")
        for st in steps: print(f"    {st['code']:4}{'*' if st['star'] else ' '} {str(st['f']):>4} {str(st['back']):5} {st['orient'][:1]} {'walk '+str(st['walk'])+' m' if st['walk'] else '':12} {'; '.join(st['change'])}{'' if st['framed'] else '  (not framed yet)'}")
        if rules: print('    footprints:', '; '.join(rules))
        if res[name]['both_ways']: print('    each in the other frame:', res[name]['both_ways'])
    json.dump(res, open('orders.json', 'w'), indent=1)
