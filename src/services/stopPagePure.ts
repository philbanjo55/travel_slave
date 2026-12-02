// Pure helpers of the stop page (walk-through fixes, 1 Dec 2026): no React Native, no network, so they run in the
// tests under tools/sense_b (npx tsx tools/sense_b/stop_page_test.ts).
import { sunPosition, SUN_UP_GEO } from '../utils/sunEngine';
export type TSlot = { t: string; pct: number; good: number; of: number };

// ONE daylight rule for every "best time" the stop page and the old Planner name (round 8, NEWER-2, 1 Dec 2026: Wed's stop
// pages said "5:00 PM - 5:30 PM · best of the day" with sunset at 4:46 PM on the same page, the chart's BEST mark sat in
// the dark and T's reasons leaned on it, "its best hour goes to ..."). A 15-min slot counts only when the sun is up at
// the stop in the middle of it (the same horizon the sun times use, SUN_UP_GEO). null when the stop has no position:
// then every slot counts, as before.
export function daylit(lat: number | null | undefined, lng: number | null | undefined): ((iso: string) => boolean) | null {
  const la = Number(lat), lo = Number(lng);
  if (lat == null || lng == null || !Number.isFinite(la) || !Number.isFinite(lo)) return null;
  return (iso: string) => {
    const t = Date.parse(iso);
    return Number.isFinite(t) && sunPosition(t + 7.5 * 60_000, la, lo).geo >= SUN_UP_GEO;
  };
}
const n = (v: any): number | null => {
  if (v == null) return null;
  const x = typeof v === 'number' ? v : parseFloat(v);
  return Number.isFinite(x) ? x : null;
};

// The LOCAL date a stored forecast is for. forecast_valid_for is a UTC timestamp, so its first 10 characters are the UTC
// date: a 4:45 PM Jackson stop (matched to the 5 PM hour = 00:00 UTC) read as the next day and was labelled
// "PREVIEW · Dec 1" among stops that said "LIVE · Nov 30" (walk-through S7, 1 Dec 2026). The pull's provenance holds the
// local date it asked for, and the local hour it matched.
export function forecastLocalDate(row: { forecast_valid_for?: string | null } | null | undefined): string | null {
  const p = (row as any)?.raw?.provenance;
  const d = p?.forecast_date ?? (typeof p?.matched_time_local === 'string' ? p.matched_time_local.slice(0, 10) : null);
  if (typeof d === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(d)) return d;
  return row?.forecast_valid_for ? row.forecast_valid_for.slice(0, 10) : null;
}


// ─────────────────────────────────────────
// THE CARD'S NUMBERS: THE MIDDLE OF THE MODELS (walk-through S2, 1 Dec 2026)
// Every number on the stop's weather card used to be ONE model's (the "primary", picked per pull by a skill score;
// on 30 Nov Canada's GEM), and that model's own fields don't agree with each other: its total cloud (44%) sat below
// its own mid layer (52%), its rain chance (99%) sat beside its own 0 mm for the hour, and its low cloud read 0% while
// 9 other centres had a median of 93% (Willow Flats, 11 AM): "Low 0%" on a page where T's sources say the peaks are
// hidden. The pull already stores the spread across centres (one model per forecasting centre) for this hour, so the
// card shows the middle of those instead, says so, and keeps the one-model numbers for the compare table only.
// ─────────────────────────────────────────
export type MiddleOfModels = {
  cloud: number | null;        // total cloud %, median across centres
  low: number | null;          // low cloud % (the layer that hides a summit)
  rainChance: number | null;   // chance of rain or snow this hour, %
  rainMm: number | null;       // how much, mm in the hour
  gustKmh: number | null;
  centres: number | null;      // how many centres the cloud number is the middle of
};
export function middleOfModels(row: unknown): MiddleOfModels | null {
  if (!row) return null;
  const cons: any = (row as any).display?.consensus ?? (row as any).raw?.consensus?.by_variable ?? null;
  if (!cons || typeof cons !== 'object') return null;
  const med = (k: string): number | null => n(cons?.[k]?.median);
  const out: MiddleOfModels = {
    cloud: med('cloud_cover'), low: med('cloud_cover_low'), rainChance: med('precipitation_probability'),
    rainMm: med('precipitation'), gustKmh: med('wind_gusts_10m'),
    centres: n(cons?.cloud_cover?.centres_reporting) ?? n(cons?.precipitation?.centres_reporting),
  };
  return out.cloud == null && out.rainChance == null && out.low == null ? null : out;
}
// "about 0.1 mm at 3:30 PM" / "none in most at 3:30 PM": the amount beside a chance, so 94% never sits beside
// "none expected" without saying they are two different things.
export function rainAmountText(mm: number | null | undefined, at?: string | null): string | null {
  if (mm == null) return null;
  const when = at ? ` at ${at}` : '';
  if (mm < 0.05) return `most say none${when}`;
  return `about ${mm < 1 ? mm.toFixed(1) : Math.round(mm)} mm${when}`;
}

