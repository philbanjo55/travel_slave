#!/usr/bin/env python3
"""Past-winter frames from the halfdome.net Yosemite Conservancy timelapse archive (Phil has the owner's permission).

  halfdome_frames.py <cam tb|gp|falls|ahw> <winter end year, e.g. 2025 = Dec 2024 - Mar 2025> <csv dir> [--upload] [--max-days N]

Each archive day is one MP4 (~2 min a frame, printed local time at the top left). For every whole local hour
between sunrise and sunset the frame whose printed time is nearest (OCR, tesseract) is taken:
  - a cheap "rims visible" metric is written to <csv dir>/<cam>/<YYYY-MM>.csv (luma / edge strength on a 4 x 6 grid,
    the printed time label masked out);
  - with --upload the frame (1024 px wide JPEG) also goes to Storage webcams/history/<YO code>/<YYYY-MM-DD>/<HH-mm>.jpg
    (camera-local printed time) through edge function halfdome-upload, which queues it in webcam_history_labels for
    webcam-history (Claude) to label. Needs the GitHub OIDC env (ACTIONS_ID_TOKEN_REQUEST_*).
One video at a time (polite to the archive).
"""
import csv, datetime as dt, glob, json, math, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from zoneinfo import ZoneInfo
import numpy as np
from PIL import Image

FOLDER = {'tb': 'inspiration_pt', 'gp': 'glacier_point', 'falls': 'yosfalls', 'ahw': 'ahwahnee_meadow'}
CODE = {'tb': 'YO-ELCAP', 'gp': 'YO-SENTINEL', 'falls': 'YO-FALLS', 'ahw': 'YO-HALFDOME'}
TZ = ZoneInfo('America/Los_Angeles')
LAT, LNG = 37.74, -119.59
UA = 'travel-planner-research/1.0 (Yosemite weather study, permission from archive owner)'
FN = 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/halfdome-upload'
TIME_RE = re.compile(r'(\d{1,2})\s*[:.]?\s*(\d{2})\s*([AaPp])\.?\s*[Mm]')
TIME24_RE = re.compile(r'\b(\d{1,2}):(\d{2})(?::\d{2})?\b')


def sun_times(day):
    """Sunrise / sunset (local datetimes) at Yosemite Valley, NOAA approximation, horizon -0.833 deg."""
    n = day.timetuple().tm_yday
    g = 2 * math.pi / 365 * (n - 1 + 0.5)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g) - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = 0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g)
    lat = math.radians(LAT)
    ha = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(lat) * math.cos(decl)) - math.tan(lat) * math.tan(decl)))
    noon = 720 - 4 * LNG - eq  # minutes UTC
    base = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    rise = (base + dt.timedelta(minutes=noon - 4 * ha)).astimezone(TZ)
    sset = (base + dt.timedelta(minutes=noon + 4 * ha)).astimezone(TZ)
    return rise, sset


def fetch(url, out):
    for i in range(6):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                ctype = r.headers.get('Content-Type', '')
                with open(out, 'wb') as f:
                    shutil.copyfileobj(r, f, 1 << 20)
            size = os.path.getsize(out)
            if size < 100_000 or 'html' in ctype:
                return 'missing'
            with open(out, 'rb') as f:
                head = f.read(12)
            return 'ok' if head[4:8] == b'ftyp' else 'notmp4'
        except Exception as e:  # noqa
            print('  fetch try', i, e, flush=True)
            time.sleep(20 * (i + 1))
    return 'error'


def _read(crop, psm):
    fd, tmp = tempfile.mkstemp(suffix='.png'); os.close(fd)
    crop.save(tmp)
    try:
        return subprocess.run(['tesseract', tmp, 'stdout', '--psm', psm, '-c', 'tessedit_char_whitelist=0123456789:APM -'],
                              capture_output=True, text=True, timeout=30).stdout
    except Exception:
        return ''
    finally:
        os.remove(tmp)


def _parse(txt):
    ms = TIME_RE.findall(txt)
    if ms:
        hh, mm, ap = ms[-1]
        hh, mm, ap = int(hh), int(mm), ap.upper()
        if 1 <= hh <= 12 and mm < 60:
            return hh % 12 * 60 + (720 if ap == 'P' else 0) + mm
    m = TIME24_RE.search(txt)
    if m and int(m.group(1)) < 24 and int(m.group(2)) < 60:
        return int(m.group(1)) * 60 + int(m.group(2))
    return None


SLOPE = None  # median minutes per frame of the current video
LIGHT = False  # True while a video is timed by light_map
LABEL_BOX = None  # pixel box of the printed label, found once per video


