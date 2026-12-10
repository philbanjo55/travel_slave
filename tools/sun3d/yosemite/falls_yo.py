#!/usr/bin/env python3
"""Waterfall ribbons for the 3D view (Phil, 10 Dec 2026: "make waterfalls obvious for framing").

One small JSON file per region (terrain_regions.falls_path): every named waterfall of OpenStreetMap (Overture Maps base /
water, class 'waterfall') traced brink -> base along the creek line it sits on, heights from the sharpest grid there (the
range boxes' 5 m USGS 3DEP DEM, else the wide grid). The page (tools/sun3d/app_view.js, 'Waterfall ribbons') draws each as
a white ribbon hugging the wall, at least ~3 px wide at any distance. Drawing only: never in lit() / the sun times.

  falls_yo.py <rows.json (sql_yo.py / live rows)> <files dir> <overture_water.json> <out falls json> [--report report.txt]

How a fall is found: the creek line through the fall's node (OpenStreetMap puts the node on the line), joined with the
lines that touch its ends, densified at 2 m; the ground's slope at each point (5 m DEM, +-5 m); the steep runs (over
`thr` degrees: 40 for a fall, 25 for a cascade) joined across gaps up to `gap` m; the run with the biggest drop within
`win` m of the node is the fall. Brink = its top, base = where it ends. Heights are made to fall monotonically, outward
= the ground's downhill direction (smoothed). A cascade never overlaps a fall drawn before it (Middle Cascades between the
upper and lower Yosemite Falls).

File: {v: 1, region, credit, falls: [{name, kind 'fall' | 'cascade', w (m, spring width), int (intermittent in OSM),
drop (m), p: [lat, lng, h, ...] brink first, o: [outward azimuth deg per point]}]}
"""
import json, math, sys, argparse
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from build_trip_terrain import read_png

KZ = 111132.0
def KX(lat): return 111320 * math.cos(math.radians(lat))

# name: (kind, width m, threshold deg, window m, gap m). Widths are the falls' look in spring flow (early March: snowmelt
# starting), a guess from photos; a ribbon is never drawn narrower than ~3 px on screen anyway.
FALLS = {
    'Upper Yosemite Fall': ('fall', 25, 40, 150, 20), 'Lower Yosemite Fall': ('fall', 20, 40, 120, 15),
    'Middle Cascades': ('cascade', 12, 25, 250, 40), 'Bridalveil Fall': ('fall', 15, 40, 150, 20),
    'Ribbon Fall': ('fall', 8, 40, 200, 25), 'Horsetail Fall': ('fall', 6, 40, 150, 20), 'Sentinel Fall': ('fall', 8, 35, 300, 60),
    'Staircase Falls': ('cascade', 6, 35, 300, 60), 'Royal Arch Cascade': ('cascade', 8, 35, 300, 60),
    'Silver Strand Falls': ('fall', 5, 40, 250, 30), 'Lehamite Falls': ('fall', 6, 40, 300, 40),
    'Illilouette Fall': ('fall', 15, 40, 150, 20), 'Vernal Fall': ('fall', 25, 40, 150, 15), 'Nevada Fall': ('fall', 20, 40, 250, 20),
    'Silver Apron': ('cascade', 25, 15, 200, 40), 'Snow Creek Falls': ('cascade', 6, 30, 400, 60),
    'Three Chute Falls': ('cascade', 10, 25, 150, 30), 'The Cascades': ('fall', 15, 40, 150, 20), 'Upper Cascades': ('cascade', 10, 25, 200, 30),
    'Wildcat Falls': ('fall', 6, 40, 200, 30), 'Foresta Falls': ('cascade', 6, 25, 200, 30), 'Little Nellie Falls': ('fall', 5, 35, 200, 30),
    'Carlon Falls': ('fall', 8, 30, 150, 20), 'Chinquapin Falls': ('fall', 6, 35, 200, 30), 'Quaking Aspen Falls': ('fall', 5, 35, 200, 30),
    'Pywiack Cascade': ('cascade', 8, 25, 300, 40), 'Cascade Fall': ('cascade', 10, 20, 250, 40), 'Bunnell Cascade': ('cascade', 10, 20, 300, 40),
    'Tenaya Creek Waterslide': ('cascade', 8, 15, 200, 40),
}
DEFAULT = ('fall', 8, 35, 200, 30)


