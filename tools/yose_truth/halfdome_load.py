#!/usr/bin/env python3
"""Load tools/yose_truth/frames/<cam>/<YYYY-MM>.csv into yose_truth_hist (source 'halfdome_<cam>').

  halfdome_load.py <frames dir> <out.sql>   -> writes SQL (insert batches) to run with q.sh, one statement per line

value = edge_top (edge strength of the frame's top half, the printed label masked; same as the workflow writes
through halfdome-upload), extra = the other fields. Upserts on (source, at).
Duplicate (cam, utc) rows (test runs) are kept once.
"""
import csv, glob, json, os, sys
import numpy as np

frames, out = sys.argv[1], sys.argv[2]
rows = {}
for f in sorted(glob.glob(os.path.join(frames, '*', '*.csv'))):
    for r in csv.DictReader(open(f)):
        if not r.get('utc'):
            continue
        rows[(r['cam'], r['utc'])] = r
by = {}
for (cam, utc), r in rows.items():
    y, m = int(r['local_time'][:4]), int(r['local_time'][5:7])
    winter = y + 1 if m == 12 else y
    by.setdefault((cam, winter), []).append(r)
INS = 'insert into yose_truth_hist(source, at, value, extra) values '
UPS = ' on conflict (source, at) do update set value = excluded.value, extra = excluded.extra'
stmts = []
batch = []
for (cam, winter), rs in sorted(by.items()):
    for r in rs:
        ex = {k: r.get(k) for k in r if k not in ('cam', 'utc')}
        batch.append("('halfdome_%s','%s',%s,'%s'::jsonb)" % (cam, r['utc'].replace('T', ' ').replace('Z', '+00'),
                     float(r['edge_top']), json.dumps(ex).replace("'", "''")))
        if len(batch) >= 400:
            stmts.append(INS + ','.join(batch) + UPS); batch = []
if batch:
    stmts.append(INS + ','.join(batch) + UPS)
open(out, 'w').write('\n'.join(stmts) + '\n')
print(len(rows), 'rows,', len(stmts), 'statements', {f'{c}:{w}': len(v) for (c, w), v in sorted(by.items())})
