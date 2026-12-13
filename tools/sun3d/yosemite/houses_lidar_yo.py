#!/usr/bin/env python3
"""Yosemite buildings, heights MEASURED in the 2019 laser survey (Phil's backlog Y11, Dec 2026).

  houses_lidar_yo.py build <work> --live <dir of the live yob*_*.json tiles> --grids <a.npz,b.npz,...>
                           --buildings <overture_buildings.json> [--prefix yob3]

Starts from the live house tiles (Overture Maps footprints, houses_yo.py; the hand-made chapel in yob2_4_6 kept as is)
and, for every footprint the laser grids cover, replaces the guessed eave / ridge / roof with the survey's own:

- grids: lidar_yo.py grid, 1 m lat / lng cells per 1 km LAZ tile: ground (mean ground return, filled under buildings),
  btop / bn (highest class-6 'building' return above the ground and how many), unc (highest class-1 return), cnt.
- samples: a 0.7 m lattice inside the outline, 0.6 m in from the walls; a sample counts where its cell has points
  (half of them or more must, else 'no cover': the building is at the edge of the gridded tiles).
- offset: the footprints often sit 1-6 m off the laser's roofs (OpenStreetMap / Esri tracing; median share of a
  footprint over class-6 returns 0.10 in place, 0.92 at its best offset). Where under 60 % of the samples hit class-6
  returns, offsets up to 5 m (1 m steps) are tried and the best taken (a tie goes to the nearest) when it raises the share
  by 0.15 and to 0.25 or more; the heights are read there and the outline stays where the map has it (`off` = [dx, dz] m).
- roof points: the samples with class-6 returns only (trees over a roof are class 3-5, so they never enter), when 10 %
  or more of the samples (and 6 or more) have one; else nothing is measured and the guessed record stays. Class-1 returns
  were tried and dropped: inside footprints without class 6 they are trees (median 21 m, 175 of 270 over 15 m). Height of a sample = its cell's ground + return - the ground at
  the outline's middle (the page stands every building on its own ground at the middle).
- roof: the Teton builder's fit (tools/sun3d/lidar/build_buildings.py fit_roof): a gable along either axis of the
  outline's rectangle or a flat roof, whichever fits better (median residual); pitch under 8 deg = flat; the top 2 %
  of samples left out (chimneys, aerials, a stray branch).
- tall parts: on a building of 300 m2 or more, samples 3 m or more above its roof that join into 20 m2 or more become
  an extra flat part of the same id (minimum rectangle round them, at their 70th percentile), up to three levels (the
  Ahwahnee's wings and central block). A building of 600 m2 or more that no single roof fits (median residual over 1 m)
  gets a flat base at its median height first.
- checks: a measured building under 1.8 m, over 45 m, or with fewer than 8 roof samples keeps its guess.

Each record gets `src`: 'laser' (measured), 'map' (Overture's height / floors, mapper-given), 'guess' (kind / size) or
'model' (the chapel). Drawn only: the page never reads houses in lit() / the sun times. Output <work>/files/<prefix>_r_c.json
(same rows / columns as yob_*), <work>/house_tiles.json, <work>/report.json.
"""
import argparse, glob, json, math, os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lidar'))
import yose as Y   # noqa: E402
from houses_yo import rect   # noqa: E402
from build_buildings import fit_roof   # noqa: E402

CHAPEL = 3480
SHIFT = 5   # metres: how far the outline may sit off the laser's roof


class Grids:
    def __init__(s, paths):
        s.g = []
        for p in paths:
            z = np.load(p)
            s.g.append(dict(box=z['box'], ground=z['ground'], btop=z['btop'], bn=z['bn'], unc=z['unc'], cnt=z['cnt'], name=os.path.basename(p)[:9]))

    def sample(s, LA, LO):
        n_ = LA.shape[0]; out = {k: np.zeros(n_, np.float32) for k in ('ground', 'btop', 'bn', 'unc')}; got = np.zeros(n_, bool)
        for g in s.g:
            n, so, w, e = g['box']; nr, nc = g['cnt'].shape
            r = ((n - LA) / (n - so) * nr).astype(np.int64); c = ((LO - w) / (e - w) * nc).astype(np.int64)
            ok = (r >= 0) & (r < nr) & (c >= 0) & (c < nc) & ~got
            if not ok.any(): continue
            ok[ok] = g['cnt'][r[ok], c[ok]] > 0
            for k in out: out[k][ok] = g[k][r[ok], c[ok]]
            got |= ok
        return out, got

    def ground_at(s, la, lo):
        for g in s.g:
            n, so, w, e = g['box']; nr, nc = g['cnt'].shape
            r = int((n - la) / (n - so) * nr); c = int((lo - w) / (e - w) * nc)
            if 2 <= r < nr - 2 and 2 <= c < nc - 2 and g['cnt'][r - 2:r + 3, c - 2:c + 3].sum() > 0:
                return float(g['ground'][r, c])
        return None


