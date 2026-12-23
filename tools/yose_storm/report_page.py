#!/usr/bin/env python3
"""Builds the report page for Phil from results/summary.json:  python3 report_page.py <out.html>"""
import json, os, sys, html
here = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(here, 'results', 'summary.json'))); P = S['policy']
def pol(tag, name, bail=None, win='3-6'): return P[f'{tag}|{bail}|{win}|{name}']
CATS = [('prize', 'g', 'the prize'), ('part', 'g2', 'clear day, 1-3 in of new snow'), ('day off', 'a', 'prize came a day outside the trip'), ('snow no view', 'a2', 'snow, cliffs hidden'), ('nothing', 'r', 'nothing')]
def bar(label, sub, r):
    n = r['trips']; segs = ''
    for k, c, _ in CATS:
        v = r[k]
        if not v: continue
        w = 100 * v / n
        segs += f'<span class="s {c}" style="width:{w:.2f}%">{round(w) if (k == "prize" or w >= 9) else ""}{"%" if k == "prize" else ""}</span>'
    desc = ', '.join(f'{r[k]} {t}' for k, _, t in CATS if r[k])
    return f'<div class="brow"><div class="bl"><b>{label}</b><small>{sub}</small></div><div class="bar" role="img" aria-label="{n} trips: {desc}">{segs}</div><span class="bn">{n} trips</span></div>'
go = [('20 winters', 'American forecast, 5 versions', pol('GO', 'R5 all')), ('6 winters', 'American forecast, 31 versions', pol('GO', 'G31')), ('3 winters', 'European forecast, 51 versions (what the watcher reads)', pol('GO', 'E51'))]
lk = [('20 winters', '5 versions', pol('LIKELY', 'R5 all')), ('6 winters', '31 versions', pol('LIKELY', 'G31')), ('3 winters', '51 versions', pol('LIKELY', 'E51'))]
gob = pol('GO', 'R5 all', 0.5)
tot = pol('GO', 'R5 all')['trips'] + pol('GO', 'G31')['trips']
tp = pol('GO', 'R5 all')['prize'] + pol('GO', 'G31')['prize']; tn = pol('GO', 'R5 all')['nothing'] + pol('GO', 'G31')['nothing']
half = (pol('GO', 'R5 train'), pol('GO', 'R5 test'))
def ex(name, share, need=5):
    return {r['lead']: r for r in S['exam'][name]['rows'] if abs(r['need'] - need) < 0.02 and abs(r['share'] - share) < 1e-9}
eR, eG = ex('R5 all', 1.0), ex('G31', 0.9)
lead_rows = ''
for L in range(2, 8):
    a, b = eR[L], eG[L]
    al = a['alerts'] + b['alerts']; rt = a['right'] + b['right']; fl = 100 * b['caught'] / b['of']
    lead_rows += f'<tr><th scope="row">{L} days</th><td><div class="mini"><i style="width:{100 * rt / al:.0f}%"></i></div><b>{100 * rt / al:.0f}%</b> <small>of {al}</small></td><td><div class="mini b"><i style="width:{fl:.0f}%"></i></div><b>{fl:.0f}%</b></td></tr>'
