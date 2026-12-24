#!/usr/bin/env python3
"""Round 3 merge (24 Dec 2026). merge.py is not changed and not run.

Reads   labels/R3_L{1,2,3}_c{1..4}.csv, blind_key_r3.csv, merged_all.csv, days.csv, work/days_r3.csv
Writes  merged_r3.csv            the 116 round-3 days, majority of three labellers (merge.py's rule)
        merged_all_r3.csv        merged_all.csv with the 54 re-labelled days replaced and the 62 new days added (round = 3)
        replaced_r2_rows.csv     the round-2 rows of the 54 replaced days, as they stood in merged_all.csv
        merge_r3_out.txt         the report printed below

merge.py is a script, not a module: importing it would run it and rewrite merged.csv (with today's blind_key.csv and
days.csv, as a 730-row file). So its majority function `maj` and its FIELDS list are taken from its source text and
executed alone (same code, no side effect). The derived columns are built as merge.py / merged_all.csv build them:
  <field>        maj() of the three labellers' values ('split' on a tie for first place)
  <field>_votes  the three values joined by '/', labellers in order L1/L2/L3; ground without its '+'
  fresh_votes    labellers who wrote 'cover+'
  yes_votes      labellers who wrote prize = yes
Check built in: the same code applied to the round-1 and round-2 label files must give merged_all.csv back, row for row.
"""
import ast, collections, csv, glob, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)

# ---- merge.py's own maj() and FIELDS, without running merge.py
_ns = {'collections': collections}
for _node in ast.parse(open('merge.py').read()).body:
    if (isinstance(_node, ast.FunctionDef) and _node.name == 'maj') or \
       (isinstance(_node, ast.Assign) and getattr(_node.targets[0], 'id', '') == 'FIELDS'):
        exec(compile(ast.Module([_node], []), 'merge.py', 'exec'), _ns)
maj, FIELDS = _ns['maj'], _ns['FIELDS']
DAYCOLS = ('reasons', 'prize_strict', 'dry_after_3in_loose', 'prize_floor', 'trips', 'control')

OUT = []
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); OUT.append(s)

def read_labels(pattern, key, strip=''):
    lab = collections.defaultdict(dict); files = sorted(glob.glob(pattern)); seen = collections.Counter()
    for f in files:
        L = os.path.basename(f).replace(strip, '')[:2]
        for r in csv.DictReader(open(f)):
            c = (r.get('code') or '').strip()
            if c in key:
                lab[key[c]][L] = {k: (v or '').strip().lower() for k, v in r.items() if k}; seen[(L, c)] += 1
    return lab, files, seen

def merge_row(d, L, rnd):
    row = {'date': d, 'n': str(len(L)), 'round': str(rnd)}
    for f in FIELDS:
        vals = [L[k].get(f, '') for k in sorted(L)]
        if f == 'ground': vals = [v.replace('+', '') for v in vals]
        m, _ = maj(vals); row[f] = m; row[f + '_votes'] = '/'.join(vals)
    row['fresh_votes'] = str(sum('+' in L[k].get('ground', '') for k in L))
    row['yes_votes'] = str(sum(L[k].get('prize', '') == 'yes' for k in L))
    return row

old_rows = list(csv.DictReader(open('merged_all.csv'))); COLS = list(old_rows[0].keys())
old = {r['date']: r for r in old_rows}
days = {r['date']: r for r in csv.DictReader(open('days.csv'))}

# ---- check: the same code gives merged_all.csv back from the round-1 / round-2 labels
key12 = {r['code']: r['date'] for r in csv.DictReader(open('blind_key.csv'))}
bad = 0; n12 = 0
for pat, rnd, strip in (('labels/L*_c*.csv', 1, ''), ('labels/R2_L*_c*.csv', 2, 'R2_')):
    lab, _, _ = read_labels(pat, key12, strip)
    for d, L in lab.items():
        if old[d]['round'] != str(rnd): continue
        row = merge_row(d, L, rnd)
        for k in DAYCOLS: row[k] = days[d][k]
        n12 += 1; bad += any(row[k] != old[d][k] for k in COLS)
