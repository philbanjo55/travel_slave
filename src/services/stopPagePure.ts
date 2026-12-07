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
// Today's "best" only from what is still ahead (bug hunt 2, R4, 7 Dec 2026: at 11:28 AM the stop page said "7:15 AM -
// 7:45 AM · best of the day · 63%" and every TODAY card read 63% while the rest of the day was 26% or less). The daylight
// rule plus, when nowMin is given (today, in trip minutes), only slots not over yet (a 15-min slot counts until it ends).
// nowMin null (another day) = the daylight rule alone, as before.
export function aheadOk(ok: ((iso: string) => boolean) | null | undefined, nowMin: number | null | undefined,
                        minOf: (iso: string) => number | null): ((iso: string) => boolean) | null {
  if (nowMin == null) return ok ?? null;
  return (iso: string) => (!ok || ok(iso)) && ((minOf(iso) ?? -1) + 15 > nowMin);
}
// The highest chance among the slots the rule lets through (rounded as the cards show it); -1 when none.
export function bestPct(slots: { t: string; pct: number }[] | null | undefined, ok?: ((iso: string) => boolean) | null): number {
  let best = -1;
  for (const s of slots ?? []) if (!ok || ok(s.t)) best = Math.max(best, s.pct);
  return best;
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
// THE CARD'S NUMBERS: THE MIDDLE OF T'S OWN SOURCES (parity Q-01, Phil 2 Dec 2026)
// Walk-through S2 (1 Dec 2026) moved the card's numbers from ONE model (the pull's "primary", picked by a skill score)
// to the middle of the pull's ~10 forecasting centres. The parity check (2 Dec) found that still mixed sources: the
// temperature and wind were one model's (HRRR on the Teton rows), cloud / rain / gusts the middle of 10 centres that
// include models T never plans on (MET Norway, ECMWF AIFS, CMA, NBM), and the words and hourly strip T's own. Phil:
// "every number = middle value of T's own models for the trip". The stored pull already keeps every model's reading
// for the hour (raw.models), so every number on the card (and the day's weather line) is now the middle (median) of
// T's own sources there; the centres' middle stays only as the fallback for an old row without per-model readings.
// T's sources are the models T downloads for the trip's forecast cell (replay_setup / replay_live_queue: the same
// list per region): Wyoming ECMWF, GFS, ICON, GEM, UK Met Office, Meteo-France, JMA and HRRR (HRRR only reaches the
// next ~2 days, so it counts where the pull has it); the Faroes (north of 55 N) the same less HRRR, plus MET Norway
// and DMI. ECMWF's fresh 00 UTC run (T's "ecmwf_ifs" member) is the same centre as ecmwf_ifs025 here.
// ─────────────────────────────────────────
export const T_SOURCES_SOUTH = ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless', 'ukmo_seamless', 'meteofrance_seamless',
  'gem_seamless', 'jma_seamless', 'ncep_hrrr_conus'];
export const T_SOURCES_NORTH = ['ecmwf_ifs025', 'gfs_seamless', 'icon_seamless', 'ukmo_seamless', 'meteofrance_seamless',
  'gem_seamless', 'jma_seamless', 'metno_seamless', 'dmi_seamless'];