// ONE reading of a stop's stay for the stop page (round 5, 1 Dec 2026): the T card's "At your ..." line and the weather
// card's headline both read it. A stay of 45 min or more is judged over the WHOLE stay, whatever hour its best moment
// falls in (Jenny Lake 10:45 AM-5:15 PM read "At your 10:45 AM · front light", and Moulton 8:00 AM-12:05 PM read the old
// way again, because the stay wording only showed when the best moment was more than 10 min after the start; the
// weather headline read only the first minute). A shorter stay is read at its start (nearest slot within 31 min).
export const LONG_STAY_MIN = 45;
export type StayRead<S> = { long: boolean; from: number | null; to: number | null; best: { slot: S; min: number } | null };
// ok (round 8): only slots it accepts can be a long stay's best moment (the daylight rule, daylit); the nearest slot of a
// short stay is read whatever the light (it is "at your time").
export function judgeStay<S>(slots: S[] | null | undefined, minuteOf: (s: S) => number | null, value: (s: S) => number,
                             from: number | null | undefined, minutes: number | null | undefined, ok?: ((s: S) => boolean) | null): StayRead<S> {
  if (from == null) return { long: false, from: null, to: null, best: null };
  const dur = Math.max(0, Number(minutes ?? 0));
  const long = dur >= LONG_STAY_MIN, to = from + dur;
  let best: { slot: S; min: number } | null = null, gap = 31;
  for (const s of slots ?? []) {
    const m = minuteOf(s);
    if (m == null) continue;
    if (long) { if (m >= from - 7 && m <= to && (!ok || ok(s)) && (!best || value(s) > value(best.slot))) best = { slot: s, min: m }; }
    else if (Math.abs(m - from) < gap) { gap = Math.abs(m - from); best = { slot: s, min: m }; }
  }
  return { long, from, to, best };
}

// The best slot inside a stay [from, to] (minutes of the day, trip time): "best around 8:00 AM, inside your stay"
// (walk-through S9: a 6:25-10:30 AM visit was judged by its first minute only).
export function bestInStay(slots: TSlot[] | null | undefined, minuteOf: (t: string) => number | null, from: number, to: number,
                           ok?: ((iso: string) => boolean) | null): { slot: TSlot; min: number } | null {
  let best: { slot: TSlot; min: number } | null = null;
  for (const s of slots ?? []) {
    const m = minuteOf(s.t);
    if (m == null || m < from - 7 || m > to || (ok && !ok(s.t))) continue;
    if (!best || s.pct > best.slot.pct) best = { slot: s, min: m };
  }
  return best;
}

// T's peaks-out chance (t_day_sky slots, 0-100 per 15 min) averaged per local hour; hours with no slot are absent.
export function skyHours(slots: { t: string; out: number }[] | null | undefined, minuteOf: (t: string) => number | null): Map<number, number> {
  const acc = new Map<number, { s: number; k: number }>();
  for (const sl of slots ?? []) {
    const m = minuteOf(sl.t);
    if (m == null || typeof sl.out !== 'number') continue;
    const h = Math.floor(m / 60), a = acc.get(h) ?? { s: 0, k: 0 };
    a.s += sl.out; a.k += 1; acc.set(h, a);
  }
  const out = new Map<number, number>();
  acc.forEach((a, h) => out.set(h, Math.round(a.s / a.k)));
  return out;
}

// The day's best window (round 8: the same daylight rule): the run of slots around the highest value that stay within 1
// point of it, among the slots `ok` accepts (daylit); a slot it refuses ends the run. null = no slot counts.
export function bestWindowOf(slots: TSlot[], ok?: ((iso: string) => boolean) | null): [number, number] | null {
  if (!slots.length) return null;
  const good = (i: number) => !ok || ok(slots[i].t);
  let top = -1;
  slots.forEach((s, i) => { if (good(i) && (top < 0 || s.pct > slots[top].pct)) top = i; });
  if (top < 0 || slots[top].pct <= 0) return null;
  let a = top, b = top;
  while (a > 0 && good(a - 1) && slots[a - 1].pct >= slots[top].pct - 1) a--;
  while (b < slots.length - 1 && good(b + 1) && slots[b + 1].pct >= slots[top].pct - 1) b++;
  return [a, b];
}

// A long stay's best moment from the day's sky, as an ISO time (round 8, NEWER-9 / X4: the old Planner said Jenny Lake
// "best at 4:15 PM" from T's own light-weighted peak while the stop page said "best around 10:45 AM, inside your stay"
// from the sky). The stop page's rule (judgeStay): a stay of LONG_STAY_MIN or more, its highest peaks-out slot from 7 min
// before the start to the end, in daylight (daylit), the earliest on a tie. null for a short stay or no sky.
export function stayBestAt(slots: { t: string; out: number }[] | null | undefined, startMs: number, endMs: number,
                           ok?: ((iso: string) => boolean) | null): string | null {
  if (!slots?.length || !Number.isFinite(startMs) || !Number.isFinite(endMs) || endMs - startMs < LONG_STAY_MIN * 60_000) return null;
  let best: { t: string; out: number } | null = null;
  for (const sl of slots) {
    const t = Date.parse(sl.t);
    if (!Number.isFinite(t) || t < startMs - 7 * 60_000 || t > endMs || (ok && !ok(sl.t))) continue;
    if (!best || sl.out > best.out) best = sl;
  }
  return best ? best.t : null;
}

