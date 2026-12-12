#!/usr/bin/env python3
"""Yosemite Valley Chapel as a proper model in the park-wide house tile (Phil, 12 Dec 2026: the old one was a plain box).

  chapel_yo.py <old tile.json> <new tile.json> [--report out.json]

Replaces building id 3480 (the Overture footprint, gable 3.2 / 6.1 m) of tile yob_4_6 with eight parts that share its
colour (same id, part 0-7). The page (tools/sun3d/app_view.js, addHouses) draws each entry as walls from the ground plus a
flat or gable roof; it has no pyramid roof, so the spire is four triangles, each a gable whose ridge passes through the
apex (c) with the half-width (hw) of the tower: together they make a four-sided pyramid. No page change.

Shape from the 2019 USGS laser survey (CA_YosemiteNP_2019_D19, tile 11SKB7180, building-class returns gridded at 1 m by
lidar_yo.py grid; heights above the ground, which includes the 1965 raise of ~3 ft):
  nave ridge 11.1 m, roof pitch ~47 deg; a front vestibule (ridge 6.3 m, ~5 m wide, ~2 m deep) at the NW gable end;
  a square tower astride the ridge 4.9 m behind the NW end, ~3.6 m across, its top 14.4 m; a spire, highest return
  19.6 m (the apex itself is too thin to be hit: taken as 20.7 m from the slope of the returns round it); a rear wing on
  the NE side at the SE end (the NRHP's "rear rooms ... now L-shaped"), ridge 8.7 m across the nave, out to ~9.3 m.
  NPS: the 1879 room was 26 x 50 ft; the laser and Overture length (19.5 m) include the later rear part.
Kept exactly: the Overture footprint's centre and long axis (Phil framed his shots against it). The laser puts the roof
~0.9 m further NE and its ridge ~3 deg nearer north; both are within the 1 m grid's error and were NOT applied.
"""
import argparse, json, math

ID = 3480
# the Overture outline (tile metres: x east of the tile's west edge, y south of its north edge)
OLD = [1614.0, 4544.9, 1607.5, 4551.6, 1621.5, 4565.2, 1628.0, 4558.5]


def frame():
    p = [(OLD[i], OLD[i + 1]) for i in range(0, 8, 2)]
    cx = sum(q[0] for q in p) / 4; cy = sum(q[1] for q in p) / 4
    # long edges P2 -> P3 and P1 -> P4
    dx = ((p[2][0] - p[1][0]) + (p[3][0] - p[0][0])) / 2; dy = ((p[2][1] - p[1][1]) + (p[3][1] - p[0][1])) / 2
    a = math.atan2(dy, dx); L = math.hypot(dx, dy)
    sx = ((p[1][0] - p[0][0]) + (p[2][0] - p[3][0])) / 2; sy = ((p[1][1] - p[0][1]) + (p[2][1] - p[3][1])) / 2
    Wd = math.hypot(sx, sy)
    return cx, cy, a, L, Wd


def build():
    cx, cy, a, L, Wd = frame()
    du = (math.cos(a), math.sin(a))          # along the nave, toward the SE (rear) end
    dv = (-math.sin(a), math.cos(a))         # across, toward the SW side; the wing is on the NE side (v < 0)
    adeg = math.degrees(a)
    xy = lambda u, v: (cx + u * du[0] + v * dv[0], cy + u * du[1] + v * dv[1])
    rnd = lambda t: round(t, 2)

    def rect(u0, u1, v0, v1):
        out = []
        for u, v in ((u0, v0), (u0, v1), (u1, v1), (u1, v0)):
            x, y = xy(u, v); out += [rnd(x), rnd(y)]
        return out

    def poly(pts):
        out = []
        for u, v in pts:
            x, y = xy(u, v); out += [rnd(x), rnd(y)]
        return out

    hl, hwid = L / 2, Wd / 2
    parts = []

    def add(p, e, r, ang, hw, roof, c):
        x, y = xy(*c)
        parts.append(dict(p=p, g=1208.0, e=e, r=r, a=round(ang % 360, 2), hw=hw, roof=roof, c=[rnd(x), rnd(y)], n6=1.0, id=ID, part=len(parts)))

    # 0 nave: from just behind the vestibule to the rear end of the Overture outline, its full width
    add(rect(-8.2, hl, -hwid, hwid), 6.1, 11.1, adeg, round(hwid, 2), 'gable', ((-8.2 + hl) / 2, 0))
    # 1 front vestibule (entry) at the NW gable end, ridge along the nave
    add(rect(-hl, -8.0, -2.5, 2.5), 4.3, 6.3, adeg, 2.5, 'gable', ((-hl - 8.0) / 2, 0))
    # 2 rear wing on the NE side, ridge across the nave; its inner end stays under the nave roof
    add(rect(1.9, hl, -9.25, -2.2), 4.5, 8.7, adeg + 90, round((hl - 1.9) / 2, 2), 'gable', ((1.9 + hl) / 2, -5.7))
    # 3 tower astride the ridge (hidden in the nave below the roof, 3.3 m showing above the ridge)
    tu, tv, th = -4.85, 0.0, 1.8
    add(rect(tu - th, tu + th, tv - th, tv + th), 14.4, 14.4, adeg, 0, 'flat', (tu, tv))
    # 4-7 spire: one triangle a face, each a gable whose ridge runs through the apex
    s = th - 0.02   # 2 cm inside the tower walls (no two walls in one plane)
    C = (tu, tv)
    faces = [((tu + s, tv - s), (tu + s, tv + s), adeg + 90), ((tu - s, tv + s), (tu - s, tv - s), adeg + 90),
             ((tu + s, tv + s), (tu - s, tv + s), adeg), ((tu - s, tv - s), (tu + s, tv - s), adeg)]
    for q1, q2, ang in faces:
        add(poly([C, q1, q2]), 14.4, 20.7, ang, round(s, 2), 'gable', C)
    return parts, dict(centre=[cx, cy], axis_deg=adeg, length=L, width=Wd)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('old'); ap.add_argument('new'); ap.add_argument('--report')
    a = ap.parse_args()
    J = json.load(open(a.old))
    old = [b for b in J['b'] if b.get('id') == ID]
    assert len(old) == 1 and old[0]['p'] == OLD, 'building 3480 is not the expected Overture outline'
    assert not any((b.get('id', 0) >> 2) == (ID >> 2) and b.get('id') != ID for b in J['b']), 'id clash'
    parts, info = build()
    i = J['b'].index(old[0])
    J['b'][i:i + 1] = parts
    json.dump(J, open(a.new, 'w'), separators=(',', ':'))
    print(json.dumps(info), len(J['b']), 'entries')
    if a.report: json.dump(dict(info=info, parts=parts), open(a.report, 'w'), indent=1)


if __name__ == '__main__':
    main()