// T's sources for a place: the same latitude rule T's setup uses (replay_setup: a point north of 55 N is the Faroes list).
export function tSourcesAt(lat: number | null | undefined): string[] {
  return Number(lat) > 55 ? T_SOURCES_NORTH : T_SOURCES_SOUTH;
}
// The models T plans on that this stored reading has (raw.models), for the place the pull was made for.
function tReadings(row: unknown): any[] {
  const raw = (row as any)?.raw;
  const models = raw?.models;
  if (!models || typeof models !== 'object') return [];
  const lat = raw?.provenance?.source_lat ?? (row as any)?.lat ?? null;
  return tSourcesAt(lat).map(m => models[m]).filter(x => x && typeof x === 'object');
}
export function medianOf(xs: (number | null | undefined)[]): number | null {
  const v = xs.map(n).filter((x): x is number => x != null).sort((a, b) => a - b);
  if (!v.length) return null;
  const h = Math.floor(v.length / 2);
  return v.length % 2 ? v[h] : (v[h - 1] + v[h]) / 2;
}
// Wind direction across sources: the speed-weighted average direction (a median of compass bearings is meaningless).
function meanDir(rs: any[]): number | null {
  let x = 0, y = 0, k = 0;
  for (const r of rs) {
    const d = n(r?.wind_direction_deg), sp = n(r?.wind_speed_kmh);
    if (d == null) continue;
    const w = sp != null && sp > 0 ? sp : 0.1;
    x += w * Math.sin(d * Math.PI / 180); y += w * Math.cos(d * Math.PI / 180); k++;
  }
  if (!k || (x === 0 && y === 0)) return null;
  return Math.round((Math.atan2(x, y) * 180 / Math.PI + 360) % 360);
}

