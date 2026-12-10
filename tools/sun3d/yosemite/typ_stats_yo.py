import sys, os, json, numpy as np
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import yose as Y, colour_yo as cy, build_teton_colour as tc, typ_yo as T
from pyproj import Transformer
from scipy import ndimage
from PIL import Image
Q = T.Freq('col'); nr, nc = Q.cn.shape
ee = T.X0 + (Q.c0 + np.arange(nc) + .5) * 20; nn = Q.ytop - (np.arange(nr) + .5) * 20
EE, NN = np.meshgrid(ee, nn); LO, LA = Transformer.from_crs('EPSG:32611', 'EPSG:4326', always_xy=True).transform(EE, NN)
wh = tc.read_heights('col/files/yosemite_z13.png', 0, 0.5); R = Y.WIDE; m = wh.shape[0]
r = ((R['north'] - LA) / (R['north'] - R['south']) * m - .5).round().astype(int).clip(0, m - 1); c = ((LO - R['west']) / (R['east'] - R['west']) * m - .5).round().astype(int).clip(0, m - 1); hh = wh[r, c]
VB = dict(north=37.756, south=37.712, west=-119.665, east=-119.545)
inbox = (LA <= VB['north']) & (LA >= VB['south']) & (LO >= VB['west']) & (LO <= VB['east']); floor = inbox & (hh < 1250)
openm = np.zeros_like(floor); known = np.zeros_like(floor)
for row in json.load(open('det/detail.json')):
    ins = (LA <= row['north']) & (LA >= row['south']) & (LO >= row['west']) & (LO <= row['east'])
    if not ins.any(): continue
    mk = np.asarray(Image.open('out/' + row['mask_path'])); k = mk.shape[0]
    sh = ndimage.uniform_filter((mk >= 8).astype(np.float32), 20); wa = (mk == 3).astype(np.float32)
    rr = (row['north'] - LA[ins]) / (row['north'] - row['south']) * k - .5; cc = (LO[ins] - row['west']) / (row['east'] - row['west']) * k - .5
    t = ndimage.map_coordinates(sh, [rr, cc], order=1, mode='nearest'); w = ndimage.map_coordinates(wa, [rr, cc], order=1, mode='nearest')
    known[ins] = True; openm[ins] = (t < 0.15) & (w < 0.2)
openf = floor & known & openm
wh2 = T.ease(Q.f) >= 0.5
def s(name, m): print(f"{name}: {m.sum() * 0.0004:.1f} km2, clear passes p10/p50/p90 {np.percentile(Q.cn[m], [10, 50, 90]).astype(int).tolist()}, freq p50 {np.median(Q.f[m]):.2f}, white (freq >= 0.5) {100 * (Q.f[m] >= 0.5).mean():.1f} %")
s('valley floor', floor); s('valley floor open ground', openf)
s('valley floor forest', floor & known & ~openm)
s('rims / high country over 2000 m (wide region)', (hh >= 2000) & (Q.cn > 0))
s('1500-2000 m', (hh >= 1500) & (hh < 2000) & (Q.cn > 0))
s('whole wide region', Q.cn > 0)
for row in json.load(open('range/near.json')):
    ins = (LA <= row['north']) & (LA >= row['south']) & (LO >= row['west']) & (LO <= row['east']); s('near ' + row['id'], ins)
