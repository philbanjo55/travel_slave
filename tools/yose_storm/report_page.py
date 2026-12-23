import json, html
J=json.load(open('../storm_wt/tools/yose_storm/reforecast/summary_both_all_2.99.json'))
def caught(l,k): return round(100*J[str(l)]['caught'][str(k)]/J[str(l)]['storms'])
def warn(l,k):
    n,kn,hit,small,bust=J[str(l)]['warn'][str(k)]; return n,kn,hit,small,bust
def exact(l,k):
    a,b=J[str(l)]['exact'][str(k)]; return round(100*b/a)

def dots(l):
    g=caught(l,5); a=caught(l,4)-g; out=[]
    for i in range(100):
        c='g' if i<g else 'a' if i<g+a else 'n'
        out.append(f'<i class="d {c}"></i>')
    return g,a,''.join(out)

def grid(l,label):
    g,a,d=dots(l)
    return f'''<figure class="dotcard"><figcaption><b>{label}</b></figcaption><div class="dots" role="img" aria-label="{g} of 100 storms flagged with every forecast agreeing, {a} more with most agreeing, {100-g-a} not flagged">{d}</div>
<p class="dl"><span class="k g"></span><b>{g}</b> every forecast agreed<br><span class="k a"></span><b>{a}</b> more: most agreed<br><span class="k n"></span><b>{100-g-a}</b> not flagged</p></figure>'''

def bar(l,k):
    n,kn,hit,small,bust=warn(l,k)
    p=lambda x: 100*x/kn
    return f'''<div class="brow"><span class="bl">{l}</span><div class="bar" role="img" aria-label="{l} days ahead: {hit} of {kn} warnings got 3 inches or more, {small} got 1 to 3 inches, {bust} bust">
<span class="s g" style="width:{p(hit):.1f}%">{round(p(hit))}%</span><span class="s a" style="width:{p(small):.1f}%"></span><span class="s r" style="width:{p(bust):.1f}%"></span></div><span class="bn">{kn}</span></div>'''

def bars(k,title,sub):
    return f'<div class="barcard"><h3>{title}</h3><p class="sub">{sub}</p><div class="bhead"><span>days<br>ahead</span><span></span><span>warnings</span></div>'+''.join(bar(l,k) for l in range(1,8))+'</div>'

recent=[('8 Feb 2024','5 in',['3/3','3/4','2/5','2/5','3/6','4/6'],'Missed: snow line at the floor'),
        ('21 Feb 2024','3 in',['0/4','0/5','0/5','0/5','0/6','0/6'],'Missed: models had almost nothing'),
        ('3 Mar 2024','7 in',['4/4','5/5','5/5','5/5','5/6','5/6'],'Flagged 4-5 days ahead'),
        ('2 Mar 2025','15 in',['0/4','0/6','1/5','1/5','1/6','2/6'],'Missed: models had it as rain'),
        ('13 Mar 2025','12 in',['3/4','5/5','5/5','5/5','5/6','5/6'],'Flagged 3-5 days ahead'),
        ('17 Feb 2026','35 in',['4/4','6/6','6/6','6/6','7/7','6/7'],'Flagged 4-5 days ahead')]
def cell(v):
    a,b=v.split('/'); f=int(a)/int(b)
    c='c3' if f>=0.99 else 'c2' if f>=0.75 else 'c1' if f>=0.4 else 'c0'
    return f'<td class="{c}">{a}<small>/{b}</small></td>'
rrows=''.join(f'<tr><th scope="row">{d}<small>{amt}</small></th>'+''.join(cell(v) for v in vs)+f'<td class="note">{html.escape(note)}</td></tr>' for d,amt,vs,note in recent)

