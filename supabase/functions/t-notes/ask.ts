// Ask T (Tell T, worksheet g4): questions that change nothing. The answers are put together here from what T has
// already stored (its newest plan for each day, the forecast grid per place), never written by Claude, so an answer
// cannot say something the plan does not.
import { dayWords, type TripCtx } from './logic.ts';

const list = (a: string[]) => a.length <= 1 ? (a[0] ?? '') : `${a.slice(0, -1).join(', ')} and ${a[a.length - 1]}`;
const clockIn = (iso: string, tz: string) => new Intl.DateTimeFormat('en-US', { timeZone: tz, hour: 'numeric', minute: '2-digit' }).format(new Date(iso));

// ---- The best day, as the app shows it (round 12, fourth review R4-2, 2 Dec 2026) ----------------------------------
// The answer read "Oxbow Bend looks best on Wed 2 Dec around 3:30 PM; Tue 1 Dec is about as good. T has not put it on a day
// yet" while every screen of the app said best Thu, Oxbow was on Phil's own Wed and Thu lists and Tue was over. Causes:
// (1) the answer ranked the raw forecast grid (solver_subject_grid, ECMWF mean) while the app ranks the ONE chance it
// shows (T's peaks-out number on T's newest day plans, bestDayAhead); (2) today counted whole, its moments already passed;
// (3) "T has not put it on a day" looked at T's plan only and said nothing of Phil's own list. Now the same rule as the
// app's services/bestDay.ts: each trip day's newest T day plan (a forecast plan over a typical-light one), T's plan (rank 1)
// and Phil's own day (rank 0), each visit at its shown chance (T's peaks, else the day's sky over the stay from t_day_sky,
// else T's calibrated chance, else its raw share), a visit of today that has ended left out, the highest chance wins,
// ties to the earlier day. The grid stays only as the fallback when no plan holds the place.
export type ChanceVisit = { date: string; rank: number; stop_id: string; name: string; start: string | null; end: string | null; p: number };
// deno-lint-ignore no-explicit-any
export function shownChance(v: any, sky: { slots: { t: string; out: number }[] } | null): number | null {
  const fin = (x: unknown) => (typeof x === 'number' && Number.isFinite(x) ? x : null);
  const peaks = fin(v.peaks);
  if (peaks != null) return peaks;
  const a = Date.parse(v.start ?? ''), b = Date.parse(v.end ?? v.start ?? '');
  if (sky?.slots?.length && Number.isFinite(a)) {
    let best: number | null = null;
    for (const sl of sky.slots) { const t = Date.parse(sl.t); if (t >= a - 8 * 60_000 && t <= Math.max(a, b) && (best == null || sl.out > best)) best = sl.out; }
    if (best != null) return Math.max(0, Math.min(1, best / 100));
  }
  return fin(v.chance) ?? fin(v.p_good);
}
// The best of the place's visits still ahead (now in ms): highest shown chance, ties to the earlier day.
export function bestAhead(vs: ChanceVisit[], today: string, now: number): ChanceVisit | null {
  let top: ChanceVisit | null = null;
  for (const v of vs) {
    if (v.date < today) continue;
    if (v.date === today && Date.parse(v.end ?? v.start ?? '') <= now) continue;
    const pct = Math.round(100 * v.p), tp = top ? Math.round(100 * top.p) : -1;
    if (!top || pct > tp || (pct === tp && v.date < top.date)) top = v;
  }
  return top;
}

// deno-lint-ignore no-explicit-any
async function planVisits(db: any, ctx: TripCtx, dates: string[]): Promise<ChanceVisit[]> {
  const { data: runs } = await db.from('solver_runs').select('id, plan_date, created_at, stats').eq('trip_id', ctx.tripId)
    .eq('stats->>planner', 'T').eq('stats->>kind', 'day').order('created_at', { ascending: false }).limit(300);
  // the newest run per trip date, a forecast plan before a typical-light one (the app's latestByDay)
  const pick = new Map<string, { fc?: string; light?: string }>();
  // deno-lint-ignore no-explicit-any
  for (const r of (runs ?? []) as any[]) {
    const d = r.stats?.days?.[0]?.trip_date ?? r.plan_date;
    if (!d || !dates.includes(d)) continue;
    const m = pick.get(d) ?? {};
    const k = r.stats?.days?.[0]?.light_only ? 'light' : 'fc';
    if (!m[k]) m[k] = r.id;
    pick.set(d, m);
  }
  const runDate = new Map<string, string>();
  for (const [d, m] of pick) { const id = m.fc ?? m.light; if (id) runDate.set(id, d); }
  if (!runDate.size) return [];
  const { data: plans } = await db.from('solver_plans').select('run_id, rank, visits').in('run_id', [...runDate.keys()]).in('rank', [0, 1]);
  const out: ChanceVisit[] = [];
  const skies = new Map<string, { slots: { t: string; out: number }[] } | null>();
  // deno-lint-ignore no-explicit-any
  for (const p of (plans ?? []) as any[]) {
    const date = runDate.get(p.run_id)!;
    // deno-lint-ignore no-explicit-any
    for (const v of (p.visits ?? []) as any[]) {
      if (v.booked || v.done) continue;
      let sky = null;
      if (typeof v.peaks !== 'number') {
        if (!skies.has(date)) { const { data } = await db.rpc('t_day_sky', { p_trip: ctx.tripId, p_date: date }); skies.set(date, data ?? null); }
        sky = skies.get(date) ?? null;
      }
      const c = shownChance(v, sky);
      if (c != null) out.push({ date, rank: p.rank, stop_id: v.stop_id, name: v.name, start: v.start ?? null, end: v.end ?? null, p: c });
    }
  }
  return out;
}

