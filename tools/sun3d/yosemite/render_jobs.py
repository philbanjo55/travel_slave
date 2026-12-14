#!/usr/bin/env python3
"""Render jobs for rv_yo.js: every shot of the trip twice, the plain wide grid (base) and the full stack, with the rows the
app's pickers in src/services/terrain.ts would give it (pickNear, pickDetail, pickRange, house tiles within 8 km, tree
tiles within 12 km, the every-cell level within 3 km).

  render_jobs.py <rows.json (sql_yo.py)> <pins.json> <out jobs.json> [mins, default 810 = 1:30 PM] [focal, default 90]
"""
import json, math, re, sys

rows = json.load(open(sys.argv[1])); pins = json.load(open(sys.argv[2])); out = sys.argv[3]
mins = int(sys.argv[4]) if len(sys.argv) > 4 else 810; focal = float(sys.argv[5]) if len(sys.argv) > 5 else 90
KZ = 111132.0
def KX(lat): return 111320 * math.cos(math.radians(lat))
def inr(r, p): return r['south'] <= p[0] <= r['north'] and r['west'] <= p[1] <= r['east']
R = rows['region']


def pick_near(stand, subject):
    edge = 4.2 * max(R['width_m'], R['depth_m']) / 767 + 30; kx = KX(stand[0]); best, bb, ba = None, False, 1e99
    for r in rows['near']:
        if not inr(r, stand): continue
        if min((r['north'] - stand[0]) * KZ, (stand[0] - r['south']) * KZ, (stand[1] - r['west']) * kx, (r['east'] - stand[1]) * kx) < edge: continue
        both = inr(r, subject); area = (r['north'] - r['south']) * (r['east'] - r['west'])
        if (both and not bb) or (both == bb and area < ba): best, bb, ba = r, both, area
    return best


def pick_detail(near, stand, subject):
    kx = KX(stand[0]); best, bb, bi = None, False, 0
    for r in rows['detail']:
        if not inr(r, stand): continue
        if near and not (r['north'] <= near['north'] and r['south'] >= near['south'] and r['west'] >= near['west'] and r['east'] <= near['east']): continue
        inside = min((r['north'] - stand[0]) * KZ, (stand[0] - r['south']) * KZ, (stand[1] - r['west']) * kx, (r['east'] - stand[1]) * kx)
        if inside < 100: continue
        both = inr(r, subject)
        if not best or (both and not bb) or (both == bb and inside > bi): best, bb, bi = r, both, inside
    return best


def pick_range(stand, subject):
    kx = KX(subject[0]); margin = lambda r, p: min((r['north'] - p[0]) * KZ, (p[0] - r['south']) * KZ, (p[1] - r['west']) * kx, (r['east'] - p[1]) * kx)
    dx, dz = (stand[1] - subject[1]) * kx, (stand[0] - subject[0]) * KZ; d = math.hypot(dx, dz) or 1; t = min(1500, d / 2)
    P = (subject[0] + dz / d * t / KZ, subject[1] + dx / d * t / kx); best, bd = None, 1e99
    for r in rows['range']:
        if not inr(r, subject) or margin(r, subject) < 1000: continue
        e = math.hypot(((r['north'] + r['south']) / 2 - P[0]) * KZ, ((r['west'] + r['east']) / 2 - P[1]) * kx)
        if e < bd: best, bd = r, e
    if best: return best
    for s in range(1000, 30001, 250):
        q = (stand[0] - dz / d * s / KZ, stand[1] - dx / d * s / kx)
        for r in rows['range']:
            if inr(r, q) and margin(r, q) >= 500: return r
    return None


def dist(t, p):
    return math.hypot(max(t['west'] - p[1], 0, p[1] - t['east']) * KX(p[0]), max(t['south'] - p[0], 0, p[0] - t['north']) * KZ)


jobs = []; seen = set()
for s in pins['shots']:
    stand, subj = (s['vlat'], s['vlng']), (s['slat'], s['slng'])
    key = re.sub(r'[^a-z0-9]+', '_', f"{s['stop']}__{s.get('vname') or s['subject']}".lower()).strip('_')[:70]
    k = key; i = 2
    while k in seen: k = f"{key}_{i}"; i += 1
    seen.add(k)
    near = pick_near(stand, subj); det = pick_detail(near, stand, subj); rng = pick_range(stand, subj)
    hts = sorted([t for t in rows['houses'] if dist(t, stand) <= 8000], key=lambda t: dist(t, stand))
    boxes = {}
    for t in rows['trees']:
        d = dist(t, stand)
        if d > 12000: continue
        b = boxes.setdefault((t['north'], t['west']), dict(d=d, lod={})); b['lod'][t['lod']] = t
    tts = [b['lod'].get(0 if b['d'] <= 3000 else 1) or list(b['lod'].values())[0] for b in sorted(boxes.values(), key=lambda b: b['d'])]
    common = dict(eye=dict(lat=stand[0], lng=stand[1]), target=dict(lat=subj[0], lng=subj[1]), focal=focal, mins=mins, W=900, H=700,
                  shot=f"{s['stop']} / {s.get('vname') or s['subject']}", subject=s['subject'])
    base_region = {k_: v for k_, v in R.items() if k_ not in ('color_path',)}
    jobs.append(dict(common, key=k + '__plain', base=True, region=base_region, near=None))
    jobs.append(dict(common, key=k + '__full', base=False, region=R, near=near, detail=det, range=rng, houses=hts, trees=tts,
                     picks=dict(near=near and near['id'], detail=det and det['id'], range=rng and rng['id'], houses=len(hts), trees=len(tts))))
    print(f"{k}: near {near and near['id']}, detail {det and det['id']}, range {rng and rng['id']}, {len(hts)} house tiles, {len(tts)} tree tiles")
json.dump(jobs, open(out, 'w'), indent=1)
print(len(jobs), 'jobs')