page=f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Storm Watch Test</title>
<meta name="claude:search" content="A report on a test of a Yosemite Valley snow storm warning against 20 past winters. It shows how often the forecasts were right, how many days ahead storms were flagged, what was checked and what is not proven yet. Dark page with dot grids, stacked bars and a small table. A forecast verification or backtest report.">
<style>
:root{{--bg:#000;--card:#111;--line:#262626;--fg:#eee;--mut:#8c8c8c;--g:#5aaa7a;--a:#d9a441;--r:#c8605a;--n:#333;color-scheme:dark}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 Roboto,system-ui,-apple-system,"Segoe UI",sans-serif;padding-block:28px 60px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
main{{max-width:880px;margin:0 auto}}
h1{{font-size:clamp(28px,6vw,44px);line-height:1.1;margin:6px 0 10px;text-wrap:balance;letter-spacing:-.01em}}
h2{{font-size:22px;margin:44px 0 6px;text-wrap:balance}}
h3{{font-size:16px;margin:0 0 2px}}
p{{margin:8px 0}} .lede{{font-size:18px;color:#cfcfcf;max-width:62ch}}
.eyebrow{{color:var(--g);font-size:12px;letter-spacing:.14em;text-transform:uppercase;font-weight:600}}
.sub,.fine{{color:var(--mut);font-size:13.5px}} .fine{{max-width:70ch}}
.tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:22px 0}}
.tile{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;min-width:0}}
.tile b{{display:block;font-size:clamp(26px,7vw,40px);line-height:1;font-variant-numeric:tabular-nums}}
.tile span{{color:var(--mut);font-size:13px}}
.verdict{{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--g);border-radius:14px;padding:16px;margin:14px 0}}
.verdict.warn{{border-left-color:var(--a)}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
ul.chk{{list-style:none;padding:0;margin:8px 0}} ul.chk li{{padding:7px 0 7px 26px;position:relative;border-top:1px solid var(--line);font-size:14.5px}}
ul.chk li:first-child{{border-top:0}} ul.chk li::before{{position:absolute;left:0;top:7px;font-weight:700}}
ul.yes li::before{{content:"\\2713";color:var(--g)}} ul.no li::before{{content:"\\25CB";color:var(--a)}}
.dotwrap{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:14px 0}}
.dotcard{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;min-width:0}}
.dotcard figcaption{{font-size:14px;margin-bottom:8px}}
.dots{{display:grid;grid-template-columns:repeat(10,1fr);gap:3px}}
.d{{aspect-ratio:1;border-radius:50%;display:block}} .d.g,.k.g{{background:var(--g)}} .d.a,.k.a{{background:var(--a)}} .d.n,.k.n{{background:var(--n)}}
.dl{{font-size:12.5px;color:var(--mut);margin:10px 0 0;line-height:1.7}} .dl b{{color:var(--fg);font-variant-numeric:tabular-nums}}
.k{{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}} .k.r{{background:var(--r)}}
.barcard{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;min-width:0}}
.bhead,.brow{{display:grid;grid-template-columns:34px 1fr 52px;gap:8px;align-items:center}}
.bhead{{color:var(--mut);font-size:11px;line-height:1.2;margin:8px 0 4px}} .bhead span:last-child{{text-align:right}}
.brow{{margin:5px 0}} .bl{{font-weight:700;text-align:center}} .bn{{color:var(--mut);font-size:13px;text-align:right;font-variant-numeric:tabular-nums}}
.bar{{display:flex;height:26px;border-radius:6px;overflow:hidden;gap:2px;background:var(--card)}}
.s{{display:flex;align-items:center;padding-left:7px;font-size:12.5px;font-weight:700;color:#06140c;min-width:0}} .s.g{{background:var(--g)}} .s.a{{background:var(--a)}} .s.r{{background:var(--r)}}
.legend{{display:flex;flex-wrap:wrap;gap:6px 16px;color:var(--mut);font-size:13px;margin:10px 0}}
.winter{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;margin:14px 0}}
.w{{border-radius:14px;padding:12px 10px;border:1px solid var(--line);background:var(--card);min-width:0;font-size:13px;color:var(--mut)}}
.w b{{display:block;color:var(--fg);font-size:14px;margin-bottom:2px}} .w.g{{border-color:var(--g)}} .w.a{{border-color:var(--a)}} .w .ic{{font-size:22px;display:block;margin-bottom:6px}}
.w.g .ic{{color:var(--g)}} .w.a .ic{{color:var(--a)}}
.scroll{{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:var(--card)}}
table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{padding:9px 8px;text-align:center;border-top:1px solid var(--line);white-space:nowrap}} thead th{{border-top:0;color:var(--mut);font-weight:500;font-size:12px}}
th[scope=row]{{text-align:left}} th small{{display:block;color:var(--mut);font-weight:400}} td small{{color:rgba(255,255,255,.55)}}
td.c3{{background:rgba(90,170,122,.55)}} td.c2{{background:rgba(90,170,122,.28)}} td.c1{{background:rgba(217,164,65,.25)}} td.c0{{color:var(--mut)}}
td.note{{text-align:left;color:var(--mut);white-space:normal;min-width:150px;font-size:13px}}
.flow{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:14px 0}}
.step{{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;font-size:13.5px;color:var(--mut);min-width:0}} .step b{{color:var(--fg);display:block}} .step .n{{color:var(--g);font-size:12px;font-weight:700}}
.next li{{margin:6px 0}} .tag{{display:inline-block;border:1px solid var(--line);border-radius:999px;padding:1px 8px;font-size:12px;color:var(--mut);margin-right:6px}}
@media(max-width:640px){{.tiles{{grid-template-columns:1fr}}.two{{grid-template-columns:1fr}}.dotwrap{{grid-template-columns:1fr 1fr}}.winter{{grid-template-columns:1fr 1fr}}.flow{{grid-template-columns:1fr 1fr}}}}
</style></head><body><main>
<div class="eyebrow">Yosemite storm watch · test report · 22 Dec 2026</div>
<h1>Can the forecast call a snow storm early enough to book?</h1>
<p class="lede">Yes, for about one storm in five. When every forecast agreed a storm was coming, it came about 9 times in 10, and that was as true five days out as the day before. Most storms just don't get that agreement until the last day or two.</p>
<div class="tiles">
<div class="tile"><b>100</b><span>real storms of 3 in or more, in 20 winters (2000-2019)</span></div>
<div class="tile"><b>9 in 10</b><span>right, when every forecast agreed (1 to 6 days ahead)</span></div>
<div class="tile"><b>1 in 5</b><span>storms got that agreement 4 to 5 days ahead</span></div>
</div>