P(f'check: rounds 1-2 rebuilt with this code: {n12} rows, {bad} differ from merged_all.csv')
if bad or n12 != len(old_rows): sys.exit('the merge code does not reproduce merged_all.csv: stopped')

# ---- round 3
key3 = {r['code']: r['date'] for r in csv.DictReader(open('blind_key_r3.csv'))}
lab3, files3, seen3 = read_labels('labels/R3_L*_c*.csv', key3, 'R3_')
P(f'round 3: {len(files3)} label files, {len(key3)} codes in the key, {len(lab3)} days labelled, '
  f"with 3 labels {sum(len(v) == 3 for v in lab3.values())}, with fewer {sum(len(v) < 3 for v in lab3.values())}")
dups = [k for k, v in seen3.items() if v > 1]
if dups: P('  codes labelled twice by one labeller:', dups)
VALID = dict(usable={'yes', 'late', 'no'}, sky_am={'clear', 'partly', 'overcast', 'socked', 'na'}, cliffs_am={'yes', 'partly', 'no', 'na'},
             ground={'none', 'patchy', 'cover', 'cover+', 'na'}, trees_am={'plastered', 'dusted', 'bare', 'na'},
             trees_noon={'plastered', 'dusted', 'bare', 'na'}, mist_am={'yes', 'no', 'na'}, falling_am={'yes', 'no', 'na'},
             sky_noon={'clear', 'partly', 'overcast', 'socked', 'na'}, prize={'yes', 'near', 'no', 'na'},
             best_hour={'08', '09', '10', '12', '15', 'na'})
odd = collections.Counter()
for d, Ls in lab3.items():
    for L, r in Ls.items():
        for f, ok in VALID.items():
            if r.get(f, '') not in ok: odd[(f, r.get(f, ''))] += 1
P('  label values outside the brief:', dict(odd) if odd else 'none')

g3 = {r['date']: r for r in csv.DictReader(open('work/days_r3.csv'))}
try:                                   # the station's day flags for the 62 new days, from the project (read only)
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'storm_wt', 'tools', 'yose_storm', 'studies', 'window_count'))
    import wclib as _W, datetime as _dt
    def flags(d):
        x = _dt.date.fromisoformat(d); TR = _W.ab.TR
        return [str(int(bool(TR[k].get(x)))) for k in ('strict', 'loose', 'floor')]
    FLAG_SRC = "ab.TR of the project (strict / loose / floor), as work/days_r2.py did"
except Exception as e:                 # not there: leave them blank
    def flags(d): return ['', '', '']
    FLAG_SRC = f'left blank (project not importable: {e})'
r3 = {}
for d in sorted(lab3):
    row = merge_row(d, lab3[d], 3)
    if d in days:
        for k in DAYCOLS: row[k] = days[d][k]
    else:
        row['reasons'] = 'r3_' + g3[d]['group']
        row['prize_strict'], row['dry_after_3in_loose'], row['prize_floor'] = flags(d)
        row['trips'] = ''; row['control'] = '0'
    r3[d] = row
replaced = sorted(d for d in r3 if d in old); new = sorted(d for d in r3 if d not in old)
P(f'  days already in merged_all.csv (replaced): {len(replaced)} | new days: {len(new)}')
P(f"  replaced days by their old round: {dict(collections.Counter(old[d]['round'] for d in replaced))}; old usable: {dict(collections.Counter(old[d]['usable'] for d in replaced))}")
P(f'  day flags of the new days (prize_strict / dry_after_3in_loose / prize_floor): {FLAG_SRC}; reasons = r3_<group of work/days_r3.csv>')