export type MiddleOfModels = {
  cloud: number | null;        // total cloud %, median across T's sources (else across centres)
  low: number | null;          // low cloud % (the layer that hides a summit)
  high: number | null;         // high cloud %
  rainChance: number | null;   // chance of rain or snow this hour, %
  rainMm: number | null;       // how much, mm in the hour
  gustKmh: number | null;
  tempC: number | null;        // temperature, feels-like, wind, direction, humidity, visibility, pressure: T's sources only
  feelsC: number | null;
  windKmh: number | null;
  windDeg: number | null;
  humidity: number | null;
  visibilityM: number | null;
  pressureHpa: number | null;
  centres: number | null;      // how many sources the cloud number is the middle of
  fromT: boolean;              // true = T's own sources; false = the older middle of the forecasting centres
};
export function middleOfModels(row: unknown): MiddleOfModels | null {
  if (!row) return null;
  const rs = tReadings(row);
  const withCloud = rs.filter(r => n(r.cloud_cover_pct) != null);
  if (withCloud.length >= 2) {
    const med = (k: string) => medianOf(rs.map(r => r?.[k]));
    return {
      cloud: med('cloud_cover_pct'), low: med('cloud_cover_low_pct'), high: med('cloud_cover_high_pct'),
      rainChance: med('precip_probability_pct'), rainMm: med('precip_mm'), gustKmh: med('wind_gusts_kmh'),
      tempC: med('temperature_c'), feelsC: med('apparent_temperature_c'), windKmh: med('wind_speed_kmh'), windDeg: meanDir(rs),
      humidity: med('relative_humidity_pct'), visibilityM: med('visibility_m'), pressureHpa: med('surface_pressure_hpa'),
      centres: withCloud.length, fromT: true,
    };
  }
  // An older row without per-model readings: the middle of the forecasting centres, as before.
  const cons: any = (row as any).display?.consensus ?? (row as any).raw?.consensus?.by_variable ?? null;
  if (!cons || typeof cons !== 'object') return null;
  const med = (k: string): number | null => n(cons?.[k]?.median);
  const out: MiddleOfModels = {
    cloud: med('cloud_cover'), low: med('cloud_cover_low'), high: null, rainChance: med('precipitation_probability'),
    rainMm: med('precipitation'), gustKmh: med('wind_gusts_10m'),
    tempC: null, feelsC: null, windKmh: null, windDeg: null, humidity: null, visibilityM: null, pressureHpa: null,
    centres: n(cons?.cloud_cover?.centres_reporting) ?? n(cons?.precipitation?.centres_reporting), fromT: false,
  };
  return out.cloud == null && out.rainChance == null && out.low == null ? null : out;
}
// ONE rain chance and ONE gust per stop reading (round 15, N7-2), now T's sources' middle (Q-01): the stop card and the
// day line both read these, else the row's own field.
export function rainChanceOf(row: unknown): number | null {
  const v = middleOfModels(row)?.rainChance ?? n((row as any)?.precip_probability_pct);
  return v == null ? null : v;
}
export function gustKmhOf(row: unknown): number | null {
  const v = middleOfModels(row)?.gustKmh ?? n((row as any)?.wind_gusts_kmh);
  return v == null ? null : v;
}
// ONE temperature and ONE wind per stop reading (parity Q-01 / Q-13): the trip page's stop card, the stop page's weather
// card and the day's weather line all read these (T's sources' middle, else the row's own one-model field).
export function tempCOf(row: unknown): number | null {
  const v = middleOfModels(row)?.tempC ?? n((row as any)?.temperature_c);
  return v == null ? null : v;
}
export function windKmhOf(row: unknown): number | null {
  const v = middleOfModels(row)?.windKmh ?? n((row as any)?.wind_speed_kmh);
  return v == null ? null : v;
}
export function windDegOf(row: unknown): number | null {
  const m = middleOfModels(row);
  const v = m?.fromT ? m.windDeg : n((row as any)?.wind_direction_deg);
  return v == null ? null : v;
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

// The chance of the row's OWN time read off the page's day curve (look-around #4 / #5, 5 Dec 2026: a row with no T visit
// within 20 min of its time read "No chance for this stop at this time." or the chance of another time of day, while the
// day's curve was loaded): one reading with judgeStay, the slot at the row's time (short stay) or the stay's best daylight
// moment (45 min or more). A stay read wholly in the dark says so instead (dark, no verdict). null = no slot to read.
export function rowChance<S>(slots: S[] | null | undefined, minuteOf: (s: S) => number | null, value: (s: S) => number,
                             from: number | null | undefined, minutes: number | null | undefined,
                             lit?: ((s: S) => boolean) | null): { p: number; dark: 'before sunrise' | 'after sunset' | null } | null {
  if (!slots?.length || from == null) return null;
  const darkWord = from < 12 * 60 ? 'before sunrise' as const : 'after sunset' as const;
  const stay = judgeStay(slots, minuteOf, value, from, minutes, lit);
  if (stay.best) {
    const inDark = !!lit && !lit(stay.best.slot);
    return { p: value(stay.best.slot) / 100, dark: inDark ? darkWord : null };
  }
  if (!stay.long) return null;
  // a long stay with no daylight slot in it: dark the whole stay (when the curve covers it at all)
  const near = judgeStay(slots, minuteOf, value, from, minutes, null).best;
  return near ? { p: value(near.slot) / 100, dark: darkWord } : null;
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
// Sweep 2 (#9, B-4): "Even at 7:45 AM, your stay's best moment: sources unsure about the peaks" read as a verdict with no
// number (the card hides the chance on a visit that is over): the line now carries the moment's chance,
// "Even at 7:45 AM, your stay's best: 27% · all 6 lean hidden".
export function staySkyLine(words: string, atLabel: string, out: number | null | undefined): string {
  if (out != null && Math.round(out) >= 40) return `${words ? words.charAt(0).toUpperCase() + words.slice(1) : 'No sky reading'} at ${atLabel}, best of your stay`;
  const w = words ? words.charAt(0).toLowerCase() + words.slice(1) : 'no sky reading';
  return out != null ? `Even at ${atLabel}, your stay's best: ${Math.round(out)}% · ${w}` : `Even at ${atLabel}, your stay's best moment: ${w}`;
}

// ---- Why T moved a stop, in true words only (round 12, fourth review, S6 / R3-3 / R4-1, 2 Dec 2026) -------------------
// Run 13: T moved North of Kelly from Wed 2:00 PM (38%) to Thu 1:45 PM (35%) and Shane Cabins from Wed 2:45 PM (38%) to
// Thu 8:15 AM (32%); nothing on the stop page said why, Details skipped some moves and read "Long shot, 32% there vs 38%
// here" as if that were the reason. T publishes no reason for these, so the app says only what T's own plan shows:
//   - the chances, compared plainly (chanceCmp: "lower there (35% vs 38% here)", never dressed up as a reason);
//   - what T's plan for the day does at your time (atYourTime: "at your 2:00 PM T waits at Teton Point Turnout for 3:45 PM",
//     "... T is at Snake River Overlook", "... T is driving to X"), or that the time is free on T's plan.
// route: T's plan for the day in trip minutes (arrive = when T gets there, from / to = the visit, drive = minutes before it).
export type RouteStop = { name: string | null | undefined; arrive?: number | null; from: number | null; to: number | null; drive?: number | null };
const hhmmLabel = (min: number) => { const h = Math.floor(min / 60) % 24, m = Math.round(min % 60); return `${h % 12 === 0 ? 12 : h % 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`; };
export function atYourTime(route: RouteStop[], youFrom: number | null | undefined, youTo: number | null | undefined, youLabel: string | null | undefined): string | null {
  if (youFrom == null || !youLabel) return null;
  const a = youFrom, b = Math.max(youTo ?? a + 15, a + 15);
  const ov = (x: number | null | undefined, y: number | null | undefined) => (x == null || y == null ? 0 : Math.max(0, Math.min(y, b) - Math.max(x, a)));
  let best: RouteStop | null = null, bo = 0, kind: 'at' | 'waits' | 'driving' = 'at';
  for (const v of route) {
    if (!v.name) continue;
    const stay = ov(v.from, v.to), wait = ov(v.arrive ?? v.from, v.from), there = Math.max(stay, 0) + wait;
    if (there > bo) { bo = there; best = v; kind = stay >= wait ? 'at' : 'waits'; }
  }
  if (!best) {
    for (const v of route) {
      const ar = v.arrive ?? v.from;
      const d = ar != null && v.drive ? ov(ar - v.drive, ar) : 0;
      if (v.name && d > bo) { bo = d; best = v; kind = 'driving'; }
    }
  }
  if (!best) return null;
  return kind === 'at' ? `at your ${youLabel} T is at ${best.name}`
    : kind === 'waits' ? `at your ${youLabel} T waits at ${best.name}${best.from != null ? ` for ${hhmmLabel(best.from)}` : ''}`
    : `at your ${youLabel} T is driving to ${best.name}`;
}
export const freeOnT = (youLabel: string) => `your ${youLabel} is free on T's plan`;
// ---- Round 13 (fifth review, S6 / R3-3 / R4-1 / N5-8, 2 Dec 2026) ------------------------------------------------------
// Wed Details read "North of Kelly → Thu 8:15 AM instead: lower there (19% vs 51% here); at your 2:00 PM T waits at Teton
// Point Turnout for 3:45 PM": true facts, but the second one argues AGAINST the move (T sits idle at your time), and
// "lower there" reads as if it were a reason. T publishes no reason for these moves (its Wed plan for 2 Dec waits 110 min
// at Teton Point while an S and an A stop that fit that gap go to Thu at lower chances: a planner question for Phil, not
// something the app can explain). So the app gives a reason only when T's plan shows one: another stop T is AT during your
// time (the time went to it: "your 2:00 PM goes to Teton Point Turnout"). A wait or a drive is no reason and is not said.
// A move to a lower chance says just that, plainly: "T moved it to a lower chance (19% there vs 51% here)".
export function takenBy(route: RouteStop[], youFrom: number | null | undefined, youTo: number | null | undefined, youLabel: string | null | undefined): string | null {
  if (youFrom == null || !youLabel) return null;
  const a = youFrom, b = Math.max(youTo ?? a + 15, a + 15);
  const ov = (x: number | null | undefined, y: number | null | undefined) => (x == null || y == null ? 0 : Math.max(0, Math.min(y, b) - Math.max(x, a)));
  let best: RouteStop | null = null, bo = 0;
  for (const v of route) {
    if (!v.name) continue;
    const stay = ov(v.from, v.to), wait = ov(v.arrive ?? v.from, v.from);
    // the time is T's visit there, not a wait for it
    if (stay > 0 && stay >= wait && stay > bo) { bo = stay; best = v; }
  }
  return best ? `your ${youLabel} goes to ${best.name}` : null;
}
export const LOWER_WORDS = 'T moved it to a lower chance';
// The two chances side by side, as the cards show them (whole percents). there = where T does it, here = your time.
// hereAt (round 14, N6-1): your visit's time, named when the place has two or more visits on your list that day
// ("26% there vs 56% at your 4:30 PM"), so every screen says which visit the move is compared with.
export function chanceCmp(there: number | null | undefined, here: number | null | undefined, hereAt?: string | null): string {
  const t = there == null ? null : Math.round(100 * there), h = here == null ? null : Math.round(100 * here);
  const hw = hereAt ? `at your ${hereAt}` : 'here';
  if (t == null) return h == null ? '' : `${h}% ${hw}`;
  if (h == null) return `${t}%`;
  if (t === h) return `same chance (${t}%)`;
  if (Math.abs(t - h) <= 2) return `about the same (${t}% there, ${h}% ${hw})`;
  return t > h ? `better there (${t}% vs ${h}% ${hw})` : `${LOWER_WORDS} (${t}% there vs ${h}% ${hw})`;
}

// Why T goes at a time outside the day's best window (S6 / R3-3, round 10, 1 Dec 2026: North of Kelly "T goes 7:30 AM ·
// 23% · Long shot · its best hour goes to Snake River Overlook": the shared best window 4:00-4:45 PM goes to Cunningham
// Cabin at 4:30 PM in T's plan, Snake River ends at 4:10 PM; and T moved the stop off 44% at Phil's 2:00 PM to 23%, which
// no best-window reason explains). Only from T's own plan:
//   - the best window goes to the T visit that holds MOST of it ("its best hour goes to <that stop>");
//   - when T's time is a clearly lower chance than Phil's own time, the best window is not the reason: the reason is what
//     holds Phil's time in T's plan ("your 2:00 PM goes to <that stop>"), else no reason is given (never a false one).
// visits: T's plan for the day, other places only; minutes are trip-local; tP / youP = the chances (0-1) at T's time / yours.
// Round 12: a lower chance says so plainly ("lower than at your 2:00 PM"), then what T's plan does at your time (atYourTime).
export type WhyVisit = RouteStop;
export function tMoveWhy(o: {
  visits: WhyVisit[]; winFrom: number | null; winTo: number | null; youFrom: number | null; youTo: number | null; youLabel?: string | null;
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
    if (o.youFrom == null || !o.youLabel) return null;
    // round 13: the lower chance plainly, and a reason only when T's plan is at another stop during your time
    const by = takenBy(o.visits, o.youFrom, o.youTo, o.youLabel);
    return `${LOWER_WORDS} (${Math.round(100 * o.youP!)}% at your ${o.youLabel})${by ? `; ${by}` : ''}`;
  }
  if (o.winFrom == null || o.winTo == null) return null;
  const taken = most(o.winFrom, o.winTo);
  return taken?.name ? `its best hour goes to ${taken.name}` : "fits T's route that day";
}

// Total cloud that is mostly high cloud (above the peaks) with little low cloud: S2, round 10. All in percent.
// Sweep 2 (#12, B-10): "low cloud 57% · mostly high cloud" on Jenny Lake: low cloud under 60 let a sky with more than half
// its low layer covered read as high cloud. Little low cloud now means under 30.
export const HIGH_CLOUD_LOW_MAX = 30;
export const cloudHigh = (total: number | null | undefined, low: number | null | undefined, high: number | null | undefined) =>
  total != null && low != null && high != null && total >= 60 && low < HIGH_CLOUD_LOW_MAX && high >= 50 && high > low;

// ---- Rows that run past sunset (round 12, R3-4 / T17 / R4-5, 2 Dec 2026) ---------------------------------------------
// Run 13: T's own Wed plan ran Snake River Overlook to 5:15 PM after the 4:47 PM sunset (and reached the motel 31 min
// late), "Use T's plan" offered it with no word, and Phil's own faded Cunningham Cabin 4:30-5:10 PM had no warning. One
// test for every row on both lists: the sun is up at the stop when the row starts and down when it ends. sunset = the
// minute the sun goes down there (found by halving the stay), for the words "sunset 4:47 PM".
// dark (round 15, R3-4): civil dusk there (the sun 6 deg down), T's own "done by dark" rule, so a line can say both.
export type DarkEnd = { name: string; end: number; sunset: number; dark?: number | null };
export const CIVIL_DUSK_GEO = -6;
export function civilDusk(after: number, lat: number, lng: number): number | null {
  let lo = after, hi = after + 2 * 3600_000;
  if (sunPosition(hi, lat, lng).geo >= CIVIL_DUSK_GEO) return null;
  if (sunPosition(lo, lat, lng).geo < CIVIL_DUSK_GEO) return lo;
  while (hi - lo > 30_000) { const m = (lo + hi) / 2; if (sunPosition(m, lat, lng).geo >= CIVIL_DUSK_GEO) lo = m; else hi = m; }
  return hi;
}
export function sunsetWithin(a: number, b: number, lat: number, lng: number): number | null {
  if (!(b > a) || sunPosition(a, lat, lng).geo < SUN_UP_GEO || sunPosition(b, lat, lng).geo >= SUN_UP_GEO) return null;
  let lo = a, hi = b;
  while (hi - lo > 30_000) { const m = (lo + hi) / 2; if (sunPosition(m, lat, lng).geo >= SUN_UP_GEO) lo = m; else hi = m; }
  return hi;
}
export function endsAfterDark(visits: { name: string; start: number; end: number; lat?: number | null; lng?: number | null }[]): DarkEnd[] {
  const out: DarkEnd[] = [];
  for (const v of visits) {
    const la = Number(v.lat), lo = Number(v.lng);
    if (v.lat == null || v.lng == null || !Number.isFinite(la) || !Number.isFinite(lo) || !Number.isFinite(v.start) || !Number.isFinite(v.end)) continue;
    const s = sunsetWithin(v.start, v.end, la, lo);
    if (s != null && sunPosition(v.end, la, lo).az > 180) out.push({ name: v.name, end: v.end, sunset: s, dark: civilDusk(s, la, lo) });
  }
  return out;
}

// Shots with the same name on one stop (round 12, R4-3: Moulton's ★ SHOT list read "barn from the north-east (your photo)"
// three times; they are three different shots, other stand pins and subjects, named alike in the data): the list numbers
// the repeats in its own order ("... (2)", "... (3)") so each chip can be told apart. Display only: the names are Phil's.
export function numberRepeats(names: string[]): string[] {
  const total = new Map<string, number>(), seen = new Map<string, number>();
  for (const n of names) total.set(n, (total.get(n) ?? 0) + 1);
  return names.map(n => {
    if ((total.get(n) ?? 0) < 2) return n;
    const k = (seen.get(n) ?? 0) + 1; seen.set(n, k);
    return k === 1 ? n : `${n} (${k})`;
  });
}

// ---- Which plan a plan check covers (round 13, fifth review N5-1, 2 Dec 2026) ----------------------------------------------
// Wed's Details read "This day's plan: week plan · forecast, made Tue 9:24 PM" and below it "Plan check · Tue 9:13 PM:
// Nothing found to change": Claude checked T's 8:45 PM evening plan (t_reviews.run_id), and the 9:24 PM week plan came
// after. The row now says which plan it checked: the plan on screen ('this'); an earlier plan with the very same stops and
// times ('same': the check covers it); or an older, different plan ('older': said, and not shown as covering this one).
export type CheckedPlan = { id: string | null; made: string | null; visits: { stop_id?: string | null; start?: string | null }[] | null };
export type CheckScope = 'this' | 'same' | 'older';
export function checkScope(checkRunId: string | null | undefined, checkDone: string | null | undefined, checked: CheckedPlan | null | undefined,
  shown: CheckedPlan | null | undefined): CheckScope {
  if (!shown?.id) return 'this';
  if (checkRunId && checkRunId === shown.id) return 'this';
  const key = (p: CheckedPlan | null | undefined) => (p?.visits ?? []).filter(v => v.start).map(v => `${v.stop_id}@${Date.parse(v.start!)}`).join('|');
  if (checked?.visits && shown.visits && key(checked) === key(shown)) return 'same';
  // no record of what was checked: a check done before the plan was made cannot cover it
  if (!checkRunId) return checkDone && shown.made && Date.parse(checkDone) < Date.parse(shown.made) ? 'older' : 'this';
  return 'older';
}

// ---- Sweep 2 (3-4 Dec 2026, stop pages) -------------------------------------------------------------------------------
// A trip date as Phil reads it: "Sat" / "Sat 28 Nov" (the date is the trip's own, so no time zone enters).
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const weekdayOf = (iso: string) => { const [y, m, d] = iso.split('-').map(Number); return WD[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]; };
export const dayMonthOf = (iso: string) => { const [, m, d] = iso.split('-').map(Number); return `${weekdayOf(iso)} ${d} ${MON[m - 1]}`; };

// Is a visit over? Its day is before today, or today and the trip's clock is past its end (its start when it has no length).
// Dates are the trip's own (YYYY-MM-DD), minutes the trip's clock.
export function visitOver(date: string | null | undefined, startMin: number | null | undefined, endMin: number | null | undefined,
                          today: string, nowMin: number): boolean {
  if (!date) return false;
  if (date < today) return true;
  const e = endMin ?? startMin;
  return date === today && e != null && nowMin > e;
}

// Phil's mark in words, the same set on every screen (sweep 2 #2 / #8; Phil 3 Dec: a past visit he never marked reads
// "Not marked"; a mark names the day it was made, as the day page's "Nailed Sat"). markOn = the date of the visit that
// earned the mark (dayOrder markedVisitDates), thisDate = the visit on screen.
//   pill: the short word beside the card's title; line: the line under "This visit is over" (or the settings summary);
//   tile: one word for a day tile of a day / visit that is over.
export type MarkStatus = 'nailed' | 'got' | null | undefined;
export function markWords(mark: MarkStatus, markOn: string | null | undefined, thisDate: string | null | undefined): { pill: string; line: string; tile: string } {
  if (mark !== 'nailed' && mark !== 'got') return { pill: 'Not marked', line: 'Not marked', tile: 'Not marked' };
  const nailed = mark === 'nailed';
  const tile = nailed ? 'Nailed' : 'Go back';
  if (!markOn) return { pill: nailed ? 'Nailed it' : 'Go back for better', line: `You marked it: ${nailed ? 'Nailed it' : 'Go back for better'}`, tile };
  if (thisDate && markOn === thisDate) return { pill: nailed ? 'Nailed it' : 'Go back for better', line: `You marked this visit: ${nailed ? 'Nailed it' : 'Go back for better'}`, tile };
  return nailed
    ? { pill: `Nailed ${weekdayOf(markOn)}`, line: `Nailed ${dayMonthOf(markOn)}`, tile }
    : { pill: `Go back (${weekdayOf(markOn)})`, line: `Go back for better (${dayMonthOf(markOn)})`, tile };
}

// The weather card's ages (sweep 2 #10, B-6: the foot said "stop weather 47m old" while its peaks words came from T's
// forecast, 8 h older). Each part says where it comes from and how old it is: the peaks words from T's sky (t_day_sky
// `made`), the temperature / cloud / wind numbers from the stop's own weather pull. now = Date.now().
export function ageWords(iso: string | null | undefined, now: number): string | null {
  const t = iso ? Date.parse(iso) : NaN;
  if (!Number.isFinite(t)) return null;
  const m = Math.max(0, Math.round((now - t) / 60000));
  if (m < 2) return 'just in';
  if (m < 60) return `${m} min old`;
  const h = Math.round(m / 60);
  return h < 48 ? `${h} h old` : `${Math.round(h / 24)} days old`;
}
// Sweep 2 review (N2): "T's forecast, 11 h old" here vs "T's forecast 7:36 PM" on Feeds (the newest download): the card's
// peaks come from the forecast the shown plan was made on, so it says that: "forecast T used".
export function weatherAgesLine(skyMade: string | null | undefined, pulled: string | null | undefined, now: number): string | null {
  const sky = ageWords(skyMade, now), wx = ageWords(pulled, now);
  if (sky && wx) return `Peaks: forecast T used, ${sky} · numbers: ${wx}`;
  if (wx) return `Numbers: ${wx}`;
  return sky ? `Peaks: forecast T used, ${sky}` : null;
}

// Sweep 2 (#14, B-13): a past visit's camera picture. The stop page of a visit that is over showed the camera's picture of
// today (live, "1 min ago") as if it were that day's sky. Now it asks the archive for each camera's picture at that
// visit's time and keeps one only when it was taken on the visit's own day (trip time); a camera with none keeps today's
// picture, labelled with its own day.
export type FrameLike = { camera: { code: string }; frame: { taken_at?: string | null; captured_at: string; url?: string | null } | null };
const dayIn = (ms: number, tz: string | null | undefined) => {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: tz || undefined }).format(new Date(ms)); } catch { return null; }
};
const shotMs = (f: FrameLike['frame']) => f ? Date.parse(f.taken_at ?? f.captured_at) : NaN;
// lists = the archive's answers (one per time asked); per camera the picture on dayDate nearest midMs, in camera order of
// the first list
export function visitDayFrames<T extends FrameLike>(lists: T[][], dayDate: string, tz: string | null | undefined, midMs: number): T[] {
  const best = new Map<string, T>();
  const order: string[] = [];
  for (const list of lists) for (const c of list) {
    if (!order.includes(c.camera.code)) order.push(c.camera.code);
    const t = shotMs(c.frame);
    if (!c.frame?.url || !Number.isFinite(t) || dayIn(t, tz) !== dayDate) continue;
    const had = best.get(c.camera.code);
    if (!had || Math.abs(t - midMs) < Math.abs(shotMs(had.frame) - midMs)) best.set(c.camera.code, c);
  }
  return order.filter(k => best.has(k)).map(k => best.get(k)!);
}
// The picture's own day and time where the trip is: "Today 4:35 PM", "Tue 1 Dec 10:45 AM".
export function pictureDayClock(iso: string | null | undefined, tz: string | null | undefined, now: number): string | null {
  const t = iso ? Date.parse(iso) : NaN;
  if (!Number.isFinite(t)) return null;
  try {
    const o = { timeZone: tz || undefined } as const;
    const hm = new Intl.DateTimeFormat('en-US', { ...o, hour: 'numeric', minute: '2-digit', hour12: true }).format(new Date(t)).replace(/[  ]/g, ' ');
    const d = dayIn(t, tz);
    if (d === dayIn(now, tz)) return `Today ${hm}`;
    if (d === dayIn(now - 86400000, tz)) return `Yesterday ${hm}`;
    return d ? `${dayMonthOf(d)} ${hm}` : hm;
  } catch { return null; }
}

// Sweep 2 (#7, B-16): a stay that starts in daylight and runs past sunset says so on its stop page, as its trip-page card
// does ("Ends after sunset"), with the sunset time; a visit that is over says it in the past. start / end in ms, clockOf
// writes a time where the trip is.
export function lateEndLine(start: number | null, end: number | null, lat: number | null | undefined, lng: number | null | undefined,
  over: boolean, clockOf: (ms: number) => string): string | null {
  if (start == null || end == null) return null;
  const d = endsAfterDark([{ name: '', start, end, lat, lng }])[0];
  return d ? `${over ? 'Ended' : 'Ends'} after sunset (${clockOf(d.sunset)})` : null;
}

// Sweep 2 (#7, B-16): the route's own time and the stop's length were two numbers with no label ("~4 h" in the head,
// "6h 30m at this stop" in the foot). One line names both: "Ski ~4 h of a 6h 30m stop".
export function trailTimeLine(word: string, routeTime: string, stayText: string | null | undefined): string {
  return stayText ? `${word} ${routeTime} of a ${stayText} stop` : `${word} ${routeTime}`;
}
