#!/usr/bin/env python3
"""Laser batch post-process: rename *2_ -> *<N>_ in <work>/files + updates.json, write <work>/mig.sql and files/upload_lidar.txt.
  batch_post_yo.py <work dir> <N> <batch number> <date text>   (batch 3: lidar_b3 4 3 "10 Dec"; batch 4: lidar_b4 5 4 "10 Dec")"""
import json, os, re, subprocess, sys, hashlib
L = os.path.abspath(sys.argv[1]); NN = sys.argv[2]; BN = sys.argv[3]; DT = sys.argv[4]; F = f"{L}/files"
REN = [(f'{p}2_', f'{p}{NN}_') for p in ('yod', 'yocc', 'yoc', 'yoll', 'yol')]
def rn(s):
    for a, b in REN:
        if s.startswith(a): return b + s[len(a):]
    return s
for f in os.listdir(F):
    n = rn(f)
    if n != f: os.rename(f"{F}/{f}", f"{F}/{n}")
U = json.load(open(f"{L}/updates.json"))
for sect in U.values():
    for u in sect.values():
        for k, v in list(u.items()):
            if isinstance(v, str): u[k] = rn(v)
json.dump(U, open(f"{L}/updates.json", 'w'), indent=1)
q = lambda s: "'" + str(s).replace("'", "''") + "'"
tiles = sorted(x[:9] for x in os.listdir(f"{L}/grids"))
DN = (f" Trees and brush where the 2019 laser tiles cover the box (batch {BN}, {DT}: {len(tiles)} tiles {tiles[0]}-{tiles[-1]}): from its own points "
      "(USGS LPC CA_YosemiteNP_2019_D19, vegetation returns 2 m up = trees, 0.5-2 m = brush), elsewhere the canopy model.")
TN = f" Laser 2019 (batch {BN}, {DT}: tiles {tiles[0]}-{tiles[-1]}) where it covers the tile: the highest vegetation return in each cell, 3 m and up."
sql, files = [], []
for rid, u in U['detail'].items():
    for k in ('mask_path', 'leaf_mask_path', 'brush_path'): files.append(f"{F}/{u[k]}")
    sets = [f"{k} = {q(v) if isinstance(v, str) else v}" for k, v in u.items()] + [f"note = note || {q(DN)}"]
    sql.append(f"update public.terrain_detail_regions_v4 set {', '.join(sets)} where id = {q(rid)};")
for rid, u in U['tree'].items():
    files += [f"{F}/{u['path']}", f"{F}/{u['leaf_path']}"]
    sets = [f"{k} = {q(v) if isinstance(v, str) else v}" for k, v in u.items()] + [f"note = note || {q(TN)}"]
    sql.append(f"update public.terrain_tree_tiles set {', '.join(sets)} where id = {q(rid)};")
for s in sql: assert ';' not in s.split(' where ')[0].replace("';", "'").rstrip(';'), s
tot = sum(os.path.getsize(f) for f in files)
head = [f"-- Yosemite 3D, laser batch {BN} ({DT} 2026: {len(tiles)} tiles, Tunnel View to Curry Village).",
        f"-- Laser trees / brush from the 2019 point cloud in {len(U['detail'])} close-up box(es) and {len(U['tree']) // 2} park-wide tree tile(s) (both levels).",
        f"-- Updates only: every changed file has a new name (yod{NN}_, yoc{NN}_ / yocc{NN}_ / yol{NN}_ / yoll{NN}_), so phones fetch them again.",
        f"-- Before applying: upload the {len(files)} files in upload_lidar.txt (bucket terrain, same names, {tot:,} bytes).",
        "-- Undo: set the previous paths / bytes back from 20261209160000 / 20261209130000 / 20261209100000 (old files stay in the bucket)."]
open(f"{L}/mig.sql", 'w').write('\n'.join(head + sql) + '\n')
with open(f"{F}/upload_lidar.txt", 'w') as f:
    for p in files: f.write(f"{p}\tterrain/{os.path.basename(p)}\t{os.path.getsize(p)}\t{hashlib.sha256(open(p, 'rb').read()).hexdigest()}\n")
print(len(sql), 'updates,', len(files), 'files,', tot, 'bytes')
