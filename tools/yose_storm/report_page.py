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
A = json.load(open(os.path.join(here, 'results', 'audit_table.json'))); SE = json.load(open(os.path.join(here, 'results', 'season.json')))
SETS = [('reforecast', '20 winters', '5 versions'), ('gefs', '6 winters', '31 versions'), ('gefs11', '4 winters, held out', '21 versions, the exam')]
SCATS = [('prize', 'g', 'fresh snow, first clear day'), ('part', 'g2', 'clear day, snow a day old or under 3 in'), ('day off', 'a', 'prize came a day outside the trip'), ('snow no view', 'a2', 'snow, cliffs hidden'), ('nothing', 'r', 'nothing')]
def sbar(label, sub, r):
    n = r['trips']; segs = ''
    for k, c, _ in SCATS:
        v = r.get(k, 0)
        if not v: continue
        w = 100 * v / n
        segs += f'<span class="s {c}" style="width:{w:.2f}%">{round(w) if (k == "prize" or w >= 9) else ""}{"%" if k == "prize" else ""}</span>'
    desc = ', '.join(f'{r.get(k, 0)} {t}' for k, _, t in SCATS if r.get(k))
    return f'<div class="brow"><div class="bl"><b>{label}</b><small>{sub}</small></div><div class="bar" role="img" aria-label="{n} trips: {desc}">{segs}</div><span class="bn">{n} trips</span></div>'
tot = sum(A[s]['go']['trips'] for s, _, _ in SETS)
p0 = sum(A[s]['go'].get('prize', 0) for s, _, _ in SETS); p1 = sum(A[s]['go_strict'].get('prize', 0) for s, _, _ in SETS); p2 = sum(A[s]['go_cons'].get('prize', 0) for s, _, _ in SETS)
view = sum(A[s]['go_strict'].get('prize', 0) + A[s]['go_strict'].get('part', 0) for s, _, _ in SETS)
noth = sum(A[s]['go'].get('nothing', 0) for s, _, _ in SETS)
big = ('gefs', 'gefs11'); bt = sum(A[s]['go']['trips'] for s in big); b1 = sum(A[s]['go_strict'].get('prize', 0) for s in big); b2 = sum(A[s]['go_cons'].get('prize', 0) for s in big)
cf = sum(A[s]['check']['confirmed'][0] for s, _, _ in SETS); cfp = sum(A[s]['check']['confirmed'][1] for s, _, _ in SETS)
nc = sum(A[s]['check']['not_confirmed'][0] for s, _, _ in SETS); ncp = sum(A[s]['check']['not_confirmed'][1] for s, _, _ in SETS)
def ex(name, share, need=5):
    return {r['lead']: r for r in S['exam'][name]['rows'] if abs(r['need'] - need) < 0.02 and abs(r['share'] - share) < 1e-9}
eR, eG = ex('R5 all', 1.0), ex('G31', 0.9)
lead_rows = ''
for L in range(2, 8):
    a, b = eR[L], eG[L]
    al = a['alerts'] + b['alerts']; rt = a['right'] + b['right']; fl = 100 * b['caught'] / b['of']
    lead_rows += f'<tr><th scope="row">{L} days</th><td><div class="mini"><i style="width:{100 * rt / al:.0f}%"></i></div><b>{100 * rt / al:.0f}%</b> <small>of {al}</small></td><td><div class="mini b"><i style="width:{fl:.0f}%"></i></div><b>{fl:.0f}%</b></td></tr>'
legend = ''.join(f'<span><i class="k {c}"></i>{t}</span>' for _, c, t in SCATS)
hist = SE['hist']; hmax = max(hist.values())
hbars = ''.join(f'<div class="hc"><span class="hn">{hist[str(n)]}</span><i style="height:{100 * hist[str(n)] / hmax:.0f}%"{" class=mid" if 2 <= n <= 5 else ""}></i><span class="hl">{n}</span></div>' for n in range(0, 10))
vs = SE['very_strong']; vs_txt = ', '.join(f"{int(w) - 1}-{w[2:]}: {n}" for w, n in sorted(vs.items()))
def strict_row(name, s):
    g, a, b = A[s]['go'], A[s]['go_strict'], A[s]['go_cons']; n = g['trips']
    return f'<tr><th scope="row">{name}</th><td><b>{g.get("prize", 0)}</b> of {n}</td><td><b>{a.get("prize", 0)}</b> of {n}</td><td><b>{b.get("prize", 0)}</b> of {n}</td><td>{g.get("nothing", 0)}</td></tr>'
