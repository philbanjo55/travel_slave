import json, math, statistics, sys
def hav(a,b):
    R=6371000; la1,la2=math.radians(a[1]),math.radians(b[1]); dl=math.radians(b[0]-a[0]); dp=la2-la1
    h=math.sin(dp/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2; return 2*R*math.asin(math.sqrt(h))
def climb(c, win, thr):
    d=[0.0]
    for i in range(1,len(c)): d.append(d[-1]+hav(c[i-1],c[i]))
    e=[p[2] for p in c]
    s=[]; lo=0; hi=0
    for i in range(len(e)):
        while d[lo] < d[i]-win/2: lo+=1
        while hi+1 < len(e) and d[hi+1] <= d[i]+win/2: hi+=1
        s.append(statistics.median(e[lo:hi+1]))
    base=s[0]; up=0
    for x in s:
        if x>base+thr: up+=x-base; base=x
        elif x<base: base=x
    return up
rows=json.load(open(sys.argv[1]))
for r in rows:
    c=r['geom']['coordinates']
    if len(c)<2 or len(c[0])<3: print(r['name'],'no ele'); continue
    e=[p[2] for p in c]
    print(f"{r['name'][:40]:40s} stored {float(r['climb_m'] or 0)*3.28084:6.0f} ft | 400/3 {climb(c,400,3)*3.28084:6.0f} | 100/3 {climb(c,100,3)*3.28084:6.0f} | range {(max(e)-min(e))*3.28084:6.0f}")
