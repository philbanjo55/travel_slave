// missed_first checks (2 Dec 2026). Pure: no database, no network.
//   deno run --no-lock tools/missed_first/outing_search_test.ts
// 1. Switch off = unchanged: the outing-day search now lives in solver-replay-lab/outing_search.ts. Here the OLD inline
//    search (index.ts before this change, copied below with only its inputs made parameters and the 200000 cap a
//    parameter) and the new outingSearch() are run on 20,000 random instances (1-7 places, 1-8 days, tier_first on /
//    off, protect_long_big on / off, small and full call caps), with mf = null and with mf = {units: []}:
//    and with a missed place that has no fair day: the assignment, the score and the number of calls must be identical.
//    Then, switch on, random instances: the result must keep the rule.
// 2. Switch on: the rule on the case it was built for (bench miss_good1, week 2025-12-21, Wed evening = night 3,
//    numbers rebuilt from that night's forecast builds, approximate), plus GOD-first and grey-day cases.
import { outingSearch } from '../../supabase/functions/solver-replay-lab/outing_search.ts';

type Node = { ws: number; dur: number };
function oldSearch(longs: number[][], nodes: Node[], protBig: number[][], tierFirst: boolean, remaining: string[],
                   win: number[][], gainT: number[][], CAP: number) {
  const durOf = (u: number[]) => Math.min(...u.map(x => nodes[x].dur));
  // ---- copied from index.ts (HEAD before missed_first), unchanged apart from CAP ----
  const used = remaining.map(() => 0), assign: number[] = [];
  let bestA: number[] = [], bestS = -Infinity, calls = 0;
  const dfs = (k: number, sc: number) => {
    if (++calls > CAP) return;
    if (k === longs.length) { if (sc > bestS) { bestS = sc; bestA = [...assign]; } return; }
    const u = longs[k], d = durOf(u);
    let any = false;
    for (let i = 0; i < remaining.length; i++) {
      if (used[i] + d > win[k][i]) continue;
      used[i] += d; assign.push(i); dfs(k + 1, sc + gainT[k][i]); assign.pop(); used[i] -= d; any = true;
    }
    if (!any || protBig.length) { assign.push(-1); dfs(k + 1, sc - (tierFirst ? 10 * (1 + Math.max(...u.map(x => nodes[x].ws))) : 10)); assign.pop(); }
  };
  dfs(0, 0);
  // ---- end of copy ----
  return { assign: bestA, score: bestS, calls };
}

let seed = 12345;
const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
const pick = <T,>(a: T[]) => a[Math.floor(rnd() * a.length)];
let fails = 0, n1 = 0, nOn = 0, nFall = 0;
const check = (ok: boolean, what: string) => { if (!ok) { fails++; console.log('FAIL', what); } };

for (let t = 0; t < 20000; t++) {
  const nU = 1 + Math.floor(rnd() * 7), nD = 1 + Math.floor(rnd() * 8);
  const nodes: Node[] = [], longs: number[][] = [];
  for (let k = 0; k < nU; k++) {
    const sz = rnd() < 0.2 ? 2 : 1, u: number[] = [];
    for (let j = 0; j < sz; j++) { nodes.push({ ws: pick([10, 5, 2, 1, 1]), dur: pick([90, 125, 165, 170, 245, 390, 400]) }); u.push(nodes.length - 1); }
    longs.push(u);
  }
  const remaining = Array.from({ length: nD }, (_, i) => `d${i}`);
  const win = longs.map(() => remaining.map(() => (rnd() < 0.2 ? 0 : pick([0, 120, 200, 300, 440, 600]))));
  const gainT = longs.map(() => remaining.map((_, i) => Math.round(rnd() * 1000) / 1000 - 0.001 * i));
  const tierFirst = rnd() < 0.5, prot = rnd() < 0.3 ? [longs[0]] : [], cap = rnd() < 0.2 ? 1 + Math.floor(rnd() * 500) : 200000;
  const a = oldSearch(longs, nodes, prot, tierFirst, remaining, win, gainT, cap);
  const greyAll = { units: [0], fair: longs.map(() => remaining.map(() => false)) };  // a missed place with no fair day
  for (const mf of [null, { units: [] as number[], fair: [] as boolean[][] }, greyAll]) {
    const b = outingSearch({ nDays: nD, dur: longs.map(u => Math.min(...u.map(x => nodes[x].dur))), tw: longs.map(u => Math.max(...u.map(x => nodes[x].ws))),
                             win, gain: gainT, tierFirst, leaveAny: prot.length > 0, maxCalls: cap, mf });
    n1++;
    check(JSON.stringify(a.assign) === JSON.stringify(b.assign) && a.score === b.score && a.calls === b.calls && !b.fallback && b.rejected === 0,
          `off-path #${t} ${JSON.stringify({ a, b: { assign: b.assign, score: b.score, calls: b.calls } })}`);
  }
  // Switch on, random: the result keeps the rule (or says it fell back), and a missed place on none of its fair days
  // is kept off them only by places of its tier or higher.
  if (cap === 200000 && nU >= 2) {
    const dur = longs.map(u => Math.min(...u.map(x => nodes[x].dur))), tw = longs.map(u => Math.max(...u.map(x => nodes[x].ws)));
    const m = Math.floor(rnd() * nU), fair = longs.map((_, k) => remaining.map(() => k === m && rnd() < 0.5));
    const r = outingSearch({ nDays: nD, dur, tw, win, gain: gainT, tierFirst, leaveAny: prot.length > 0, mf: { units: [m], fair } });
    nOn++;
    if (!r.fallback && !(r.assign[m] >= 0 && fair[m][r.assign[m]])) for (let i = 0; i < nD; i++) {
      if (!fair[m][i] || win[m][i] < dur[m]) continue;
      const hi = r.assign.reduce((t, d, k) => t + (k !== m && d === i && tw[k] >= tw[m] ? dur[k] : 0), 0);
      check(hi + dur[m] > win[m][i], `on #${t}: missed place kept off fair day ${i} by lower tiers only`);
    }
    if (r.fallback) nFall++;
  }
}
console.log(`off-path: ${n1} runs, ${fails} differ; switch on: ${nOn} random runs, rule kept in all but ${nFall} fallbacks`);

