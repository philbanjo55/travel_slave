#!/usr/bin/env python3
"""Contact sheet of the render check: per shot, the plain wide grid (left) and the full stack (right), with the shot's
name and the first / last light of the subject and the stand spot from each (rv_yo.js result_*.json).
  sheet_yo.py <renders dir> <jobs.json> <out prefix>   -> <out prefix>_1.jpg, _2.jpg ... (10 shots a page)"""
import glob, json, os, sys
from PIL import Image, ImageDraw, ImageFont
R, jobs, outp = sys.argv[1:4]
res = {}
for f in glob.glob(os.path.join(R, 'result*.json')): res.update(json.load(open(f)))
shots = []
for j in json.load(open(jobs)):
    if j['key'].endswith('__full'): shots.append((j['key'][:-6], j['shot'], j.get('picks', {})))
try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
except Exception: font = ImageFont.load_default()
W, H, P = 600, 467, 10
def mom(k):
    m = (res.get(k) or {}).get('moments') or {}
    return f"subject {m.get('firstSubject')}-{m.get('lastSubject')}, here {m.get('firstHere')}-{m.get('lastHere')}"
for page in range(0, len(shots), 10):
    S = shots[page:page + 10]; im = Image.new('RGB', (2 * W + 3 * P, len(S) * (H + 44) + P), (20, 20, 20)); d = ImageDraw.Draw(im)
    for i, (k, name, pk) in enumerate(S):
        y = P + i * (H + 44)
        d.text((P, y), f"{name}   [near {pk.get('near')}, detail {pk.get('detail')}, range {pk.get('range')}]", fill=(240, 240, 240), font=font)
        for c, kind in enumerate(('plain', 'full')):
            p = os.path.join(R, f"{k}__{kind}.png")
            if os.path.exists(p): im.paste(Image.open(p).convert('RGB').resize((W, H)), (P + c * (W + P), y + 20))
            d.text((P + c * (W + P) + 6, y + 24), ('plain wide grid: ' if c == 0 else 'full stack: ') + mom(f"{k}__{kind}"), fill=(255, 255, 0), font=font)
    out = f"{outp}_{page // 10 + 1}.jpg"; im.save(out, quality=85); print(out)