class Heights:
    def __init__(self, rows, files):
        self.g = []
        for r in sorted(rows.get('range') or [], key=lambda r: r['id']):
            self.g.append(dict(r, H=read_png(f"{files}/{r['path']}", r['base_m'], r['step_m'])))
        R = rows['region']; self.g.append(dict(R, H=read_png(f"{files}/{R['path']}", R['base_m'], R['step_m'])))

    def __call__(self, lat, lng):
        for g in self.g:
            n = g['n']
            rr = (g['north'] - lat) / (g['north'] - g['south']) * n - 0.5; cc = (lng - g['west']) / (g['east'] - g['west']) * n - 0.5
            if 2 <= rr < n - 3 and 2 <= cc < n - 3:
                r0, c0 = int(rr), int(cc); fr, fc = rr - r0, cc - c0; H = g['H']
                return float(H[r0, c0] * (1 - fr) * (1 - fc) + H[r0, c0 + 1] * (1 - fr) * fc + H[r0 + 1, c0] * fr * (1 - fc) + H[r0 + 1, c0 + 1] * fr * fc), g['id']
        return float('nan'), None

    def grad(self, lat, lng, e):
        kx = KX(lat); dz, dx = e / KZ, e / kx
        gx = (self(lat, lng + dx)[0] - self(lat, lng - dx)[0]) / (2 * e); gn = (self(lat + dz, lng)[0] - self(lat - dz, lng)[0]) / (2 * e)
        return gx, gn   # dh / d(east), dh / d(north)


def dist(a, b): return math.hypot((a[0] - b[0]) * KZ, (a[1] - b[1]) * KX(a[0]))


def chain(lines, P):
    """The line holding the fall's node, extended at both ends by lines that touch them (within 5 m). Points (lat, lng)."""
    best = min(lines, key=lambda l: min(dist(P, q) for q in l[1]))
    pts = list(best[1]); used = {id(best)}
    for _ in range(6):
        grown = False
        for l in lines:
            if id(l) in used: continue
            q = l[1]
            if dist(pts[-1], q[0]) < 5: pts += q[1:]
            elif dist(pts[-1], q[-1]) < 5: pts += q[::-1][1:]
            elif dist(pts[0], q[-1]) < 5: pts = q[:-1] + pts
            elif dist(pts[0], q[0]) < 5: pts = q[::-1][:-1] + pts
            else: continue
            used.add(id(l)); grown = True
        if not grown: break
    return pts


def densify(pts, step=2.0):
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        k = max(1, int(dist(a, b) / step))
        for i in range(k): t = i / k; out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    out.append(pts[-1]); return out


def trace(name, P, lines, H, spec, drawn=()):
    kind, width, thr, win, gap = spec
    pts = densify(chain(lines, P))
    i0 = min(range(len(pts)), key=lambda i: dist(pts[i], P))
    h = np.array([H(*p)[0] for p in pts]); sl = []
    for p in pts:
        gx, gn = H.grad(p[0], p[1], 5.0); sl.append(math.degrees(math.atan(math.hypot(gx, gn))))
    sl = np.array(sl); steep = sl >= thr
    if spec[0] == 'cascade':   # a cascade is looked for only off the falls drawn before it
        for k, p in enumerate(pts):
            if steep[k] and any(dist(p, q[:2]) < 15 and abs(h[k] - q[2]) < 40 for f in drawn for q in f): steep[k] = False
    s = np.concatenate([[0], np.cumsum([dist(a, b) for a, b in zip(pts[:-1], pts[1:])])])
    runs = []; i = 0
    while i < len(pts):
        if not steep[i]: i += 1; continue
        j = i
        while j + 1 < len(pts) and steep[j + 1]: j += 1
        if runs and s[i] - s[runs[-1][1]] <= gap: runs[-1][1] = j
        else: runs.append([i, j])
        i = j + 1
    best = None
    for a, b in runs:
        d0 = 0 if s[a] <= s[i0] <= s[b] else min(abs(s[a] - s[i0]), abs(s[b] - s[i0]))
        if d0 > win: continue
        drop = float(np.nanmax(h[a:b + 1]) - np.nanmin(h[a:b + 1]))
        score = drop - 0.3 * d0
        if best is None or score > best[0]: best = (score, a, b, drop)
    if best is None: return None, f"no ground over {thr} deg within {win} m of the node (slope there {sl[i0]:.0f} deg)"
    _, a, b, _ = best
    while a < b and s[a] < s[i0] - win: a += 1   # no further than `win` from the node either way (a long steep reach is
    while b > a and s[b] > s[i0] + win: b -= 1   # not all one fall)
    a = max(0, a - 2); b = min(len(pts) - 1, b + 2)   # the lip and the foot: one step more each way
    seg = list(range(a, b + 1))
    if h[seg[0]] < h[seg[-1]]: seg = seg[::-1]   # brink first
    hs = h[seg]; k0 = int(np.nanargmax(hs)); k1 = k0 + int(np.nanargmin(hs[k0:]))
    seg = seg[k0:k1 + 1]                         # from the highest point to the lowest (no flat lip before the brink)
    hh = np.minimum.accumulate(h[seg])          # water only falls
    return dict(pts=[pts[k] for k in seg], h=hh, s=s), None