strict_rows = ''.join(strict_row(f'{b}<small><br>{a}</small>', s) for s, a, b in SETS) + f'<tr><th scope="row">All {tot} trips</th><td><b>{round(100 * p0 / tot)}%</b></td><td><b>{round(100 * p1 / tot)}%</b></td><td><b>{round(100 * p2 / tot)}%</b></td><td>{noth}</td></tr>'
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
.hist{{display:grid;grid-template-columns:repeat(10,1fr);gap:6px;align-items:end;height:150px;margin:14px 0 4px}}
.hc{{display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;min-width:0}}
.hc i{{display:block;width:100%;background:#3a3a3a;border-radius:4px 4px 0 0;min-height:2px}} .hc i.mid{{background:var(--g)}}
.hn{{font-size:12px;color:var(--mut);margin-bottom:3px;font-variant-numeric:tabular-nums}} .hl{{font-size:12.5px;margin-top:5px;color:#ccc}}
.src{{font-size:13.5px;color:#cfcfcf}} .src li{{margin:6px 0}} .src small{{display:block}}
a{{color:#8fc7a6}}
@media (max-width:640px){{tbody th{{white-space:normal}} th,td{{padding:8px 5px}} thead th{{font-size:11.5px}}}}
.chkt td:first-child,.chkt th:first-child{{white-space:nowrap}} .ok{{color:var(--g);font-weight:700}} .mid{{color:var(--a);font-weight:700}} .bad{{color:var(--r);font-weight:700}}
</style></head><body><main>
<div class="eyebrow">Yosemite storm chase &middot; test + independent audit &middot; 23 Dec 2026</div>
<h1>When to chase a Yosemite snow storm</h1>
<p class="lede">Book when 9 in 10 forecast versions call 5 in or more of snow with a dry day right behind it. Five independent checks later, the rule stands, but the first report's "8 in 10" was flattering. Plan on 7 in 10.</p>
<div class="tiles">
<div class="tile"><b>7 in 10</b><span>GO trips got fresh snow on the first clear day ({p1} of {tot} test trips)</span></div>
<div class="tile"><b>{round(100 * view / tot)}%</b><span>got a clear day with snow on the ground</span></div>
<div class="tile"><b>1 in 12</b><span>came back with nothing, after the audit</span></div>
<div class="tile"><b>1-2</b><span>GO signals in a typical winter, about 4 days ahead</span></div>
</div>
<p class="fine">A random 2-day winter trip gets the prize about 1 time in 12. So GO is worth about 8 times a blind trip on every reading anyone tried.</p>

<h2>The audit you asked for</h2>
<p class="sub">Five checks. No checker saw another's work or the earlier checks. Each got a different part to attack.</p>
<div class="card tw"><table class="chkt"><thead><tr><th scope="col">Check</th><th scope="col">What it did</th><th scope="col">What it found</th></tr></thead><tbody>
<tr><th scope="row">1 Rebuild</th><td>Rebuilt every number from raw data with its own code</td><td><span class="ok">Holds.</span> Every number reproduces exactly. No future information used. But my write-up left out settings that carry the result, and my "prize" was generous.</td></tr>
<tr><th scope="row">2 Truth</th><td>Checked each prize against six other stations and the raw camera rows</td><td><span class="mid">Partly.</span> Stands behind 36 of 43 prizes. 5 doubtful, 2 false. Real rate about 70%, not 81%.</td></tr>
<tr><th scope="row">3 Watcher</th><td>Ran the live watcher against the test on 506 days</td><td><span class="ok">Decisions match, 0 differences.</span> <span class="bad">But a failed download read as "no storm".</span> Fixed.</td></tr>
<tr><th scope="row">4 Statistics</th><td>Selection bias, error bars, double counting</td><td><span class="ok">Not a lucky pick.</span> Honest range 65-90%. The "90% with a check two days before" was inflated.</td></tr>
<tr><th scope="row">5 Exam</th><td>The frozen rule on a forecast archive never used, pass mark written first</td><td><span class="ok">Passed.</span> 10 of 11 trips got the prize, none got nothing.</td></tr>
</tbody></table></div>

<h3 style="margin-top:22px">The number depends on how strict "prize" is</h3>
<div class="card tw"><table><thead><tr><th scope="col">GO trips</th><th scope="col">As first defined</th><th scope="col">Strict: first clear day</th><th scope="col">Floor: doubtful ones out</th><th scope="col">Nothing</th></tr></thead><tbody>{strict_rows}</tbody></table></div>
<p class="fine">The two big forecasts, the kind the watcher reads, did better than the 5-version one: {b1} of {bt} strict, {b2} of {bt} on the floor reading. The 51-version European set is 3 of 3, but those are three storms already counted.</p>

<div class="two">
<div><h3>What I had wrong</h3><ul class="chk no">
<li>Snow up to three reports old counted as a prize, even after a clear day had passed.</li>
<li>Hetch Hetchy stood in for the valley too easily. At 3-6 in there, the valley had 3 in only 58% of the time.</li>
<li>"Check two days before and drop" only worked with the 5-version forecast. With the big ones every dropped trip was a prize. Withdrawn as a rule.</li>
<li>"2 of 53 came back with nothing" was a narrow count. 8 more had no prize.</li>
</ul></div>
<div><h3>Fixed today</h3><ul class="chk fix">
<li>The watcher says ERROR when it cannot read the forecast. It used to say "none".</li>
<li>A half-uploaded forecast is no longer taken as complete.</li>
<li>GO now fires on either forecast, European or American. The American one has {bt} tested trips, the European 3.</li>
<li>The test now grades the strict prize too, and the trip simulator's hindsight slip is gone.</li>
</ul></div>
</div>

<h2>How GO trips turned out, strict prize</h2>
<p class="sub">Every trip the rule would have booked, 3 to 6 days ahead on the forecast as issued then, two full days in the valley.</p>
<div class="card">
{''.join(sbar(a, b, A[s]['go_strict']) for s, a, b in SETS)}
<div class="legend">{legend}</div>
</div>
<p class="fine">LIKELY (6 in 10 versions) is a step down: about 6 to 7 in 10 strict, and 11 of 104 trips got nothing.</p>

<h2>The rule</h2>
<div class="steps">
<div class="card"><b class="n">1 &middot; Book</b><h3>9 in 10 versions call it</h3><p>Of the 50 European or 31 American versions, 9 in 10 give 5 in or more on the floor and a dry day after, first day 2 to 7 days out.</p></div>
<div class="card"><b class="n">2 &middot; Look again</b><h3>Two days before</h3><p>Half the versions still call it: {cfp} of {cf} got the prize. Fewer: {ncp} of {nc}. Information, not an automatic cancel.</p></div>
<div class="card"><b class="n">3 &middot; Be there</b><h3>The night it ends</h3><p>Arrive the evening before the first day named and stay two full days. Dec and Jan are best: the snow stays.</p></div>
</div>

<h2>When to be there</h2>
<div class="two">
<div class="card"><h3>The first clear day after a storm</h3><p class="sub">120 storms of 3 in or more, 26 winters.</p>
<div class="clear" role="img" aria-label="56 percent the same morning the snow stops, 33 percent the next morning, 11 percent later"><span style="width:56%;background:var(--g)">56% same morning</span><span style="width:33%;background:var(--g2);color:#e8f5ee">33% next</span><span style="width:11%;background:var(--a)"></span></div>
<p class="fine">9 storms in 10 clear by the morning after the last snow.</p></div>
<div class="card"><h3>How long the snow stays on the floor</h3><p class="sub">Share of storms with bare ground by the next morning.</p>
<div class="months"><div><b>7-10%</b><small>December, January</small></div><div><b>44%</b><small>February, March</small></div></div>
<p class="fine">In February and March you have to be there the same morning.</p></div>
</div>

<h2>How early can you know?</h2>
<div class="card tw"><table><thead><tr><th scope="col">Days before the first day</th><th scope="col">When GO was showing, how often it was right</th><th scope="col">Share of real prize days already flagged GO</th></tr></thead><tbody>{lead_rows}</tbody></table></div>
<p class="fine">Graded on the first, looser prize. No steady trend with lead, though the audit could not rule out a drop of 10 to 20 points at 5-7 days. GO flickers: flagged one morning, it was still flagged the next in about 6 cases in 10. Only about 1 GO a winter shows 5 or more days out.</p>

<h2>This winter: how many storms?</h2>
<div class="card verdict warn"><b>Nobody forecasts a number.</b> NOAA, the ski forecasters and the press give tilts ("wetter than normal", "a parade of storms"), never a count. The best substitute is the valley's own record.</div>
<div class="two">
<div class="card"><h3>Storms of 3 in or more on the valley floor, January to March</h3><p class="sub">{SE['jan_mar']['winters']} winters since 1950. Number of winters by storm count.</p>
<div class="hist" role="img" aria-label="Winters by number of January to March storms: {', '.join(f'{hist[str(n)]} winters had {n}' for n in range(0, 10))}">{hbars}</div>
<p class="fine">Typical: 3 to 4. {sum(hist[str(n)] for n in range(2, 6))} of {SE['jan_mar']['winters']} winters had 2 to 5 (green). {SE['jan_mar']['none']} had none. The last 14 winters ran lower: 2.8 on average, 3 with none. A single winter's count is good to plus or minus 1 or 2.</p></div>
<div class="card"><h3>Does the very strong El Ni&ntilde;o help?</h3>
<p class="src">Not on the valley floor. El Ni&ntilde;o, neutral and La Ni&ntilde;a winters all had about 3. The {len(vs)} very strong El Ni&ntilde;o winters had {min(vs.values())} to {max(vs.values())}, and none had fewer than 2.</p>
<p class="src">Those winters were wetter at the valley, by about 8 in of water from January to March. It tilts the Sierra wet, not cold. Snow on the floor needs the snow line under 4,000 ft, and no outlook forecasts that.</p>
<p class="fine">About 6 winters in 10 had a 3 in storm in March. Three independent counts of the record agree on all of this.</p></div>
</div>
<div class="card"><h3>What the sources say</h3><ul class="src">
<li><b>NOAA, 10 Dec:</b> a strong to very strong El Ni&ntilde;o through March, over 81% likely. <small><a href="https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso_advisory/ensodisc.shtml">ENSO discussion</a></small></li>
<li><b>NOAA Jan-Mar outlook, 17 Dec:</b> about 60-70% chance of a wetter than normal season at Yosemite (read off their map). Temperature: no tilt. <small><a href="https://www.cpc.ncep.noaa.gov/products/predictions/long_range/fxus05.html">Seasonal discussion</a></small></li>
<li><b>Season so far, 22 Dec:</b> central Sierra snowpack 90% of normal. December was nearly dry from the 4th to the 19th. <small><a href="https://cdec.water.ca.gov/reportapp/javareports?name=DLYSWEQ">State snow report</a></small></li>
<li><b>Next two weeks:</b> a storm train. 24-25 Dec, 26-27 Dec, then an atmospheric river 28-31 Dec, maybe into January. NOAA gives 80-90% odds of a wet 28 Dec - 1 Jan. <small><a href="https://www.cpc.ncep.noaa.gov/products/predictions/610day/fxus06.html">6-10 day discussion</a></small></li>
<li><b>But warm.</b> The Weather Service has the snow line at 3,700-4,150 ft on Christmas Eve night (1-2 in on the floor), then 5,000-6,400 ft through 30 Dec. That is rain on the valley floor. <small><a href="https://forecast.weather.gov/product.php?site=HNX&amp;issuedby=HNX&amp;product=AFD&amp;format=txt&amp;version=1&amp;glossary=0">Hanford forecast discussion</a></small></li>
<li><b>Ski forecasters:</b> "an onslaught of storms is possible through the New Year's holiday" (OpenSnow Tahoe, 22 Dec). Their season preview warned of "warm atmospheric rivers that bring rain and high snow levels". <small><a href="https://opensnow.com/news/post/2026-2027-winter-forecast-preview">OpenSnow preview</a></small></li>
</ul>
<p class="fine">My read: expect the usual 2 to 5 floor storms from January to March, a wetter winter than normal overall, and no promise the wet storms are cold enough. That is 1 or 2 GO signals between now and April, and about 1 winter in 12 gives none. Newspaper and CW3E pages could not be opened from here; those lines are left out.</p></div>

<h2>What the watcher does now</h2>
<div class="card">
<p class="sub" style="margin-top:0">Every day about 2:50 PM Eastern it reads both forecasts and counts the versions.</p>
<div class="lv"><span class="pill go">GO</span><span>9 in 10 versions of either forecast call 5 in or more with a dry day after. You get a message with the days and both counts.</span>
<span class="pill lk">LIKELY</span><span>6 in 10 call it. A heads-up.</span>
<span class="pill wt">WATCHING</span><span>A third call it. Logged, no message.</span>
<span class="pill bl">ERROR</span><span>It could not read the forecast. You are told, so silence always means "no storm".</span></div>
<p class="fine"><b>First live case:</b> on Sun 20 Dec the rule read GO for Tue 22 Dec (47 of 50 versions), and LIKELY the day before. Tuesday was cloudless with full snow on the trees. The station's snow total is not in yet. <b>Today:</b> watching Sat-Sun 26-27 Dec only (13 of 50 and 16 of 31), mostly rain on the floor.</p>
</div>

<h2>Tuning and stress tests, 23 Dec</h2>
<p class="sub">Plan and pass marks written first. 21 single changes and a grid of 864 rules against today's rule, then a stress run. Three checkers rebuilt the numbers on their own. Nothing on the live watcher was changed.</p>
<div class="two">
<div><h3>What held</h3><ul class="chk fix">
<li>The alert rule stays. No tuned rule did reliably better on winters it had not seen.</li>
<li>The watcher's own code matched the test on 385 stored days, 0 differences.</li>
<li>Snow scale 15% off, a day-old forecast, other truth readings: the hit rate holds within a few points.</li>
<li>Get ready came first for 17 of 23 GO trips, 1 to 4 days earlier.</li>
</ul></div>
<div><h3>What it found</h3><ul class="chk no">
<li>My audit fix made the watcher count a forecast version that did not arrive as a "no". With 1 in 10 missing it would lose about 9 of 23 GOs, silently. Fix proposed, waiting for your OK.</li>
<li>Short-notice GOs are the weak spot: all 4 misses with the big forecasts were GOs first seen 3 days ahead (4 of 8). Seen 4 to 6 days ahead: 15 of 15. Too few for a rule.</li>
<li>An extra day on site wins nothing once a late GO is acted on. What matters is being there by the morning two days after the alert.</li>
</ul></div>
</div>
<div class="card tw"><table><thead><tr><th scope="col">Rule A, 2 days on site, strict prize</th><th scope="col">5-version forecast</th><th scope="col">Big forecasts</th></tr></thead><tbody>
<tr><th scope="row">Booked 3-6 days ahead (the audit)</th><td>25 of 41</td><td>19 of 23</td></tr>
<tr><th scope="row">Booked 2-7 days ahead (how the watcher calls GO)</th><td>33 of 47</td><td>20 of 23</td></tr>
<tr><th scope="row">Best tuned rule, on winters it had not seen</th><td>21 of 36</td><td>10 of 14</td></tr>
<tr><th scope="row">Stricter amount: higher rate, half the GOs</th><td>14 of 17</td><td>7 of 7</td></tr>
</tbody></table></div>

<h2>Still weak</h2>
<ul class="chk no">
<li>The valley station is blank on most winter days from 2001 to 2010, so a third of the prizes lean on Hetch Hetchy.</li>
<li>Before 2007 there are no cameras, and before 2017 only one weather reanalysis for cloud.</li>
<li>Getting there is not in the test: chain controls, closed roads, late flights. Half the GO trips were booked 3 days ahead.</li>
<li>The European forecast has 3 winters on record. Its three GO storms were the same ones the American forecast called.</li>
</ul>

<h2>What is next</h2>
<div class="card verdict blue"><b>Your call (Y49):</b> approve the one watcher fix, counting the forecast versions that arrived, with a note whenever any is missing. Nothing changes until you say yes. Then the first live cases get graded: the GO read for Tue 22 Dec and the 24-27 Dec system.</div>
</main></body></html>'''
open(sys.argv[1], 'w').write(page)
print(len(page), 'GO trips', tot, 'as defined', p0, 'strict', p1, 'floor', p2, 'view', view, 'nothing', noth)