sz = S['reliab']['size']; pr = S['reliab']['pair']
avg = lambda d, k, Ls: sum(d[str(L)][k] for L in Ls) / len(Ls)
sz31, sz5 = avg(sz, 'all31', (3, 4, 5, 6)), avg(sz, 'five', (3, 4, 5, 6))
pe, pg = avg(pr, 'ecmwf', (2, 3, 4, 5)), avg(pr, 'gefs', (2, 3, 4, 5))
legend = ''.join(f'<span><i class="k {c}"></i>{t}</span>' for _, c, t in CATS)
page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Storm Watch Test</title>
<meta name="claude:search" content="When to chase a Yosemite Valley snow storm: a test of a storm watch on 20 past winters and three forecast sets, the booking rule it produced, how trips booked on it turned out, when to arrive, and what three independent checkers found.">
<meta name="claude:viewport-fit-sides" content="cover">
<style>
:root{{--bg:#000;--card:#111;--line:#262626;--fg:#eee;--mut:#8f8f8f;--g:#5aaa7a;--g2:#2f6b4a;--a:#d9a441;--a2:#8a6a2a;--r:#c8605a;--b:#5b8fd6;color-scheme:dark}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 Roboto,system-ui,-apple-system,"Segoe UI",sans-serif;padding-block:28px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:860px;margin:0 auto}}
h1{{font-size:clamp(28px,6vw,44px);line-height:1.1;margin:6px 0 10px;text-wrap:balance;letter-spacing:-.01em}}
h2{{font-size:22px;margin:46px 0 6px;text-wrap:balance}}
h3{{font-size:15.5px;margin:0 0 4px}}
p{{margin:8px 0}} .lede{{font-size:18px;color:#cfcfcf;max-width:62ch}}
.eyebrow{{color:var(--g);font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:600}}
.sub,.fine{{color:var(--mut);font-size:13.5px;max-width:72ch}}
small{{color:var(--mut)}}
.tiles{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:22px 0}}
.tile,.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;min-width:0}}
.tile b{{display:block;font-size:clamp(24px,6vw,38px);line-height:1.05;font-variant-numeric:tabular-nums}}
.tile span{{color:var(--mut);font-size:13px}}
.steps{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0}}
.steps .card b.n{{display:inline-block;color:var(--g);font-size:13px;letter-spacing:.1em;text-transform:uppercase;margin-bottom:4px}}
.steps p{{font-size:14.5px;margin:4px 0 0;color:#d6d6d6}}
.brow{{display:grid;grid-template-columns:minmax(120px,190px) 1fr 62px;gap:10px;align-items:center;margin:9px 0}}
.bl b{{display:block;font-size:14.5px}} .bl small{{display:block;font-size:12px;line-height:1.3}}
.bar{{display:flex;height:26px;border-radius:5px;overflow:hidden;background:#1c1c1c;min-width:0}}
.s{{display:flex;align-items:center;justify-content:flex-start;padding-left:6px;font-size:12.5px;font-weight:600;color:#061008;border-right:2px solid var(--card);min-width:0;overflow:hidden;white-space:nowrap}}
.s:last-child{{border-right:0}} .s.g{{background:var(--g)}} .s.g2{{background:var(--g2);color:#e8f5ee}} .s.a{{background:var(--a)}} .s.a2{{background:var(--a2);color:#fff3da}} .s.r{{background:var(--r);color:#1a0605}}
.bn{{font-size:12.5px;color:var(--mut);font-variant-numeric:tabular-nums;text-align:right}}
.legend{{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12.5px;color:var(--mut);margin:10px 0 2px}}
.k{{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px}} .k.g{{background:var(--g)}} .k.g2{{background:var(--g2)}} .k.a{{background:var(--a)}} .k.a2{{background:var(--a2)}} .k.r{{background:var(--r)}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}}
.clear{{display:flex;height:34px;border-radius:6px;overflow:hidden;margin:10px 0 4px}}
.clear span{{display:flex;align-items:center;padding-left:8px;font-size:13px;font-weight:600;color:#061008;border-right:2px solid var(--card);white-space:nowrap;overflow:hidden}}
.months{{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:10px}}
.months div{{background:#181818;border-radius:10px;padding:10px 12px}} .months b{{font-size:26px;display:block;line-height:1.1}}
table{{width:100%;border-collapse:collapse;font-size:14px}} th,td{{padding:8px 8px;border-top:1px solid var(--line);text-align:left;vertical-align:middle}}
thead th{{border-top:0;color:var(--mut);font-weight:500;font-size:12.5px}} tbody th{{font-weight:600;white-space:nowrap}}
td b{{font-variant-numeric:tabular-nums}}
.mini{{display:inline-block;width:min(46%,150px);height:9px;background:#1c1c1c;border-radius:5px;overflow:hidden;margin-right:8px;vertical-align:middle}} .mini i{{display:block;height:100%;background:var(--g)}} .mini.b i{{background:var(--b)}}
.tw{{overflow-x:auto}}
ul.chk{{list-style:none;padding:0;margin:6px 0}} ul.chk li{{padding:8px 0 8px 26px;position:relative;border-top:1px solid var(--line);font-size:14.5px}}
ul.chk li:first-child{{border-top:0}} ul.chk li::before{{position:absolute;left:0;top:8px;font-weight:700}}
ul.yes li::before{{content:"\\2713";color:var(--g)}} ul.no li::before{{content:"\\25CB";color:var(--a)}} ul.fix li::before{{content:"\\2192";color:var(--b)}}
.verdict{{border-left:4px solid var(--g)}} .verdict.warn{{border-left-color:var(--a)}} .verdict.blue{{border-left-color:var(--b)}}
.lv{{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;align-items:baseline;font-size:14.5px;margin:6px 0}}
.pill{{display:inline-block;border-radius:999px;padding:2px 10px;font-size:12px;font-weight:700;letter-spacing:.06em}}
.pill.go{{background:var(--g);color:#061008}} .pill.lk{{background:var(--a);color:#1a1202}} .pill.wt{{background:#2a2a2a;color:#ccc}} .pill.bl{{background:var(--r);color:#1a0605}}
@media (max-width:640px){{.mini{{display:block;width:100%;margin:0 0 4px}} .tiles{{grid-template-columns:1fr 1fr}} .steps,.two{{grid-template-columns:1fr}} .brow{{grid-template-columns:1fr;gap:3px;margin:14px 0}} .bn{{text-align:left}}}}
</style></head><body><main>
<div class="eyebrow">Yosemite storm chase &middot; test report &middot; 22 Dec 2026</div>
<h1>When to chase a Yosemite snow storm</h1>
<p class="lede">Book when nearly every forecast version calls a storm of 5 in or more with a dry day right behind it. That signal shows up about 4 days ahead, once or twice a winter. Be in the valley the night the snow stops.</p>
<div class="tiles">
<div class="tile"><b>{round(100 * tp / tot)}%</b><span>of {tot} test trips booked on that signal got the prize</span></div>
<div class="tile"><b>{tn} of {tot}</b><span>came back with nothing</span></div>
<div class="tile"><b>~4 days</b><span>typical notice before the first day there</span></div>
<div class="tile"><b>1-2</b><span>such signals in a typical winter</span></div>
</div>
<p class="fine">The prize = a day you can see the cliffs with 3 in or more of fresh snow on the valley floor: the morning the snow stops, or the one after. A random 2-day trip in winter gets it about 1 time in 12.</p>

<h2>The rule</h2>
<div class="steps">
<div class="card"><b class="n">1 &middot; Book</b><h3>9 in 10 versions call it</h3><p>Of the 51 versions of the European forecast, at least 9 in 10 give 5 in or more of snow on the floor and a dry day after, for a first day 2 to 7 days out.</p></div>
<div class="card"><b class="n">2 &middot; Check</b><h3>Two days before</h3><p>If fewer than half of the versions still call it, drop the trip. In the 20-winter test this took the hit rate from {round(100 * pol('GO', 'R5 all')['prize'] / pol('GO', 'R5 all')['trips'])}% to {round(100 * gob['prize'] / gob['trips'])}%, at the cost of 1 trip in 4.</p></div>
<div class="card"><b class="n">3 &middot; Be there</b><h3>The night it ends</h3><p>Arrive the evening before the first day the watcher names and stay two full days. Dec and Jan are best: the snow stays.</p></div>
</div>

<h2>How trips booked on the signal turned out</h2>
<p class="sub">Each bar is every trip the rule would have booked in those winters, booking 3 to 6 days ahead on the forecast as it was issued then, two full days in the valley.</p>
<div class="card">
<h3>GO: nearly every version calls 5 in or more</h3>
{''.join(bar(a, b, r) for a, b, r in go)}
<h3 style="margin-top:18px">LIKELY: most versions call 5 in or more</h3>
{''.join(bar(a, b, r) for a, b, r in lk)}
<div class="legend">{legend}</div>
</div>
<p class="fine">The 3-winter set is the same forecast the watcher reads, but it is only 3 trips. The 20-winter set is the weight of the evidence. Split in halves, the 20 winters gave {round(100 * half[0]['prize'] / half[0]['trips'])}% and {round(100 * half[1]['prize'] / half[1]['trips'])}%, so read GO as about 8 in 10, give or take 1.</p>

<h2>When to be there</h2>
<div class="two">
<div class="card"><h3>The first clear day after a storm</h3><p class="sub">120 storms of 3 in or more, 26 winters.</p>
<div class="clear" role="img" aria-label="56 percent the same morning the snow stops, 33 percent the next morning, 11 percent later"><span style="width:56%;background:var(--g)">56% same morning</span><span style="width:33%;background:var(--g2);color:#e8f5ee">33% next</span><span style="width:11%;background:var(--a)"></span></div>
<p class="fine">9 storms in 10 clear by the morning after the last snow. So two full days, starting the day the snow is due to end, cover it.</p></div>
<div class="card"><h3>How long the snow stays on the floor</h3><p class="sub">Share of storms with bare ground by the next morning.</p>
<div class="months"><div><b>7-10%</b><small>December, January</small></div><div><b>44%</b><small>February, March</small></div></div>
<p class="fine">Late-season snow on bare ground is often gone in a day. In February and March you have to be there the same morning.</p></div>
</div>

<h2>How early can you know?</h2>
<p class="sub">Waiting does not make the signal more accurate. It only changes how many storms have shown themselves yet.</p>
<div class="card tw"><table><thead><tr><th scope="col">Days before the first day</th><th scope="col">When GO was showing, how often it was right</th><th scope="col">Share of real prize days already flagged GO</th></tr></thead><tbody>{lead_rows}</tbody></table></div>
<p class="fine">Right-hand column from the 31-version set (6 winters). GO is strict on purpose: it catches about 4 prize spells in 10. LIKELY catches about 6 in 10 at about 7 in 10 right. There are about 4 prize spells a winter; one winter of 27 (2014-15) had none.</p>

<h2>Can you trust it?</h2>
<div class="card verdict"><b>The test: yes.</b> Three forecast sets, 20 winters, and three independent checkers. The last one rebuilt the whole scoring from the written rules with its own code and got every number exactly.</div>
<div class="card verdict warn" style="margin-top:10px"><b>How sure: about 8 in 10, not 10 in 10.</b> When GO misses, it is nearly always a storm that came with the view or the timing off, not an empty trip. No rule tested did better without becoming so rare it almost never fires.</div>
<div class="two">
<div><h3>What the checkers caught, now fixed</h3><ul class="chk fix">
<li>The first watcher read the forecast's water amounts 3 times too low. Fixed the same night.</li>
<li>My first "clear day" counted lulls in the middle of a storm. About 1 in 5 had the cliffs hidden on the cameras. Now a prize day must be dry in daylight and show the cliffs on the 20-winter camera record.</li>
<li>One typing slip in the station record (15.0 in for 1.5) counted as a storm. Such reports are now left out.</li>
<li>Different scripts graded slightly different sets of days. Now one rule for all.</li>
</ul></div>
<div><h3>Still limits</h3><ul class="chk no">
<li>The exact forecast the watcher reads has only 3 winters on record. Two side tests say it should do no worse: 31 versions beat 5 on the same days (skill {sz31:.2f} against {sz5:.2f}), and the European forecast beat the American one (skill {pe:.2f} against {pg:.2f}).</li>
<li>Snow truth comes from Hetch Hetchy on days the valley station has gaps.</li>
<li>The view truth is cameras from 2007; before that, weather records only.</li>
<li>Warm storms, with the snow line at the valley floor, are still the ones it misses.</li>
</ul></div>
</div>

<h2>What the watcher does now</h2>
<div class="card">
<p class="sub" style="margin-top:0">Every day about 2:50 PM Eastern it reads the same forecast files the test used and counts the versions.</p>
<div class="lv"><span class="pill go">GO</span><span>9 in 10 versions call 5 in or more with a dry day after. You get a message with the days.</span>
<span class="pill lk">LIKELY</span><span>Most versions call it. A heads-up, about 7 in 10.</span>
<span class="pill wt">WATCHING</span><span>A third call it. Logged, no message.</span>
<span class="pill bl">DROP</span><span>Two days out, fewer than half still call a storm you were told about.</span></div>
<p class="fine">Tonight's reading: watching Sat 26 Dec. 7 of 50 European versions and 18 of 31 American ones call a prize day. The old watcher had Fri 25 Dec as a heads-up; the tested rule reads that system as mostly rain on the valley floor. The cameras will settle it this weekend.</p>
</div>

<h2>A correction to the first report</h2>
<p class="fine">The first report said "9 in 10". That was for a looser question: did 3 in or more fall within a day either side of the days named. This report scores what you would actually fly for, a clear day with fresh snow during a 2-day stay. On that, the honest number is about 8 in 10.</p>

<h2>What is next</h2>
<div class="card verdict blue"><b>Your call (Y46):</b> act on GO only, about 1-2 chances a winter at about 8 in 10, or also on LIKELY, about 3 chances at about 7 in 10. Then I build the flight, room and car plan around it (Y47).</div>
</main></body></html>'''
open(sys.argv[1], 'w').write(page)
print(len(page), 'GO total', tot, tp, tn)
