from base import *
import json, csv, gzip
P = ab.TR['strict']; PF = ab.TR['floor']
cam = {}
for r in csv.DictReader(gzip.open(SRC+'/truth/camera_open_daily.csv.gz','rt')): cam[C.D.fromisoformat(r['date'])] = (int(r['frames']), int(r['visible']))
T = json.load(open('t1.json'))
for key in ('R5_strong38', 'strong38'):
    print('==', key)
    for t in T[key]:
        i = C.D.fromisoformat(t['i']); X = C.D.fromisoformat(t['X'])
        days = [i + k*day for k in range(2, (X - i).days + 5)]
        pz = [d for d in days if P.get(d)]
        for d in pz[:1]:
            v = [C.snow1(C.VAL, x) for x in (d - day, d)]; h = [C.snow1(C.HET, x) for x in (d - day, d)]
            print(f"  decided {i}: prize day {d} | valley last two reports {v} | Hetch {h} | passes the floor reading {bool(PF.get(d))} | cameras {cam.get(d, 'none')} | low cloud {C.ERA[d][1]}")