<h2>Can you trust this?</h2>
<div class="verdict"><b>The test: yes.</b> Three independent checkers each rebuilt a different part from the raw data and got the same numbers.</div>
<div class="verdict warn"><b>The live watcher: not fully yet.</b> It is a first version. Its settings were set from one storm, before this test existed, and it has run for one day. Treat its alerts as a prompt to look, not as a booking signal, until it is tuned to this test (Y48).</div>
<div class="two">
<div><h3>Checked and solid</h3><ul class="chk yes">
<li>The old forecasts match NOAA's own files: 36 spot checks, all 21 winters complete.</li>
<li>The storm list was rebuilt separately and came out the same. The biggest storms match the park's own press releases.</li>
<li>A separate checker rebuilt the scoring from the written rule and reproduced every figure.</li>
<li>The result is the same in odd and even winters, and against either weather station.</li>
<li>The skill is real: a warning is right about 7 times as often as a random guess (chance is about 13%).</li>
</ul></div>
<div><h3>Not proven, or weaker</h3><ul class="chk no">
<li>The test used an older forecast model with 5 versions. The live watch reads today's model with 51. It should do no worse, but that is not measured.</li>
<li>The clear day after the storm is not tested at all.</li>
<li>Warm storms are missed: when the snow line sits at the valley floor the models call rain.</li>
<li>On 4 days in 10 the snow truth comes from Hetch Hetchy (14 miles north, same height), because the valley station has gaps.</li>
<li>The far-out figures rest on 15 to 40 cases each. Read them as "about".</li>
<li>If a daily run of the watcher fails, nothing tells you yet.</li>
</ul></div>
</div>

<h2>Of 100 real storms, how many got flagged, and how early?</h2>
<p class="sub">Each dot is one storm. "Flagged" means the forecast read that many days before the snow already called for 3 in or more.</p>
<div class="dotwrap">{grid(5,'5 days ahead')}{grid(4,'4 days ahead')}{grid(3,'3 days ahead')}{grid(1,'1 day ahead')}</div>