// Week 2025-12-21, Wed evening (night 3; remaining trip days Thu 1 Jan, Fri 2 Jan, Sat 3 Jan = ski return 12:40, Sun 4 Jan
// = flight, no skis). Forecast builds of that evening: every peak-needing place shares one sky; mean of the best moment
// ~0.57 on Thu (good in 3 of 6 models), ~0.37 on Fri (0 of 5); Emily's Pond (fine in cloud) 0.84 / 0.74; Sat / Sun ~0.3
// (no build read, a guess: the result does not depend on it). Day size (winOn): ~428 min Thu / Fri, ~196 Sat (skis back
// 12:40), 0 Sun.
const P = ['Teton Park Road (A)', "Emily's Pond (C)", 'Taggart & Bradley (B)', 'Jenny Lake (S, missed)', 'Swan Lake (B)'];
const dur = [165, 170, 400, 390, 125], tw = [2, 1, 1, 5, 1];
const win = dur.map(() => [428, 428, 196, 0]);
const g = (thu: number, fri: number) => [thu, fri - 0.001, 0.3 - 0.002, 0.3 - 0.003];
const gain = [g(0.55, 0.37), g(0.84, 0.74), g(0.55, 0.37), g(0.57, 0.37), g(0.55, 0.37)];
const say = (r: { assign: number[] }) => P.map((p, k) => `${p}: ${['Thu', 'Fri', 'Sat', 'Sun'][r.assign[k]] ?? 'left out'}`).join(', ');
const off = outingSearch({ nDays: 4, dur, tw, win, gain, tierFirst: true, leaveAny: false, mf: null });
console.log('Wed evening, switch off:', say(off));
// The list is in stop-id order (Teton Park Road, Emily's Pond, Taggart & Bradley, Jenny Lake, Swan Lake): a place is
// left out only when no day has room for it, and Taggart & Bradley always finds the full day Jenny Lake would need.
check(off.assign[3] === -1 && off.assign[0] === 0, 'off: Jenny Lake gets no day, Thu goes to lower outings (as the bench did)');
const J = 3;
const fair = dur.map((_, k) => (k === J ? [true, false, true, true] : [false, false, false, false]));
const on = outingSearch({ nDays: 4, dur, tw, win, gain, tierFirst: true, leaveAny: false, mf: { units: [J], fair } });
console.log('Wed evening, missed_first:', say(on), `(${on.rejected} assignments refused)`);
check(on.assign[J] === 0, 'on: Jenny Lake gets Thu, its one fair day');
check(on.assign.every((d, k) => k === J || d !== 0 || tw[k] >= 5), 'on: no lower outing shares Thu with it');

// GOD first: a protected GOD place (245 min) whose last day is Thu keeps it; the missed S place is not forced in.
const on2 = outingSearch({ nDays: 4, dur: [...dur, 245], tw: [...tw, 10], win: [...win, [428, 0, 0, 0]], gain: [...gain, g(0.55, 0.37)],
                           tierFirst: true, leaveAny: true, mf: { units: [J], fair: [...fair, [false, false, false, false]] } });
console.log('with a protected GOD place on Thu:', say(on2), '; GOD place:', ['Thu', 'Fri', 'Sat', 'Sun'][on2.assign[5]] ?? 'left out');
check(on2.assign[5] === 0 && on2.assign[J] !== 0, 'GOD keeps Thu');

// Grey everywhere: no fair day = the plan of the switch off.
const on3 = outingSearch({ nDays: 4, dur, tw, win, gain, tierFirst: true, leaveAny: false, mf: { units: [J], fair: dur.map(() => [false, false, false, false]) } });
check(JSON.stringify(on3.assign) === JSON.stringify(off.assign) && on3.calls === off.calls, 'no fair day: unchanged');
// Fair only on a day too short for it (Sat, skis back at 12:40): unchanged too.
const on3b = outingSearch({ nDays: 4, dur, tw, win, gain, tierFirst: true, leaveAny: false, mf: { units: [J], fair: dur.map(() => [false, false, true, false]) } });
check(JSON.stringify(on3b.assign) === JSON.stringify(off.assign), 'fair only where it cannot fit: unchanged');
// A missed GOD place comes before an S outing not yet done (Phil): S is "lower" for a GOD.
const on4 = outingSearch({ nDays: 2, dur: [390, 245], tw: [5, 10], win: [[428, 428], [428, 428]], gain: [[0.6, 0.6], [0.1, 0.9]], tierFirst: true, leaveAny: false,
                           mf: { units: [1], fair: [[false, false], [true, false]] } });
check(on4.assign[1] === 0 && on4.assign[0] === 1, 'missed GOD takes its fair day ahead of an S outing');

console.log(fails ? `${fails} FAILED` : 'all checks pass');
if (fails) Deno.exit(1);