def resample(p, h, step=5.0):
    """Points every `step` m along the 3D path (vertical drops get points too)."""
    d = [0.0]
    for k in range(1, len(p)): d.append(d[-1] + math.hypot(dist(p[k - 1], p[k]), h[k - 1] - h[k]))
    n = max(2, int(round(d[-1] / step)) + 1); out = []
    for t in np.linspace(0, d[-1], n):
        k = min(len(d) - 2, int(np.searchsorted(d, t, side='right') - 1)); f = 0 if d[k + 1] == d[k] else (t - d[k]) / (d[k + 1] - d[k])
        out.append((p[k][0] + (p[k + 1][0] - p[k][0]) * f, p[k][1] + (p[k + 1][1] - p[k][1]) * f, h[k] + (h[k + 1] - h[k]) * f))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('rows'); ap.add_argument('files'); ap.add_argument('water'); ap.add_argument('out')
    ap.add_argument('--region', default='yosemite'); ap.add_argument('--report')
    a = ap.parse_args()
    rows = json.load(open(a.rows)); R = rows['region']; H = Heights(rows, a.files)
    W = json.load(open(a.water))
    lines = []
    for x in W:
        if x['class'] in ('stream', 'river'):
            for g in x['geoms']:
                if g[0] == 'line':
                    for ln in g[1]: lines.append((x['names'], [(q[1], q[0]) for q in ln], bool(x.get('is_intermittent'))))
    nodes = [x for x in W if x['class'] == 'waterfall' and x['names']]
    order = sorted(nodes, key=lambda x: (FALLS.get(x['names'], DEFAULT)[0] != 'fall', x['names']))   # falls before cascades
    falls, rep, drawn = [], [], []
    for x in order:
        name = x['names']; P = (x['bbox']['ymin'], x['bbox']['xmin']); spec = FALLS.get(name, DEFAULT)
        if not (R['south'] < P[0] < R['north'] and R['west'] < P[1] < R['east']): rep.append(f"{name}: outside the region"); continue
        near = [l for l in lines if min(dist(P, q) for q in l[1][::max(1, len(l[1]) // 200)] + [l[1][-1]]) < 3000]
        if not near or min(min(dist(P, q) for q in l[1]) for l in near) > 30: rep.append(f"{name}: no creek line at its node"); continue
        t, why = trace(name, P, near, H, spec, drawn)
        if not t: rep.append(f"{name}: left out ({why})"); continue
        p, h = t['pts'], t['h']
        if spec[0] == 'cascade' and drawn:   # never over a fall drawn before it
            free = [not any(dist(p[k], q[:2]) < 15 and abs(h[k] - q[2]) < 40 for f in drawn for q in f) for k in range(len(p))]
            pieces, k = [], 0   # the free pieces between the falls; the one with the biggest drop, nearest the node
            while k < len(p):
                if not free[k]: k += 1; continue
                j = k
                while j + 1 < len(p) and free[j + 1]: j += 1
                if j - k >= 3: pieces.append((k, j))
                k = j + 1
            if not pieces: rep.append(f"{name}: left out (all of it on another fall)"); continue
            k0, k1 = max(pieces, key=lambda r: (h[r[0]] - h[r[1]]) - 0.3 * min(dist(p[i], P) for i in range(r[0], r[1] + 1)))
            p = p[k0:k1 + 1]; h = h[k0:k1 + 1]
        drop = float(h[0] - h[-1])
        if drop < 8: rep.append(f"{name}: left out (drop {drop:.0f} m)"); continue
        q = resample(p, h)
        out = []
        for la, lo, _ in q:   # outward = the ground's downhill direction over ~30 m
            gx = gn = 0.0
            for e in (8.0, 15.0, 25.0):
                a_, b_ = H.grad(la, lo, e); gx += a_; gn += b_
            out.append(math.atan2(-gx, -gn))
        sm = []   # smoothed along the fall (unit vectors)
        for k in range(len(out)):
            ks = range(max(0, k - 3), min(len(out), k + 4)); vx = sum(math.sin(out[j]) for j in ks); vy = sum(math.cos(out[j]) for j in ks)
            sm.append(round(math.degrees(math.atan2(vx, vy)) % 360, 1))
        src = sorted({H(la, lo)[1] for la, lo, _ in q[::5]} - {None})
        inter = bool(any(l[2] for l in near if min(dist(P, qq) for qq in l[1]) < 5))
        flat = []
        for la, lo, hh_ in q: flat += [round(la, 6), round(lo, 6), round(hh_, 1)]
        falls.append(dict(name=name, kind=spec[0], w=spec[1], int=inter, drop=round(drop), p=flat, o=sm))
        drawn.append(q)
        horiz = dist(q[0][:2], q[-1][:2])
        rep.append(f"{name}: {spec[0]}, brink {q[0][2]:.0f} m -> base {q[-1][2]:.0f} m = {drop:.0f} m drop over {horiz:.0f} m, {len(q)} points, "
                   f"{spec[1]} m wide, heights {', '.join(src)}{', intermittent' if inter else ''}")
    doc = dict(v=1, region=a.region, credit='Waterfalls: OpenStreetMap via Overture Maps (ODbL); heights USGS 3DEP. Widths guessed.', falls=falls)
    Path(a.out).write_text(json.dumps(doc, separators=(',', ':')))
    txt = '\n'.join(rep) + f"\n{len(falls)} falls, {Path(a.out).stat().st_size:,} bytes"
    print(txt)
    if a.report: Path(a.report).write_text(txt + '\n')


if __name__ == '__main__':
    main()