def green_box(rgb):
    """The caption sits on a green bar: its bounding box (pixels), or None."""
    a = np.asarray(rgb, dtype=np.int16)
    h, w, _ = a.shape
    top = a[:h // 3]
    g = (top[..., 1] > 90) & (top[..., 1] > top[..., 0] + 35) & (top[..., 1] > top[..., 2] + 35)
    rows = np.where(g.sum(1) > w * 0.08)[0]
    if len(rows) < 8:
        return None
    r1 = rows[0]
    for r in rows[1:]:  # first band of rows only
        if r - r1 > 2:
            break
        r1 = r
    rows = rows[(rows >= rows[0]) & (rows <= r1)]
    cols = np.where(g[rows[0]:r1 + 1].sum(0) > (r1 - rows[0] + 1) * 0.5)[0]
    if len(rows) < 8 or len(cols) < 40:
        return None
    return (max(int(cols.min()) - 12, 0), max(int(rows.min()) - 12, 0), min(int(cols.max()) + 12, w), int(rows.max()) + 10)


def ocr(path):
    """Printed local time in minutes after midnight, or None. Green caption bar first, then fixed bands."""
    global LABEL_BOX
    rgb = Image.open(path).convert('RGB')
    im = rgb.convert('L')
    w, h = im.size
    if LABEL_BOX is None:
        LABEL_BOX = green_box(rgb) or False
    boxes = ([LABEL_BOX] if LABEL_BOX else []) + [(0, 0, int(.62 * w), int(.16 * h)), (0, 0, w, int(.12 * h)), (0, int(.86 * h), w, h)]
    for bx in boxes:
        c = im.crop(bx)
        tries = [c.resize((c.width * 3, c.height * 3))]
        if bx is LABEL_BOX:  # white text only, on a white page; two readings must agree
            big = rgb.crop((bx[0] + int((bx[2] - bx[0]) * 0.68), bx[1], bx[2], bx[3]))  # the time is at the right end
            big = np.asarray(big.resize((big.width * 4, big.height * 4), Image.LANCZOS), dtype=np.int16)
            seen = []
            for th in (100, 115, 130, 145):
                pad = np.full((big.shape[0] + 60, big.shape[1] + 60), 255, np.uint8)
                pad[30:-30, 30:-30][big.min(2) > th] = 0
                txt = _read(Image.fromarray(pad), '7')
                t = _parse(txt)
                if t is not None:
                    if t in seen:
                        return t, txt
                    seen.append(t)
            continue
        for c in tries:
            txt = _read(c, '7')
            t = _parse(txt)
            if t is not None:
                return t, txt
    return None, ''


def frame_map(files):
    """OCR every 10th frame, keep a monotonic set of (index, minutes)."""
    pts = []
    for i in range(0, len(files), 10):
        t, _ = ocr(files[i])
        if t is not None:
            pts.append((i, t))
    # keep the longest run of increasing times (drops OCR misreads)
    n = len(pts)
    best = [1] * n; prev = [-1] * n
    for k in range(n):
        for j in range(k):
            if pts[j][1] < pts[k][1] and best[j] + 1 > best[k]:
                best[k] = best[j] + 1; prev[k] = j
    good = []
    k = max(range(n), key=lambda x: best[x]) if n else -1
    while k >= 0:
        good.append(pts[k]); k = prev[k]
    good.reverse()
    return good


def interp(pts, j):
    """Time at frame j from the OCR'd points (None outside them or across a gap of more than 40 frames)."""
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
        if i0 <= j <= i1:
            if i1 - i0 > 40 and not LIGHT:
                # a long gap (caption unreadable for a while) is bridged only when its pace matches the video's own
                if not SLOPE or abs((t1 - t0) / (i1 - i0) - SLOPE) > 0.15 * SLOPE:
                    return None
            return t0 + (t1 - t0) * (j - i0) / max(i1 - i0, 1)
    return None


def interp_any(pts, j):
    if len(pts) < 2:
        return None
    (i0, t0), (i1, t1) = pts[0], pts[-1]
    return t0 + (t1 - t0) * (j - i0) / max(i1 - i0, 1)


def nearest_frame(files, pts, target, cache):
    """(frame index, printed minutes) of the frame nearest target: OCR'd times are kept only when they agree with the
    neighbours (within 5 min); else the time is interpolated. None when no frame is within 6 min."""
    if len(pts) < 2:
        return None
    idx = None
    for (i0, t0), (i1, t1) in zip(pts, pts[1:]):
        if t0 <= target <= t1:
            idx = i0 + (i1 - i0) * (target - t0) / max(t1 - t0, 1)
            break
    if idx is None:
        return None
    best = None
    for j in range(int(round(idx)) - 2, int(round(idx)) + 3):
        if not 0 <= j < len(files):
            continue
        ti = interp(pts, j)
        if ti is None:
            continue
        if j not in cache:
            cache[j] = None if LIGHT else ocr(files[j])[0]
        t = cache[j] if cache[j] is not None and abs(cache[j] - ti) <= 5 else round(ti)
        if best is None or abs(t - target) < abs(best[1] - target):
            best = (j, t)
    if best is None or abs(best[1] - target) > 6:
        return None
    return best


def light_map(files, rise, sset):
    """Fallback clock for videos whose printed time cannot be read (older caption styles): the first and last bright
    frames of the day are taken as sunrise - 15 min and sunset + 15 min, linear between. Returns (pts, lumas)."""
    lum = []
    for f in files:
        im = Image.open(f); im.draft('L', (im.width // 8, im.height // 8)); a = np.asarray(im.convert('L'), dtype=np.float32)
        h, w = a.shape
        lum.append(float(a[h // 5:h * 4 // 5, w // 5:w * 4 // 5].mean()))
    lum = np.convolve(np.array(lum), np.ones(5) / 5, mode='same')
    lo, hi = np.percentile(lum, 5), np.percentile(lum, 95)
    if hi - lo < 20:
        return [], lum
    bright = np.where(lum > lo + 0.3 * (hi - lo))[0]
    if len(bright) < 10:
        return [], lum
    d, e = int(bright[0]), int(bright[-1])
    t0 = rise.hour * 60 + rise.minute - 15
    t1 = sset.hour * 60 + sset.minute + 15
    return [(d, t0), (e, t1)], lum


def metric(path):
    a = np.asarray(Image.open(path).convert('L'), dtype=np.float32)
    h, w = a.shape
    gx = np.zeros_like(a); gy = np.zeros_like(a)
    gx[:, 1:] = np.abs(np.diff(a, axis=1)); gy[1:, :] = np.abs(np.diff(a, axis=0))
    g = gx + gy
    mask = np.ones_like(a, dtype=bool)
    mask[:int(h * 0.16), :int(w * 0.62)] = False  # printed label
    rows, cols = 4, 6
    eg, lg = [], []
    for r in range(rows):
        for c in range(cols):
            sl = (slice(r * h // rows, (r + 1) * h // rows), slice(c * w // cols, (c + 1) * w // cols))
            m = mask[sl]
            eg.append(round(float(g[sl][m].mean()), 1) if m.any() else -1)
            lg.append(int(a[sl][m].mean()) if m.any() else -1)
    top = (slice(0, h // 2), slice(None))
    return {
        'luma': round(float(a[mask].mean()), 1), 'std': round(float(a[mask].std()), 1),
        'edge_top': round(float(g[top][mask[top]].mean()), 2), 'edge': round(float(g[mask].mean()), 2),
        'edge_grid': ';'.join(str(x) for x in eg), 'luma_grid': ';'.join(str(x) for x in lg),
    }


def oidc():
    u = os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'] + '&audience=halfdome-upload'
    req = urllib.request.Request(u, headers={'Authorization': 'bearer ' + os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
    return json.load(urllib.request.urlopen(req, timeout=30))['value']


def call(body):
    for i in range(5):
        try:
            req = urllib.request.Request(FN, data=json.dumps(body).encode(), method='POST',
                                         headers={'Authorization': 'Bearer ' + oidc(), 'Content-Type': 'application/json'})
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:  # noqa
            print('  door try', i, e, flush=True)
            time.sleep(10 * (i + 1))
    raise RuntimeError('halfdome-upload failed')


def put(url, data):
    for i in range(5):
        try:
            req = urllib.request.Request(url, data=data, method='PUT', headers={'Content-Type': 'image/jpeg'})
            urllib.request.urlopen(req, timeout=60).read()
            return True
        except Exception as e:  # noqa
            print('  put try', i, e, flush=True)
            time.sleep(5 * (i + 1))
    return False


def main():
    cam, winter, outdir = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    upload = '--upload' in sys.argv
    max_days = int(sys.argv[sys.argv.index('--max-days') + 1]) if '--max-days' in sys.argv else 0
    code = CODE[cam]
    days = []
    d = dt.date(winter - 1, 12, 1)
    while d <= dt.date(winter, 3, 31):
        days.append(d); d += dt.timedelta(days=1)
    if max_days:
        days = days[:max_days]
    work = tempfile.mkdtemp()
    have = {}
    stats = {'days': 0, 'missing': 0, 'frames': 0, 'uploaded': 0, 'no_time': 0}
    for day in days:
        month = day.strftime('%Y-%m')
        if upload and month not in have:
            have[month] = set(call({'action': 'have', 'cam': code, 'month': month})['local'])
        if upload and any(x.startswith(day.isoformat()) for x in have[month]):
            print(day, 'already uploaded, skipped', flush=True)
            continue
        url = f'https://halfdome.net/moviefiles/{FOLDER[cam]}/{day.year}/{cam}_{day.year}_{day.month:02d}_{day.day:02d}.mp4'
        mp4 = os.path.join(work, 'v.mp4')
        st = fetch(url, mp4)
        if st != 'ok':
            print(day, st, flush=True); stats['missing'] += 1
            continue
        fdir = os.path.join(work, 'f'); shutil.rmtree(fdir, ignore_errors=True); os.makedirs(fdir)
        subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-q:v', '2', os.path.join(fdir, '%05d.jpg')], check=False)
        files = sorted(glob.glob(os.path.join(fdir, '*.jpg')))
        if not files:
            print(day, 'no frames', flush=True); stats['missing'] += 1
            continue
        stats['days'] += 1
        global LABEL_BOX, LIGHT, SLOPE
        LABEL_BOX = None
        LIGHT = False
        rise, sset = sun_times(day)
        pts = frame_map(files)
        lpts, _ = light_map(files, rise, sset)
        src = 'ocr'
        sl = [(t1 - t0) / (i1 - i0) for (i0, t0), (i1, t1) in zip(pts, pts[1:]) if i1 > i0]
        SLOPE = float(np.median(sl)) if len(sl) >= 5 else None
        if day == days[0] or len(pts) < 20:
            print('  times read (frame, min):', pts[:80], flush=True)
        if len(pts) < 6:
            pts, LIGHT, src = lpts, True, 'light'
        targets = [h for h in range(24) if rise <= dt.datetime(day.year, day.month, day.day, h, tzinfo=TZ) <= sset]
        cache = {}
        rows, ups = [], []
        for h in targets:
            got = nearest_frame(files, pts, h * 60, cache)
            if got is None:
                stats['no_time'] += 1
                continue
            j, t = got
            local = dt.datetime(day.year, day.month, day.day, t // 60, t % 60, tzinfo=TZ)
            utc = local.astimezone(dt.timezone.utc)
            m = metric(files[j])
            lt = interp_any(lpts, j)
            rows.append({'cam': cam, 'local_time': local.strftime('%Y-%m-%d %H:%M'), 'utc': utc.strftime('%Y-%m-%dT%H:%MZ'),
                         'frame': j, 'n_frames': len(files), 'time_src': src,
                         'light_min': '' if lt is None else round(lt - t), **m})
            if upload and src != 'ocr':
                continue
            if upload:
                small = os.path.join(work, f'u{j}.jpg')
                im = Image.open(files[j]).convert('RGB')
                if im.width > 1024:
                    im = im.resize((1024, round(im.height * 1024 / im.width)), Image.LANCZOS)
                im.save(small, quality=88)
                ups.append((local, utc, small))
        if upload and ups:
            keys = [f"{l.strftime('%Y-%m-%d')}/{l.strftime('%H-%M')}" for l, _, _ in ups]
            urls = call({'action': 'sign', 'cam': code, 'files': keys})['urls']
            qrows = []
            for k, (l, u, p) in zip(keys, ups):
                data = open(p, 'rb').read()
                if put(urls[k], data):
                    qrows.append({'local': l.strftime('%Y-%m-%d %H:%M'), 'utc': u.isoformat(), 'bytes': len(data), 'src': url})
            if qrows:
                call({'action': 'queue', 'cam': code, 'rows': qrows})
                stats['uploaded'] += len(qrows)
        stats['frames'] += len(rows)
        if rows and os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL'):  # yose_truth_hist (source halfdome_<cam>)
            mrows = [{'utc': r['utc'], 'value': r['edge_top'],
                      'extra': {k: r[k] for k in r if k not in ('cam', 'utc')}} for r in rows]
            try:
                call({'action': 'metric', 'cam': cam, 'rows': mrows})
            except Exception as e:  # noqa  (the CSV still has them)
                print('  metric save failed', e, flush=True)
        path = os.path.join(outdir, cam, month + '.csv')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        new = not os.path.exists(path)
        with open(path, 'a', newline='') as f:
            w = csv.DictWriter(f, fieldnames=['cam', 'local_time', 'utc', 'frame', 'n_frames', 'time_src', 'light_min', 'luma', 'std', 'edge_top', 'edge', 'edge_grid', 'luma_grid'])
            if new:
                w.writeheader()
            w.writerows(rows)
        print(day, src, f'{len(files)} frames, {len(pts)} times, {len(rows)} of {len(targets)} hours', flush=True)
    print('STATS', cam, winter, json.dumps(stats), flush=True)


if __name__ == '__main__':
    main()
