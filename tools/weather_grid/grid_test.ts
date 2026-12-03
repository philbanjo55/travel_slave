// The weather grid page's maths (services/weatherGrid), fed by real t_weather_grid replies:
// npx esbuild tools/weather_grid/grid_test.ts --bundle --platform=node --outfile=/tmp/wg_test.js && node /tmp/wg_test.js
import {
  buildGrid, partValue, hourValue, bestPart, bestHour, hourLight, storyName, dayNames, hourText, chanceWord, sourcesText,
  storyLabel, GridReply, Part, sunRiseSet, tripClockText, fewerSources, rangeText, forecastText, storyOn, noDaysText, hourPast,
} from '../../src/services/weatherGrid';
import sampleJson from './sample.json';
import namedJson from './sample_two_days_named.json';

let fail = 0;
const eq = (name: string, got: any, want: any) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  if (!ok) fail++;
  console.log(ok ? 'PASS' : 'FAIL', name, JSON.stringify(got), ok ? '' : `want ${JSON.stringify(want)}`);
};
const clone = <T>(x: T): T => JSON.parse(JSON.stringify(x));
const sample = sampleJson as unknown as GridReply;      // Teton Live, Wed 2 + Thu 3 Dec (Thu's build names no sources)
const named = namedJson as unknown as GridReply;        // the real trip on the same dates: both days name 7 sources, Fri none