<h2>When it flags a storm, what came?</h2>
<div class="legend"><span><span class="k g"></span>3 in or more</span><span><span class="k a"></span>1 to 3 in</span><span><span class="k r"></span>bust, under 1 in</span></div>
<div class="two">{bars(5,'Every forecast agreed','Near-certain. Rare far out.')}{bars(4,'Most agreed (4 of 5)','More storms flagged, more busts.')}</div>
<p class="fine">Counted as right when 3 in or more fell within a day either side of the two days named (you would be there several days). On the exact two days named, "every forecast agreed" was right {exact(1,5)}% the day before and {exact(4,5)}% at 4 days.</p>

<h2>What a typical winter looks like</h2>
<p class="sub">About 5 storms of 3 in or more a winter.</p>
<div class="winter">
<div class="w g"><span class="ic">&#10052;</span><b>Near-certain early</b>Every forecast agrees 4 to 5 days ahead.</div>
<div class="w a"><span class="ic">&#10052;</span><b>Likely early</b>Most agree 4 days ahead. Busts 1 time in 5.</div>
<div class="w"><span class="ic">&#10052;</span><b>Late</b>Only clear 1 to 3 days ahead.</div>
<div class="w"><span class="ic">&#10052;</span><b>Missed</b>Never agreed.</div>
<div class="w"><span class="ic">&#10052;</span><b>Missed</b>Never agreed.</div>
</div>

<h2>The last three winters, with today's forecast models</h2>
<p class="sub">How many of today's big models called each real storm, by days ahead. Recomputed by an independent checker: same figures. Covers Feb 2024 to Dec 2026 (the archive starts in early 2024).</p>
<div class="scroll"><table><thead><tr><th scope="col" style="text-align:left">Storm</th><th scope="col">6 days</th><th scope="col">5</th><th scope="col">4</th><th scope="col">3</th><th scope="col">2</th><th scope="col">1</th><th scope="col" style="text-align:left">Outcome</th></tr></thead><tbody>{rrows}</tbody></table></div>
<p class="fine">The three big cold storms had every model on board 5 to 6 days ahead. The three misses were all marginal on temperature.</p>

<h2>What the watcher does today</h2>
<div class="flow">
<div class="step"><span class="n">1</span><b>Every day, about 2:50 PM ET</b>Reads 51 versions of the forecast and the Weather Service's snow forecast.</div>
<div class="step"><span class="n">2</span><b>Four signs</b>Most versions agree. Cold enough for snow on the floor. 3 in or more. A clear day after.</div>
<div class="step"><span class="n">3</span><b>Go, heads-up, or quiet</b>All four signs 2 to 5 days ahead is a go. Close is a heads-up.</div>
<div class="step"><span class="n">4</span><b>Phone alert</b>Only when something changes.</div>
</div>
<p class="fine">First reading, 22 Dec: a heads-up for snow on Fri 25 Dec (27 of 51 versions, about 5 in forecast, clear after). Not a go.</p>

<h2>What is next</h2>
<ul class="next">
<li><span class="tag">Y48</span>Tune the watcher to this test: make its rule the tested one, test the clear day after, add an alarm for a missed run.</li>
<li><span class="tag">Y46</span>Your call: wait for every forecast to agree (about one storm a winter, near-certain), or go when most agree (about two a winter, one bust in five).</li>
<li><span class="tag">Y47</span>The chase plan for flight, room and car, built around that choice.</li>
</ul>

<h2>A correction to the March snow odds</h2>
<p class="sub">The valley weather station logs many days as "missing, presumed zero". I had counted those as real snow-free days. Corrected:</p>
<div class="scroll"><table><thead><tr><th scope="col" style="text-align:left"></th><th scope="col">I said</th><th scope="col">Corrected</th></tr></thead><tbody>
<tr><th scope="row">A 3 in storm during 1-7 March</th><td>1 year in 4</td><td>about 1 in 3</td></tr>
<tr><th scope="row">Valley floor white on a March day</th><td>15%</td><td>20-25%</td></tr>
<tr><th scope="row">Still white 3 days after a March storm</th><td>1 in 4</td><td>about 2 in 5</td></tr>
<tr><th scope="row">Still white 3 days after a Jan / Feb storm</th><td>2 in 3</td><td>about 4 in 5</td></tr>
</tbody></table></div>
</main></body></html>'''
open('/home/user/yose-storm-report/index.html','w').write(page)
print(len(page))