w = csv.DictWriter(open('merged_r3.csv', 'w', newline=''), fieldnames=COLS); w.writeheader(); w.writerows(r3[d] for d in sorted(r3))
w = csv.DictWriter(open('replaced_r2_rows.csv', 'w', newline=''), fieldnames=COLS); w.writeheader(); w.writerows(old[d] for d in replaced)
allr = dict(old); allr.update(r3)
w = csv.DictWriter(open('merged_all_r3.csv', 'w', newline=''), fieldnames=COLS); w.writeheader(); w.writerows(allr[d] for d in sorted(allr))
P(f"merged_all_r3.csv: {len(allr)} days (was {len(old)}); by round {dict(sorted(collections.Counter(r['round'] for r in allr.values()).items()))}")
untouched = sum(1 for d in old if d not in r3 and allr[d] == old[d])
P(f'  rows of merged_all.csv carried over unchanged: {untouched} of {len(old) - len(replaced)}')

# ---- report
def cnt(rows, f, order):
    c = collections.Counter(r[f] for r in rows)
    return ' / '.join(f'{k} {c.pop(k, 0)}' for k in order) + (f' / other {dict(c)}' if c else '')
R3 = [r3[d] for d in sorted(r3)]
P('\n== round 3 alone (116 days)')
P('  usable:', cnt(R3, 'usable', ('yes', 'late', 'no')))
P('  prize :', cnt(R3, 'prize', ('yes', 'near', 'no', 'split', 'na')))
P('  yes_votes:', dict(sorted(collections.Counter(r['yes_votes'] for r in R3).items())))
for name, rows in (('all 116', R3), ('usable yes / late', [r for r in R3 if r['usable'] in ('yes', 'late')])):
    P(f'  all three labellers agree ({name}, n = {len(rows)}):')
    for f in ('usable', 'prize', 'trees_am', 'ground', 'sky_am'):
        a = sum(len(set(r[f + '_votes'].split('/'))) == 1 for r in rows)
        P(f'    {f:9} {a} of {len(rows)} = {100 * a / max(1, len(rows)):.0f}%')
for name, ds in (('62 new days', new), ('54 replaced days', replaced)):
    rows = [r3[d] for d in ds]
    P(f'  {name}: usable {cnt(rows, "usable", ("yes", "late", "no"))} | prize {cnt(rows, "prize", ("yes", "near", "no", "split", "na"))}')
P('\n== the 54 replaced days: old prize (rows) vs new prize (columns)')
order = ('yes', 'near', 'no', 'split', 'na')
x = collections.Counter((old[d]['prize'], r3[d]['prize']) for d in replaced)
P('  old \\ new | ' + ' | '.join(f'{k:>5}' for k in order) + ' | all')
for a in order:
    if any(x[(a, b)] for b in order): P(f'  {a:9} | ' + ' | '.join(f'{x[(a, b)]:5}' for b in order) + f' | {sum(x[(a, b)] for b in order)}')
P('  all       | ' + ' | '.join(f'{sum(x[(a, b)] for a in order):5}' for b in order) + f' | {len(replaced)}')
x = collections.Counter((old[d]['usable'], r3[d]['usable']) for d in replaced)
P('  usable old -> new:', {f'{a}->{b}': n for (a, b), n in sorted(x.items())})
P('  replaced days still without a valley picture (usable no):', ', '.join(d for d in replaced if r3[d]['usable'] == 'no') or 'none')
P('  new days without a valley picture (usable no):', ', '.join(d for d in new if r3[d]['usable'] == 'no') or 'none')
P('\n== whole file, old -> new')
A = list(old.values()); B = list(allr.values())
P('  days  :', len(A), '->', len(B))
P('  usable:', cnt(A, 'usable', ('yes', 'late', 'no')), '->', cnt(B, 'usable', ('yes', 'late', 'no')))
P('  prize :', cnt(A, 'prize', order), '->', cnt(B, 'prize', order))
open('merge_r3_out.txt', 'w').write('\n'.join(OUT) + '\n')