// ---- an independent reading of the reply (no code shared with the module) -------------------------------------------
const localHour = (iso: string, tz: string) => Number(new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', hourCycle: 'h23' }).format(new Date(iso))) % 24;
function brute(r: GridReply, date: string, pick: (s: { out: number; m: (number | null)[] }) => number | null) {
  const day = r.days.find(d => d.date === date)!;
  const lit = new Set<number>();
  for (const st of r.stops) { const L = st.light?.[date]; if (L) for (let i = 0; i < L.s.length; i++) if (L.s[i] !== 'n') lit.add(Date.parse(L.t0) + i * 900_000); }
  const ds = day.slots.filter(s => lit.has(Date.parse(s.t)));
  const hours = new Map<number, number[]>();
  for (const s of ds) { const h = localHour(s.t, r.tz); const v = pick(s as any); if (v == null) continue; (hours.get(h) ?? hours.set(h, []).get(h)!).push(v); }
  return { ds, hours: [...hours.entries()].sort((a, b) => a[0] - b[0]).map(([h, vs]) => ({ h, v: Math.max(...vs) })) };
}

// ---- the sample: Teton Live -----------------------------------------------------------------------------------------
const g = buildGrid(sample)!;
eq('two days shown', g.days.map(d => d.full), ['Wed 2 Dec', 'Thu 3 Dec']);
eq('both have a forecast', g.days.map(d => d.forecast), [true, true]);
eq('N = the most sources on a day (Wed 7, Thu 6)', g.N, 7);
eq('no stories: Thu\'s build names no sources (never guess)', g.stories.length, 0);
eq('forecast time = the newest build', g.forecastAt, '2026-12-02T23:31:17.468068+00:00');
const TO: Record<string, number> = { GOD: 0, S: 1, A: 2, B: 3, C: 4 };
eq('rows in tier order then name', g.rows.every((r, i) => !i || TO[g.rows[i - 1].tier!] < TO[r.tier!] || (TO[g.rows[i - 1].tier!] === TO[r.tier!] && g.rows[i - 1].name.localeCompare(r.name) <= 0)), true);
eq('first rows', g.rows.slice(0, 4).map(r => r.name), ['Glacier View Turnout', 'Snake River Overlook', 'T.A. Moulton Barn, John Moulton Barn + Pink House', 'Cunningham Cabin']);
eq('17 places', g.rows.length, 17);
eq('fine in cloud (Teton Live today)', g.rows.filter(r => r.cloudOk).map(r => r.name), ["Emily's Pond Levee"]);
const wed = g.days[0], thu = g.days[1];
eq('Wed hours sunrise to sunset', wed.hours.map(h => h.label), ['7 AM', '8 AM', '9 AM', '10 AM', '11 AM', '12 PM', '1 PM', '2 PM', '3 PM', '4 PM']);
eq('first hour is "rise"', wed.hours.map(h => h.rise), [true, false, false, false, false, false, false, false, false, false]);
eq('thirds of the daylight (7:45 AM to 5 PM: 10:50 / 1:55)', wed.parts, [[0, 1, 2, 3], [4, 5, 6], [7, 8, 9]]);
// "All" = the server's out, per hour the best quarter
for (const day of [wed, thu]) {
  const b = brute(sample, day.date, s => s.out);
  eq(`${day.dow} hours = best quarter of out`, day.hours.map((_, k) => hourValue(g, day, k)), b.hours.map(x => x.v));
  eq(`${day.dow} thirds = best hour`, ([0, 1, 2] as Part[]).map(p => partValue(g, day, p)),
     day.parts.map(ks => Math.max(...ks.map(k => b.hours[k].v))));
}
eq('Wed thirds', ([0, 1, 2] as Part[]).map(p => partValue(g, wed, p)), [20, 28, 36]);
eq('Thu thirds', ([0, 1, 2] as Part[]).map(p => partValue(g, thu, p)), [26, 23, 25]);
// every row shares the sky: same numbers, only the light differs
eq('every row the same numbers', new Set(g.rows.map(() => g.days.map(d => ([0, 1, 2] as Part[]).map(p => partValue(g, d, p)).join()).join('|'))).size, 1);
const glacier = g.rows[0], snake = g.rows[1];
eq('Glacier View best = Wed afternoon (36 + light)', bestPart(g, glacier), { date: '2026-12-02', part: 2 });
eq('Glacier View Wed best hour 4 PM', wed.hours[bestHour(g, glacier, wed)!].label, '4 PM');
eq('Snake River 4 PM is in shade', LIGHTW(hourLight(g, snake, wed, 9)), 'in shade');
eq('Glacier View 4 PM side light', LIGHTW(hourLight(g, glacier, wed, 9)), 'side light');
// light breaks a tie between equal chances: Thu 26 at 7 AM front vs 26 elsewhere -> stays the front-lit one
eq('best slot rows', g.rows.slice(0, 3).map(r => bestPart(g, r)), Array(3).fill({ date: '2026-12-02', part: 2 }));
// a story key on a grid without stories reads nothing
eq('unknown story -> no number', partValue(g, wed, 0, '0'), null);
eq('sources text', sourcesText(g, 'all'), '7 sources');

// ---- the real trip on the same dates: three stories ----------------------------------------------------------------
const n = buildGrid(named)!;
eq('3 days, Fri no forecast', n.days.map(d => `${d.dow}:${d.forecast}`), ['Wed:true', 'Thu:true', 'Fri:false']);
eq('Fri has no hours', n.days[2].hours.length, 0);
eq('N = 7 named sources', n.N, 7);
// per source (Wed thirds / Thu thirds): ECMWF 4/14/14 7/0/0, Canada 7/12/1 93/100/100, US GFS 37/24/15 77/0/0,
// Germany 5/5/9 63/53/37, France 6/6/13 17/30/27, US HRRR 0/100/100 77/0/0, UK 14/14/46 14/14/14: six shapes, merged to 3
eq('story names', n.stories.map(s => storyLabel(n, s)), [
  '5 of 7 · Grey both days',   // Thu morning 33 is under 40: grey on the chance words' cut-offs (review R1-4)
  '1 of 7 · Grey Wed, clear all Thu',
  '1 of 7 · Grey Wed morning, clears midday, clouds over Thu midday',
]);
eq('story sources', n.stories.map(s => s.models.join(',')), [
  'ecmwf_ifs025,gfs_seamless,icon_seamless,meteofrance_seamless,ukmo_seamless', 'gem_seamless', 'ncep_hrrr_conus']);
eq('sources in a story add up to N', n.stories.reduce((a, s) => a + s.n, 0), n.N);
// a story's number = the mean of its sources, rounded; hour = best quarter of that
for (const st of n.stories) for (const day of n.days.filter(d => d.forecast)) {
  const ix = st.models.map(m => day.models!.indexOf(m));
  const b = brute(named, day.date, s => Math.round(ix.map(j => Number(s.m[j])).reduce((a, x) => a + x, 0) / ix.length));
  eq(`story ${st.key} ${day.dow} hours`, day.hours.map((_, k) => hourValue(n, day, k, st.key)), b.hours.map(x => x.v));
}
eq('All thirds Wed / Thu', n.days.slice(0, 2).map(d => ([0, 1, 2] as Part[]).map(p => partValue(n, d, p))), [[6, 23, 24], [35, 27, 25]]);
const canada = n.stories.find(s => s.models.join() === 'gem_seamless')!.key;
eq('Canada thirds Wed / Thu', n.days.slice(0, 2).map(d => ([0, 1, 2] as Part[]).map(p => partValue(n, d, p, canada))), [[7, 12, 1], [93, 100, 100]]);
eq('big story Thu morning: the mean per quarter first, then the best (33, not the 36 of each source at its own best)', partValue(n, n.days[1], 0, '0'), 33);
eq('no number on a no-forecast day', partValue(n, n.days[2], 0), null);
eq('best slot skips the no-forecast day', bestPart(n, n.rows[0]), { date: '2026-12-03', part: 0 });
eq('best slot by story (Canada: Thu)', bestPart(n, n.rows[0], canada)?.date, '2026-12-03');
eq('sources text, story', sourcesText(n, '0'), '5 of 7 sources');

// a source missing on a day (6 of 7) has no value that day, and the story still forms
const miss = clone(named);
miss.days[1].models = miss.days[1].models!.filter(m => m !== 'gem_seamless');
miss.days[1].of = 6;
for (const s of miss.days[1].slots) s.m = s.m!.filter((_, j) => j !== 1);
const gm = buildGrid(miss)!;
eq('6 of 7 on Thu: still 7 sources', gm.N, 7);
const gem = gm.stories.find(s => s.models.includes('gem_seamless'))!;
eq('Canada is in a story', !!gem, true);
eq('Canada adds no Thu number to its story', gem.src['2026-12-03'].length, gem.n - 1);
eq('Canada adds its Wed number', gem.src['2026-12-02'].length, gem.n);
const solo = clone(miss);   // every other source the same as ECMWF: two stories, Canada alone with no Thu
for (const d of solo.days) for (const s of d.slots) if (d.models) d.models.forEach((m, k) => { if (m !== 'gem_seamless') s.m![k] = s.m![0]; });
const gso = buildGrid(solo)!;
const gemSolo = gso.stories.find(s => s.models.includes('gem_seamless'))!;
eq('Canada alone, missing Thu: named from Wed only', gemSolo.models.length === 1 ? gemSolo.name : gemSolo.models.join(), 'Grey all Wed, no Thu forecast');
eq('Canada alone has no Thu number', partValue(gso, gso.days[1], 0, gemSolo.key), null);

// models null on one shown forecast day -> All only
const half = clone(named); half.days[0].models = null;
eq('one day without names: no stories', buildGrid(half)!.stories.length, 0);
// models whose count does not match the numbers -> All only
const odd = clone(named); odd.days[0].models = odd.days[0].models!.slice(0, 6);
eq('names that do not match the numbers: no stories', buildGrid(odd)!.stories.length, 0);

// more than 3 classifications merge, the smallest into the nearest
const many = clone(named);
const bump = (j: number, v: number) => { for (const d of many.days) for (const s of d.slots) s.m![j] = v; };
bump(0, 10); bump(1, 50); bump(2, 90); bump(3, 12); bump(4, 52); bump(5, 30); bump(6, 88);
// ecmwf 10, gem 50, gfs 90, icon 12, meteofrance 52, hrrr 30 (grey), ukmo 88: grey 3 / mixed 2 / clear 2
const gs = buildGrid(many)!;
eq('3 groups stay 3', gs.stories.map(s => `${s.n}:${s.name}`), ['3:Grey both days', '2:Mixed both days', '2:Clear both days']);
bump(5, 40);  // hrrr now 'mixed' too (40): still 3
bump(4, 66);  // meteofrance clear-ish 66 -> clear group
const m4 = clone(many); for (const d of m4.days) for (const s of d.slots) { s.m![1] = 62; s.m![5] = 36; }
// grey: ecmwf, icon (10,12) / mixed: gem 62, hrrr 36 / clear: gfs 90, meteofrance 66, ukmo 88 -> 3
eq('merge keeps 3 and every source', buildGrid(m4)!.stories.reduce((a, s) => a + s.n, 0), 7);
const m5 = clone(named);
// make 5 different signatures: per-day patterns
const pat = (j: number, f: (date: string, h: number) => number) => { for (const d of m5.days) for (const s of d.slots) s.m![j] = f(d.date, localHour(s.t, 'America/Denver')); };
pat(0, () => 10); pat(1, () => 10); pat(2, () => 90); pat(3, () => 90);
pat(4, (d) => (d === '2026-12-02' ? 10 : 90)); pat(5, (_, h) => (h < 12 ? 10 : 50)); pat(6, () => 50);
const g5 = buildGrid(m5)!;
eq('five shapes merge to 3', g5.stories.length, 3);
eq('merged stories hold all 7', g5.stories.reduce((a, s) => a + s.n, 0), 7);
eq('most agreed first', g5.stories.map(s => s.n), [...g5.stories.map(s => s.n)].sort((a, b) => b - a));

// ---- story names ---------------------------------------------------------------------------------------------------
const D = (dow: string, c: string) => ({ dow, cls: c.split('') });
eq('mockup ECMWF', storyName([D('Mon', 'ggg'), D('Tue', 'ggg'), D('Wed', 'mmc')]), 'Grey Mon and Tue, clears Wed afternoon');
eq('grey all three', storyName([D('Mon', 'ggg'), D('Tue', 'ggg'), D('Wed', 'ggg')]), 'Grey all three days');
eq('clear all one day', storyName([D('Fri', 'ccc')]), 'Clear all Fri');
eq('grey both days', storyName([D('Wed', 'ggg'), D('Thu', 'ggg')]), 'Grey both days');
eq('grey then clear', storyName([D('Wed', 'ggg'), D('Thu', 'ggg'), D('Fri', 'ccc')]), 'Grey Wed and Thu, clear all Fri');
eq('opens changing', storyName([D('Wed', 'gcc'), D('Thu', 'ccc')]), 'Grey Wed morning, clears midday, clear all Thu');
eq('clears in the afternoon', storyName([D('Wed', 'ggg'), D('Thu', 'ggc')]), 'Grey Wed, clears Thu afternoon');
eq('three uniform grey days run', storyName([D('Wed', 'ggg'), D('Thu', 'ggg'), D('Fri', 'ggg'), D('Sat', 'ccc')]), 'Grey Wed to Fri, clear all Sat');
eq('missing third takes the one before', storyName([D('Wed', 'g-g'), D('Thu', 'ccc')]), 'Grey Wed, clear all Thu');
eq('missing day left out', storyName([D('Wed', '---'), D('Thu', 'ccc')]), 'Clear all Thu');

// ---- words and labels ----------------------------------------------------------------------------------------------
eq('day names', [dayNames('2026-12-02'), dayNames('2027-05-18')], [{ dow: 'Wed', full: 'Wed 2 Dec' }, { dow: 'Tue', full: 'Tue 18 May' }]);
eq('hour text', [0, 7, 12, 13, 23].map(hourText), ['12 AM', '7 AM', '12 PM', '1 PM', '11 PM']);
eq('chance words', [69, 70, 39, 40, 9, 10, null].map(chanceWord), ['Toss-up', 'Good bet', 'Long shot', 'Toss-up', 'Skip', 'Long shot', '']);

// ---- a long Faroes-like day (18 hours): thirds by daylight ---------------------------------------------------------
const fo: GridReply = { tz: 'Atlantic/Faroe', from: '2027-05-18', to: '2027-05-18', days: [{ date: '2027-05-18', of: 1, models: null, slots: [] }], stops: [] };
const t0 = Date.parse('2027-05-18T03:45:00Z'), slots = [], lit: string[] = [];
for (let i = 0; i < 18 * 4 + 2; i++) { slots.push({ t: new Date(t0 + i * 900_000).toISOString(), out: i % 100, m: [i % 100] }); lit.push('s'); }
fo.days[0].slots = slots as any;
fo.stops = [{ id: 'x', name: 'Múlafossur', tier: 'GOD', light: { '2027-05-18': { t0: new Date(t0).toISOString(), s: lit.join('') } } }];
const gf = buildGrid(fo)!;
eq('Faroes May day (4:45 AM to 11:15 PM local): 20 hour columns', gf.days[0].hours.map(h => h.h), Array.from({ length: 20 }, (_, i) => 4 + i));
eq('thirds share the hours', gf.days[0].parts.map(p => p.length), [7, 6, 7]);

// ---- review fixes (3 Dec 2026) -----------------------------------------------------------------------------------------
// R1-1: the best slot is never one that is over. At 9:30 PM Wed every Wed hour is past, so the best moves to Thu.
const wed930 = Date.parse('2026-12-03T04:30:00Z');
eq('R1-1 best slot after Wed is over = Thu', bestPart(g, glacier, 'all', wed930)?.date, '2026-12-03');
eq('R1-1 no best hour on a day that is over', bestHour(g, glacier, wed, 'all', wed930), null);
const wed1pm = Date.parse('2026-12-02T20:00:00Z');
const bh = bestHour(g, glacier, wed, 'all', wed1pm);
eq('R1-1 best hour at 1 PM Wed is 1 PM or later', bh != null && wed.hours[bh].end > wed1pm, true);
// R1-2: each day counts its own sources (Thu: US HRRR does not reach it)
eq('R1-2 per-day source count', g.days.map(d => d.of), [7, 6]);
eq('R1-2 Thu says 6 sources', sourcesText(g, 'all', thu), '6 sources');
eq('R1-2 the grid says which day has fewer', fewerSources(g, g.days), ['Thu: 6 of 7 sources']);
// R1-3: a story counts only its sources with a number that day, and is named from days where half of them have one
const r3 = clone(named);
for (const sl of r3.days[1].slots) for (const j of [0, 2, 3, 4]) sl.m![j] = null;   // Thu: only Canada, US HRRR, UK left
const g3 = buildGrid(r3)!;
eq('R1-3 Thu counts 3 sources', g3.days[1].of, 3);
const big3 = g3.stories.find(s => s.models.includes('ecmwf_ifs025'))!;
eq('R1-3 the ECMWF story on Thu: its sources with a number', storyOn(g3, big3.key, g3.days[1]), big3.models.filter(m => ['gem_seamless', 'ncep_hrrr_conus', 'ukmo_seamless'].includes(m)).length);
eq('R1-3 a story with under half its sources on Thu is not named from Thu',
   big3.name.includes('Thu') === (storyOn(g3, big3.key, g3.days[1]) * 2 >= big3.n), true);
// R1-5: sunrise / sunset from the sun maths (Grand Teton, 2 Dec: ~7:38 AM and ~4:46 PM)
const sun = sunRiseSet({ lat: 43.75, lng: -110.6 }, '2026-12-02', 'America/Denver')!;
eq('R1-5 sunrise / sunset Teton 2 Dec', [tripClockText(new Date(sun.rise).toISOString(), 'America/Denver', false),
   tripClockText(new Date(sun.set).toISOString(), 'America/Denver', false)], ['7:38 AM', '4:46 PM']);   // the same sun maths as Sun & Moon
eq('R1-5 no place, no sun line', sunRiseSet(null, '2026-12-02', 'America/Denver'), null);
const withAt = clone(sample); (withAt as any).at = { lat: 43.75, lng: -110.6 };
eq('R1-5 the day carries the sun times', !!buildGrid(withAt)!.days[0].sun, true);
// R1-11 / R1-12: the dates shown and when the numbers were made
eq('R1-11 range text', [rangeText(g.days), rangeText([g.days[0]])], ['Wed 2 Dec to Thu 3 Dec', 'Wed 2 Dec']);
const made = clone(sample); made.days[0].made = '2026-12-02T15:56:00Z'; made.days[1].made = '2026-12-03T03:45:00Z';
const gmd = buildGrid(made)!;
eq('R1-12 two forecasts: oldest to newest', forecastText(gmd.days, 'America/Denver'), 'forecasts Wed 8:56 AM to Wed 8:45 PM');
eq('R1-12 one day: its own', forecastText([gmd.days[0]], 'America/Denver'), 'forecast Wed 8:56 AM');

// review 2: a story none of whose sources reaches a day says so, and is not offered on that day
const gn = buildGrid(named)!;
const bigN = gn.stories.find(s => s.models.includes('ecmwf_ifs025'))!;
const r4 = clone(named);
const thuIdx = bigN.models.map(m => r4.days[1].models!.indexOf(m)).filter(j => j >= 0);
for (const sl of r4.days[1].slots) for (const j of thuIdx) sl.m![j] = null;   // Thu: none of that story's sources
const g4 = buildGrid(r4)!;
const big4 = g4.stories.find(s => !(s.src[g4.days[1].date]?.length))!;   // regrouped: UK alone has no Thu
eq('review 2: a story with no Thu source exists', !!big4, true);
eq('review 2: story with no Thu source names it', big4.name.endsWith('no Thu forecast'), true);
eq('review 2: that story has 0 sources on Thu', storyOn(g4, big4.key, g4.days[1]), 0);

// ---- review 2 leftovers (3 Dec 2026) -------------------------------------------------------------------------------
{
  // N2-4: a third that has begun counts only the hours still ahead; one wholly over keeps its whole number
  const gw = buildGrid(named)!;
  const d0 = gw.days[0];
  const ks = d0.parts[0];
  const hv = ks.map(k => hourValue(gw, d0, k));
  const cut = d0.hours[ks[0]].end;                    // just after the first morning hour ends
  const want = Math.max(...hv.slice(1).filter((x): x is number => x != null));
  eq('N2-4: begun morning = best of the hours ahead', partValue(gw, d0, 0, 'all', cut), want);
  eq('N2-4: no now = best of every hour (unchanged)', partValue(gw, d0, 0, 'all', 0), Math.max(...hv.filter((x): x is number => x != null)));
  const after = d0.hours[ks[ks.length - 1]].end;
  eq('N2-4: morning over = its whole number', partValue(gw, d0, 0, 'all', after), partValue(gw, d0, 0));
  eq('N2-4: first hour past at the cut', hourPast(d0.hours[ks[0]], cut), true);
  // the case the review named: a past hour higher than every hour ahead
  const r5 = clone(named);
  const g5a = buildGrid(r5)!;
  const day5 = g5a.days[0], h0 = day5.hours[day5.parts[0][0]];
  for (const i of h0.idx) { (r5.days[0].slots as any)[i].out = 99; }
  const g5 = buildGrid(r5)!;
  eq('N2-4: a gone 99 is not shown once the morning has begun', partValue(g5, g5.days[0], 0, 'all', h0.end) !== 99, true);
  eq('N2-4: ... but is before it begins', partValue(g5, g5.days[0], 0, 'all', h0.start), 99);
  // N2-3: an old saved copy mid-trip vs a finished trip
  const last = gw.days[gw.days.length - 1].date;
  const later = (dd: string, n: number) => new Date(Date.parse(dd + 'T12:00:00Z') + n * 86400000).toISOString().slice(0, 10);
  const gm = { ...gw, last: later(last, 3) };
  eq('N2-3: mid-trip old copy', noDaysText(gm, later(last, 1)), `Saved weather is from ${gw.days[gw.days.length - 1].full} · nothing saved for today`);
  eq('N2-3: after the last day', noDaysText(gm, later(last, 4)), "This trip's days are over.");
  eq('N2-3: last day itself is mid-trip', noDaysText(gm, later(last, 3)).startsWith('Saved weather is from'), true);
  eq('N2-3: model keeps the reply last', buildGrid({ ...named, last: '2027-01-04' })!.last, '2027-01-04');
}
console.log(fail ? `${fail} FAILED` : 'ALL PASS');

function LIGHTW(c: string) { return ({ f: 'front light', s: 'side light', b: 'backlit', h: 'in shade' } as any)[c] ?? c; }