def edge_dist(pts, x, z):
    """Signed distance of (x, z) from the polygon's walls (+ inside)."""
    inside = np.zeros(x.shape, bool); d = np.full(x.shape, np.inf)
    for i in range(len(pts)):
        ax, az = pts[i - 1]; bx, bz = pts[i]
        cond = (az > z) != (bz > z)
        xi = ax + (z - az) * (bx - ax) / (bz - az if bz != az else 1e-9)
        inside ^= cond & (x < xi)
        vx, vz = bx - ax, bz - az; L2 = vx * vx + vz * vz or 1e-9
        t = np.clip(((x - ax) * vx + (z - az) * vz) / L2, 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * vx, z - az - t * vz))
    return np.where(inside, d, -d)


def mrect_pts(xy):
    cx, cz, t, hu, hv = rect(xy); c, s = math.cos(t), math.sin(t)
    return [[cx + du * hu * c - dv * hv * s, cz + du * hu * s + dv * hv * c] for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (cx, cz, t, hu, hv)


def measure(G, b, box, step=0.7):
    tn, ts, tw, te = box; kx = Y.KX((tn + ts) / 2)
    pts = np.array(b['p'], float).reshape(-1, 2)
    x0, z0 = pts.min(0); x1, z1 = pts.max(0)
    X, Z = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(z0 + step / 2, z1, step))
    X, Z = X.ravel(), Z.ravel()
    if X.size == 0: return None, 'tiny'
    dd = edge_dist(pts, X, Z); m = dd >= 0.6
    if m.sum() < 6: m = dd >= 0.2
    X, Z = X[m], Z[m]
    if X.size < 6: return None, 'tiny'
    def at(dx, dz):
        v, got = G.sample(tn - (Z + dz) / Y.KZ, tw + (X + dx) / kx)
        return v, got, (float(np.mean(v['bn'][got] > 0)) if got.mean() >= 0.5 else -1.0)
    v, got, f6 = at(0, 0)
    if f6 < 0: return None, 'no cover'
    shift = (0, 0)
    if f6 < 0.6:   # the outline may sit a few metres off the laser's roof: look round it (closest wins a tie)
        best = (f6, 0, 0)
        for dx in range(-SHIFT, SHIFT + 1):
            for dz in range(-SHIFT, SHIFT + 1):
                if dx * dx + dz * dz > SHIFT * SHIFT: continue
                f = at(dx, dz)[2]
                if f - 0.015 * math.hypot(dx, dz) > best[0] - 0.015 * math.hypot(best[1], best[2]): best = (f, dx, dz)
        if best[0] >= max(f6 + 0.15, 0.25): shift = (best[1], best[2]); v, got, f6 = at(*shift)
    cx, cz = b['c']; g0 = G.ground_at(tn - (cz + shift[1]) / Y.KZ, tw + (cx + shift[0]) / kx)
    if g0 is None: return None, 'no cover'
    if f6 <= 0: return None, 'no building returns'
    sel = got & (v['bn'] > 0); top = v['btop']; how = 'class 6'
    if f6 < 0.1 or sel.sum() < 6: return None, 'few building returns'
    h = (v['ground'][sel] + top[sel] - g0).astype(float); u_x, u_z = X[sel], Z[sel]   # outline frame (the roof found `shift` away is laid on the outline)
    keep = h <= np.percentile(h, 98) + 0.01; h, u_x, u_z = h[keep], u_x[keep], u_z[keep]
    rcx, rcz, t, hu, hv = rect(pts); c, s = math.cos(t), math.sin(t)
    U = (u_x - rcx) * c + (u_z - rcz) * s; V = -(u_x - rcx) * s + (u_z - rcz) * c
    fit = fit_roof(U, V, h, (-hu, hu), (-hv, hv))
    if 4 * hu * hv >= 600 and fit['res'] > 1.0:   # a big building of several heights: flat at its middle height, the rest as parts
        mid = float(np.percentile(h, 50)); fit = dict(roof='flat', e=mid, r=mid, axis=0, res=float(np.median(np.abs(h - mid))), pitch=0.0)
    if not (1.8 <= fit['r'] <= 45): return None, f"height {fit['r']:.1f}"
    rec = dict(b); rec.pop('src', None)
    if fit['roof'] == 'gable':
        if fit['axis'] == 0: a = math.degrees(t); px, pz = rcx - fit['c'] * s, rcz + fit['c'] * c
        else: a = math.degrees(t) + 90; px, pz = rcx + fit['c'] * c, rcz + fit['c'] * s
        rec.update(e=round(max(1.8, fit['e']), 1), r=round(fit['r'], 1), a=round(a % 180, 1), hw=round(fit['hw'], 1), roof='gable', c=[round(px, 1), round(pz, 1)])
    else:
        rec.update(e=round(fit['r'], 1), r=round(fit['r'], 1), hw=0.0, roof='flat', c=[round(rcx, 1), round(rcz, 1)])
    rec.update(n6=round(f6, 2), src='laser')
    if shift != (0, 0): rec['off'] = list(shift)
    parts = [rec]
    area = 4 * hu * hv; base = fit['r']
    if area >= 300:
        cell = step * step
        for lvl in range(3):
            hi = h > base + 3.0
            if hi.sum() * cell < 20: break
            img_x = np.round((u_x - u_x.min()) / step).astype(int); img_z = np.round((u_z - u_z.min()) / step).astype(int)
            M = np.zeros((img_z.max() + 1, img_x.max() + 1), bool); M[img_z[hi], img_x[hi]] = True
            M = ndimage.binary_closing(M, iterations=1) & True
            lab, nl = ndimage.label(M, structure=np.ones((3, 3)))
            ids = lab[img_z, img_x]; best = None
            for k in range(1, nl + 1):
                mk = hi & (ids == k)
                if mk.sum() * cell >= 20 and (best is None or mk.sum() > best.sum()): best = mk
            if best is None: break
            q, (qx, qz, qt, qhu, qhv) = mrect_pts(np.c_[u_x[best], u_z[best]])
            ht = float(np.percentile(h[best], 70))
            parts.append(dict(p=[round(float(w), 1) for w in np.array(q).ravel()], g=rec['g'], e=round(ht, 1), r=round(ht, 1), a=round(math.degrees(qt) % 180, 1), hw=0.0,
                              roof='flat', c=[round(qx, 1), round(qz, 1)], n6=rec['n6'], id=rec['id'], part=len(parts), src='laser'))
            base = ht; h, u_x, u_z = h[best], u_x[best], u_z[best]
    info = dict(how=how, f6=f6, shift=shift, res=round(fit['res'], 2), pitch=round(fit['pitch'], 1), n=int(sel.sum()), top=round(float(np.max(h)) if h.size else 0, 1), g0=round(g0, 1))
    return parts, info


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['build']); ap.add_argument('work')
    ap.add_argument('--live', required=True); ap.add_argument('--grids', required=True); ap.add_argument('--buildings', required=True); ap.add_argument('--prefix', default='yob3')
    a = ap.parse_args(); F = f"{a.work}/files"; os.makedirs(F, exist_ok=True)
    G = Grids(sorted(glob.glob(a.grids)) if '*' in a.grids else a.grids.split(','))
    ov = json.load(open(a.buildings))
    rows = []; rep = dict(measured=0, map=0, guess=0, model=0, why={}, named=[]); allrec = []
    for path in sorted(glob.glob(f"{a.live}/yob*_*.json")):
        J = json.load(open(path)); rc = os.path.basename(path).split('_', 1)[1].replace('.json', '')
        out = []; done_chapel = False
        for b in J['b']:
            i = b['id'] // 4; o = ov[i] if i < len(ov) else {}
            name = o.get('names') or ''
            if b["id"] == CHAPEL:
                b = dict(b, src='model'); out.append(b)
                if not done_chapel: rep['model'] += 1; done_chapel = True
                continue
            if b.get('part', 0) != 0: continue
            parts, info = measure(G, b, J['box'])
            if parts:
                out.extend(parts); rep['measured'] += 1
                old = (b['e'], b['r'], b['roof'])
                allrec.append(dict(id=b['id'], name=name, old=old, new=(parts[0]['e'], parts[0]['r'], parts[0]['roof']), parts=len(parts),
                                   tall=max(p['r'] for p in parts), **info))
            else:
                src = 'map' if (o.get('height') or o.get('num_floors')) else 'guess'
                out.append(dict(b, src=src)); rep[src] += 1; rep['why'][info] = rep['why'].get(info, 0) + 1
                if name: rep['named'].append(dict(name=name, src=src, why=info, e=b['e'], r=b['r']))
        tn, ts, tw, te = J['box']; fn = f"{a.prefix}_{rc}.json"
        open(f"{F}/{fn}", 'w').write(json.dumps(dict(v=1, box=J['box'], b=out), separators=(',', ':')))
        rows.append(dict(id=f"yob_{rc}", path=fn, bytes=os.path.getsize(f"{F}/{fn}"), count=len({x['id'] for x in out})))
    json.dump(rows, open(f"{a.work}/house_tiles.json", 'w'), indent=1)
    json.dump(allrec, open(f"{a.work}/measured.json", 'w'), indent=0)
    json.dump(rep, open(f"{a.work}/report.json", 'w'), indent=1)
    print(f"measured {rep['measured']}, map {rep['map']}, guess {rep['guess']}, model {rep['model']}; not measured: {rep['why']}; "
          f"{len(rows)} tiles {sum(r['bytes'] for r in rows) / 1e3:.0f} KB")


if __name__ == '__main__':
    main()
