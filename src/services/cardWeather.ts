// The weather a card shows is for the time the card shows (round 10, R3-1, 1 Dec 2026: Wed's North of Kelly card at T's
// 7:30 AM read "39°F", its stored reading for Phil's 2:00 PM, beside the sources' words for 7:30 AM). A stop's stored
// weather row is for its own time on Phil's list; when T moves the stop, the card's time and the row's time part. Then
// the card borrows the day's row taken nearest the card's time from a stop close by (same valley), and shows no
// temperature when there is none. Pure (no React): tools/day_number/round10_test.ts runs it in node.

export type WxRowLike = { stop_id: string; forecast_valid_for: string | null; temperature_c: number | null };
export type Pos = { lat: number; lng: number } | null | undefined;

export const WX_NEAR_MIN = 50;      // a stored reading stands for times up to this far from its own hour
export const WX_NEAR_KM = 20;       // a reading borrowed from another stop: at most this far away

const kmBetween = (a: { lat: number; lng: number }, b: { lat: number; lng: number }) => {
  const r = Math.PI / 180, dLat = (b.lat - a.lat) * r, dLng = (b.lng - a.lng) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLng / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)));
};

// A trip-local clock time on a date as an instant (DST-safe).
export function tripMs(date: string | null | undefined, minutes: number | null | undefined, tz: string | null | undefined): number | null {
  if (!date || minutes == null || !tz) return null;
  try {
    const [y, m, d] = date.split('-').map(Number);
    const guess = Date.UTC(y, m - 1, d, Math.floor(minutes / 60), minutes % 60);
    const parts = new Intl.DateTimeFormat('en-US', { timeZone: tz, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
      .formatToParts(new Date(guess)).reduce((o: any, x) => (o[x.type] = x.value, o), {});
    const shown = Date.UTC(+parts.year, +parts.month - 1, +parts.day, +parts.hour % 24, +parts.minute);
    return guess - (shown - guess);
  } catch { return null; }
}

// When a mark tapped on a row was earned (bug hunt 2 follow-up, R2's class): a row of a day already over (date before
// today, both the trip's own dates) is dated by its visit's start, so the mark lands on that day's visit, not on a later
// visit of the place; today's or a later row (or no time) = null, the server dates it when it arrives.
export function pastVisitAt(date: string | null | undefined, minutes: number | null | undefined, tz: string | null | undefined,
                            today: string | null | undefined): string | null {
  if (!date || !today || date >= today) return null;
  const ms = tripMs(date, minutes, tz);
  return ms != null ? new Date(ms).toISOString() : null;
}

// own = the stop's own row; rows = every stop's row of the day; atMs = the card's shown time; pos = where a stop is.
export function weatherAt<T extends WxRowLike>(own: T | null | undefined, rows: T[] | null | undefined, atMs: number | null,
  pos?: (stopId: string) => Pos, ownId?: string): T | null {
  const when = (r: T) => (r.forecast_valid_for ? Date.parse(r.forecast_valid_for.replace(' ', 'T').replace(/\+00$/, 'Z')) : NaN);
  if (atMs == null) return own ?? null;
  const near = (r: T) => { const t = when(r); return Number.isFinite(t) && Math.abs(t - atMs) <= WX_NEAR_MIN * 60_000; };
  // a row with no time of its own (old rows) keeps the old behaviour
  if (own && (!own.forecast_valid_for || near(own))) return own;
  const here = pos?.(ownId ?? own?.stop_id ?? '');
  let best: T | null = null, bestGap = Infinity;
  for (const r of rows ?? []) {
    if (!r || r === own || r.temperature_c == null || !near(r)) continue;
    const there = pos?.(r.stop_id);
    if (!here || !there || kmBetween(here, there) > WX_NEAR_KM) continue;   // not known to be close by: not borrowed
    const gap = Math.abs(when(r) - atMs);
    if (gap < bestGap) { best = r; bestGap = gap; }
  }
  return best;
}

// Round 15 (N7-8: Thu's Shane Cabins card at T's 11:45 AM had no temperature while its neighbours had one, and nothing said
// why): stop weather is pulled for your own stops at your own times, so a time T brings in far from all of them has no
// reading. The card says so in a few words instead of leaving a gap: "no temperature for 11:45 AM". Only when the day has
// stop weather at all (a day with none shows nothing, as before).
export function noTempText<T extends WxRowLike>(shown: T | null | undefined, rows: T[] | null | undefined, label: string | null | undefined): string | null {
  if (shown && shown.temperature_c != null) return null;
  if (!label || !(rows ?? []).some(r => r && r.temperature_c != null)) return null;
  return `no temperature for ${label}`;
}