// Does the stop page's weather card keep to plain facts (no stars, no "Excellent · go", no "9 of 10 shootable")? Yes on
// a trip T plans (S1), and also while T's plan is still loading (round 9, run 10: Jenny Lake's page showed the old
// verdict for its first seconds, before the plan arrived). Only a loaded planner with no plan for the day and no plan
// anywhere in the week means T does not plan this trip: then the card has its own rating.
export function weatherFromT(plannerOn: boolean, planner: { run?: unknown; week?: { byDate?: { size: number } } | null } | null | undefined): boolean {
  return plannerOn && (planner == null || !!planner.run || !!planner.week?.byDate?.size);
}

// The long stay's best moment in words (round 10, R3-11: "All 6 say peaks hidden at 3:15 PM, best of your stay" read as
// if a hidden moment were good): "best of your stay" only when that moment is at least a Toss-up (40%), else it is only
// the stay's highest chance. out = the moment's chance, 0-100.
export const stayBestWords = (out: number | null | undefined) => (out != null && Math.round(out) >= 40 ? 'best of your stay' : "your stay's highest chance");
// The whole headline line for a long stay's best moment (round 11, run 12: a stop from 8:00 AM read "Weather at 8:00 AM:
// 32°F, 5 of 6 say peaks hidden at 12:00 PM, your stay's highest chance": a hidden sky called the highest chance, at a
// time other than the stop's, read as a contradiction). A good moment (40%+) keeps "<words> at 9:00 AM, best of your
// stay"; a moment that is still a long shot leads with the time and says it is the stay's best and still not good:
// "Even at 12:00 PM, your stay's best moment: 5 of 6 say peaks hidden". words = the sources' words at that moment.
export function staySkyLine(words: string, atLabel: string, out: number | null | undefined): string {
  if (out != null && Math.round(out) >= 40) return `${words ? words.charAt(0).toUpperCase() + words.slice(1) : 'No sky reading'} at ${atLabel}, best of your stay`;
  const w = words ? words.charAt(0).toLowerCase() + words.slice(1) : 'no sky reading';
  return `Even at ${atLabel}, your stay's best moment: ${w}`;
}

// Why T goes at a time outside the day's best window (S6 / R3-3, round 10, 1 Dec 2026: North of Kelly "T goes 7:30 AM ·
// 23% · Long shot · its best hour goes to Snake River Overlook": the shared best window 4:00-4:45 PM goes to Cunningham
// Cabin at 4:30 PM in T's plan, Snake River ends at 4:10 PM; and T moved the stop off 44% at Phil's 2:00 PM to 23%, which
// no best-window reason explains). Only from T's own plan:
//   - the best window goes to the T visit that holds MOST of it ("its best hour goes to <that stop>");
//   - when T's time is a clearly lower chance than Phil's own time, the best window is not the reason: the reason is what
//     holds Phil's time in T's plan ("your 2:00 PM goes to <that stop>"), else no reason is given (never a false one).
// visits: T's plan for the day, other places only; minutes are trip-local; tP / youP = the chances (0-1) at T's time / yours.
export type WhyVisit = { name: string | null | undefined; from: number | null; to: number | null };
export function tMoveWhy(o: {
  visits: WhyVisit[]; winFrom: number; winTo: number; youFrom: number | null; youTo: number | null; youLabel?: string | null;
  tP: number | null; youP: number | null;
}): string | null {
  const overlap = (v: WhyVisit, a: number, b: number) => (v.from == null || v.to == null ? 0 : Math.max(0, Math.min(v.to, b) - Math.max(v.from, a)));
  const most = (a: number, b: number) => {
    let best: WhyVisit | null = null, bo = 0;
    for (const v of o.visits) { const x = overlap(v, a, b); if (v.name && x > bo) { bo = x; best = v; } }
    return best;
  };
  const lower = o.tP != null && o.youP != null && Math.round(100 * o.tP) < Math.round(100 * o.youP) - 2;
  if (lower) {
    if (o.youFrom == null) return null;
    const holds = most(o.youFrom, Math.max(o.youTo ?? o.youFrom + 15, o.youFrom + 15));
    return holds?.name && o.youLabel ? `your ${o.youLabel} goes to ${holds.name}` : null;
  }
  const taken = most(o.winFrom, o.winTo);
  return taken?.name ? `its best hour goes to ${taken.name}` : "fits T's route that day";
}

// Total cloud that is mostly high cloud (above the peaks) with little low cloud: S2, round 10. All in percent.
export const cloudHigh = (total: number | null | undefined, low: number | null | undefined, high: number | null | undefined) =>
  total != null && low != null && high != null && total >= 60 && low < 60 && high >= 50 && high > low;