// deno-lint-ignore no-explicit-any
export async function askT(db: any, ctx: TripCtx, q: { kind: string; places: string[]; text: string }): Promise<string[]> {
  const places = (q.places ?? []).map(n => ctx.places.find(p => p.name === n)).filter((p): p is NonNullable<typeof p> => !!p);
  if ((q.kind !== 'why' && q.kind !== 'best_day') || !places.length)
    return ["T can't answer that one yet. It can tell you why a place is on a day, the best day for a place, and what a change would cost (\"what if we skip ...\")."];
  const left = ctx.dates.filter(d => d >= ctx.today);
  const dates = left.length ? left : ctx.dates;
  // T's newest plan for each day (a whole-week accept is a copy, not a plan).
  const { data: runs } = await db.from('solver_runs').select('id, plan_date, created_at, stats').eq('trip_id', ctx.tripId)
    .eq('stats->>planner', 'T').in('plan_date', dates).order('created_at', { ascending: false }).limit(500);
  const newest = new Map<string, string>();
  // deno-lint-ignore no-explicit-any
  for (const r of (runs ?? []) as any[]) if (r.stats?.kind !== 'week_apply' && !newest.has(r.plan_date)) newest.set(r.plan_date, r.id);
  const { data: plans } = newest.size ? await db.from('solver_plans').select('run_id, visits').in('run_id', [...newest.values()]).eq('rank', 1) : { data: [] };
  // deno-lint-ignore no-explicit-any
  const visits = ((plans ?? []) as any[]).flatMap(p => (p.visits ?? []) as any[]).filter(v => !v.booked);
  const { data: grid } = await db.rpc('solver_subject_grid', { p_trip: ctx.tripId });
  const L: string[] = [];
  let allPlan: ChanceVisit[] | undefined;
  for (const p of places) {
    // deno-lint-ignore no-explicit-any
    const on = visits.filter((v: any) => v.name === p.name).sort((a: any, b: any) => String(a.start).localeCompare(String(b.start)));
    // deno-lint-ignore no-explicit-any
    const where = (v: any) => `${dayWords(v.trip_date ?? v.date)} at ${clockIn(v.start, ctx.tz)}`;
    // deno-lint-ignore no-explicit-any
    const pct = (v: any) => (typeof v.chance === 'number' ? ` About ${Math.round(v.chance * 100)}% chance of a good shot.` : '');
    // The forecast grid: each day's best moment for the place (any of its entries), best first.
    const best = new Map<string, { mean: number; at: string; source: string }>();
    // deno-lint-ignore no-explicit-any
    for (const g of ((grid ?? []) as any[]).filter(g => p.ids.includes(g.stop_id) && dates.includes(g.trip_date))) {
      const b = best.get(g.trip_date);
      if (!b || g.mean > b.mean) best.set(g.trip_date, { mean: Number(g.mean), at: g.best_at, source: g.source });
    }
    // The grid knows nothing of flights: on the first trip day a best moment before the landing, and on the last one
    // after the flight out, cannot be used, so that day is left out of the ranking (11 Nov 2026: "best on Tue 29 Dec
    // around 8:00 AM" with a noon landing).
    const clockMin = (t: string) => { const m = /(\d{1,2}):(\d{2})\s*([AP]M)?/i.exec(t ?? ''); if (!m) return null;
      let h = Number(m[1]) % 12; if (/pm/i.test(m[3] ?? '')) h += 12; else if (!m[3]) h = Number(m[1]); return h * 60 + Number(m[2]); };
    const localMin = (iso: string) => { const p = new Intl.DateTimeFormat('en-GB', { timeZone: ctx.tz, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(iso)).split(':').map(Number); return p[0] * 60 + p[1]; };
    const first = ctx.dates[0], last = ctx.dates[ctx.dates.length - 1];
    const landing = Math.min(...ctx.bookings.filter(b => b.date === first).map(b => clockMin(b.time) ?? Infinity), Infinity);
    const flight = Math.max(...ctx.bookings.filter(b => b.date === last).map(b => clockMin(b.time) ?? -Infinity), -Infinity);
    for (const [d, b] of [...best.entries()]) {
      if (!b.at) continue;
      if (d === first && Number.isFinite(landing) && localMin(b.at) < landing) best.delete(d);
      if (d === last && Number.isFinite(flight) && localMin(b.at) > flight) best.delete(d);
    }
    const ranked = [...best.entries()].sort((a, b) => b[1].mean - a[1].mean || a[0].localeCompare(b[0]));
    if (q.kind === 'why') {
      if (!on.length) L.push(`${p.name} is not on T's plan for any day left.`);
      // deno-lint-ignore no-explicit-any
      for (const v of on as any[]) L.push(`${p.name} is on ${where(v)}: ${v.why ?? 'its best fit that day'}.${v.move_why ? ` It ${v.move_why}.` : ''}${pct(v)}`);
    } else {
      // the app's best day first (round 12, R4-2)
      const now = Date.now();
      const mineV = (allPlan ??= await planVisits(db, ctx, dates)).filter(v => p.ids.includes(v.stop_id) || v.name === p.name);
      const ahead = mineV.filter(v => v.date > ctx.today || (v.date === ctx.today && Date.parse(v.end ?? v.start ?? '') > now));
      const top = bestAhead(mineV, ctx.today, now);
      if (top) {
        const pc = (x: ChanceVisit) => Math.round(100 * x.p);
        const near = [...new Set(ahead.filter(v => v.date !== top.date && Math.abs(pc(v) - pc(top)) <= 2 && pc(v) <= pc(top)).map(v => v.date))].sort().slice(0, 2);
        const atT = (v: ChanceVisit) => `${dayWords(v.date)}${v.start ? ` at ${clockIn(v.start, ctx.tz)}` : ''}`;
        L.push(`${p.name} looks best on ${atT(top)} (${pc(top)}% chance, ${top.rank === 1 ? "T's plan" : 'your list'})${near.length ? `; ${list(near.map(dayWords))} ${near.length === 1 ? 'is' : 'are'} about as good` : ''}.`);
        const tOn = ahead.filter(v => v.rank === 1).sort((a, b) => String(a.start).localeCompare(String(b.start)));
        const yOn = ahead.filter(v => v.rank === 0).sort((a, b) => String(a.start).localeCompare(String(b.start)));
        L.push(tOn.length ? `T's plan has it ${list(tOn.map(atT))}.`
          : yOn.length ? `T's plan leaves it out; your list has it ${list(yOn.map(atT))}.` : `T has not put it on a day yet.`);
        continue;
      }
      if (ranked.length) {
        const top = ranked[0], near = ranked.filter(r => r !== top && top[1].mean - r[1].mean <= 0.05).slice(0, 2);
        const when = (r: typeof top) => `${dayWords(r[0])}${r[1].at ? ` around ${clockIn(r[1].at, ctx.tz)}` : ''}${r[1].source === 'light' ? ' (typical weather only, no forecast yet)' : ''}`;
        L.push(`${p.name} looks best on ${when(top)}${near.length ? `; ${list(near.map(r => dayWords(r[0])))} ${near.length === 1 ? 'is' : 'are'} about as good` : ''}.`);
        const worst = ranked[ranked.length - 1];
        if (ranked.length > 2 && top[1].mean - worst[1].mean > 0.15) L.push(`Its weakest day is ${dayWords(worst[0])}.`);
      } else L.push(`T has no forecast or light numbers for ${p.name} yet.`);
      // deno-lint-ignore no-explicit-any
      // deno-lint-ignore no-explicit-any
      const onBest = ranked.length && (on as any[]).some(v => ranked.some(r => r[0] === (v.trip_date ?? v.date) && ranked[0][1].mean - r[1].mean <= 0.05));
      L.push(on.length ? `T has it on ${list((on as any[]).map(where))}.${on.length === 1 ? pct(on[0]) : ''}${ranked.length && !onBest ? ' T picked that day to fit the rest of the week (every place once, the drives, your bookings).' : ''}` : `T has not put it on a day yet.`);
    }
  }
  return L;
}
