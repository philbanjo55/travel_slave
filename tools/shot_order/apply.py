import json, base64, subprocess, sys
res = json.load(open('orders.json'))
MOULTON = 'T.A. Moulton Barn, John Moulton Barn + Pink House'
EXTRA = {'Snake River Overlook': 'S10 is on the river bottom, closed 15 Dec to 1 Apr: skip it in winter.', 'Blacktail Ponds Overlook': 'B2 is on the river bottom, closed 15 Dec to 1 Apr: skip it in winter.'}
def walkw(m): return f"{m/1000:.1f} km" if m >= 1000 else f"{m} m"
notes = {}
for name, r in res.items():
    if name == MOULTON: continue
    lines = []; cur = None; n = 0; nexp = 0
    for st in r['steps']:
        nexp += 1 if st['f'] is not None else 0
        ch = [c for c in st['change'] if c.startswith('lens')]
        bk = f"{'the Fuji 6x9' if st['back']=='6x9' else st['back']}{' portrait' if st['orient']=='portrait' else ''}"
        fr = 'not framed yet' if st['f'] is None else (f"on {bk}" if ch else f"{st['f']} mm on {bk}")
        pre = (f"change to {st['f']} mm, " if ch else '')
        if st['code'] != cur:
            n += 1; cur = st['code']
            lines.append(f"{n}) {st['code']}{' starred' if st['star'] else ''}{' (walk ' + walkw(st['walk']) + ')' if st['walk'] >= 20 else ''}: {pre}{fr}")
        else:
            lines[-1] += f", then {pre}{fr}"
    by = {}
    for rule in r['rules']:
        a, b = rule.split(' before '); by.setdefault(a, []).append(b.split(' (')[0])
    fp = '; '.join(f"{a} before {' and '.join(b)}" for a, b in by.items())
    txt = "SHOOTING ORDER (24 Dec 2026: starred shot first, fewest lens and film-back changes, no tracks in a later frame)\n" + '\n'.join(lines) + '\n'
    if fp: txt += f"Footprints: {fp} (the later one stands inside the earlier one's frame).\n"
    if name in EXTRA: txt += EXTRA[name] + '\n'
    txt += f"Total: {nexp} exposures, {r['lens_changes']} lens change{'s' if r['lens_changes']!=1 else ''}, {r['back_swaps']} back swap{'s' if r['back_swaps']!=1 else ''}."
    notes[name] = txt
    print('\n' + name + '\n' + txt)
json.dump(notes, open('notes.json', 'w'), indent=1)
TRIPS = "('5e247891-d800-4d07-b5e0-8ad748ae2754','7e57bed0-0000-4000-8000-000000000003','7e57bed0-0000-4000-8000-000000000004')"
vals = ','.join(f"(convert_from(decode('{base64.b64encode(n.encode()).decode()}','base64'),'UTF8'),'{v}'::uuid,{i})" for n, r in res.items() if n != MOULTON for i, v in enumerate(r['vids']))
sql_pos = f"with o(name,vid,pos) as (values {vals}), tgt as (select p.stop_id, p.vantage_id, p.position old, o.pos from stop_sun_pairs p join stops s on s.id=p.stop_id join o on o.name=s.name and o.vid=p.vantage_id where s.trip_id in {TRIPS}), up as (update stop_sun_pairs p set position=t.pos from tgt t where p.stop_id=t.stop_id and p.vantage_id=t.vantage_id returning 1) select (select jsonb_agg(jsonb_build_array(stop_id,vantage_id,old)) from tgt) old, (select count(*) from up) changed, (select count(distinct stop_id) from tgt) stops"
nvals = ','.join(f"(convert_from(decode('{base64.b64encode(n.encode()).decode()}','base64'),'UTF8'),convert_from(decode('{base64.b64encode(t.encode()).decode()}','base64'),'UTF8'))" for n, t in notes.items())
sql_info = f"with o(name,txt) as (values {nvals}) update stops s set info = o.txt || E'\\n\\n' || regexp_replace(coalesce(s.info,''), '^SHOOTING ORDER.*?\\n\\n', '') from o where s.name=o.name and s.trip_id='5e247891-d800-4d07-b5e0-8ad748ae2754' and s.day_id is not null returning s.name, left(s.info, 40) head, length(s.info) n"
open('pos.sql', 'w').write(sql_pos); open('info.sql', 'w').write(sql_info)
