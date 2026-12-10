# m per px of width given photo pixels: width_m = w_px * (vertical metres-equivalent per px)
# For a fall seen from eye (lat,lng,h): projected vertical span between brink and base = f*(tan eb - tan e0) (pinhole, fall roughly upright),
# a width W at distance d projects to f*W/d. So W = w_px/H_px * d_mid * (tan eb - tan e0).
import json, math, sys
import os
F=json.load(open(os.environ.get('FALLS', 'yo_falls.json')))['falls']   # FALLS=<the region's falls file>
def get(name):
    for f in F:
        if f['name']==name: return f
def calc(name, lat, lng, h, frac0=0.0, frac1=1.0):
    f=get(name); p=f['p']; pts=[p[i:i+3] for i in range(0,len(p),3)]
    i0=int(round(frac0*(len(pts)-1))); i1=int(round(frac1*(len(pts)-1)))
    def dh(q):
        dy=(q[0]-lat)*111320; dx=(q[1]-lng)*111320*math.cos(math.radians(lat)); return math.hypot(dx,dy)
    a,b=pts[i0],pts[i1]
    da,db=dh(a),dh(b); dm=(da+db)/2
    ta=(a[2]-h)/da; tb=(b[2]-h)/db
    k=dm*(ta-tb)
    print(f"{name}: brink {a[2]:.0f} m d{da:.0f}  base {b[2]:.0f} m d{db:.0f}  drop {a[2]-b[2]:.0f}  vertical-equiv {k:.0f} m  (cos-correct factor {k/(a[2]-b[2]):.2f})")
    return k
if __name__=='__main__':
    n,lat,lng,h=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
    calc(n,lat,lng,h,*(map(float,sys.argv[5:7]) if len(sys.argv)>5 else []))
