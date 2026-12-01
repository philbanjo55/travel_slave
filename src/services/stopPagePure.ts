// Pure helpers of the stop page (walk-through fixes, 1 Dec 2026): no React Native, no network, so they run in the
// tests under tools/sense_b (npx tsx tools/sense_b/stop_page_test.ts).
export type TSlot = { t: string; pct: number; good: number; of: number };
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
export function judgeStay<S>(slots: S[] | null | undefined, minuteOf: (s: S) => number | null, value: (s: S) => number,
                             from: number | null | undefined, minutes: number | null | undefined): StayRead<S> {
  if (from == null) return { long: false, from: null, to: null, best: null };
  const dur = Math.max(0, Number(minutes ?? 0));
  const long = dur >= LONG_STAY_MIN, to = from + dur;
  let best: { slot: S; min: number } | null = null, gap = 31;
  for (const s of slots ?? []) {
    const m = minuteOf(s);
    if (m == null) continue;
    if (long) { if (m >= from - 7 && m <= to && (!best || value(s) > value(best.slot))) best = { slot: s, min: m }; }
    else if (Math.abs(m - from) < gap) { gap = Math.abs(m - from); best = { slot: s, min: m }; }
  }
  return { long, from, to, best };
}

// The best slot inside a stay [from, to] (minutes of the day, trip time): "best around 8:00 AM, inside your stay"
// (walk-through S9: a 6:25-10:30 AM visit was judged by its first minute only).
export function bestInStay(slots: TSlot[] | null | undefined, minuteOf: (t: string) => number | null, from: number, to: number): { slot: TSlot; min: number } | null {
  let best: { slot: TSlot; min: number } | null = null;
  for (const s of slots ?? []) {
    const m = minuteOf(s.t);
    if (m == null || m < from - 7 || m > to) continue;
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
