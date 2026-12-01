// How long a place on the Stops page takes (walk-through X8, 1 Dec 2026). The card showed its FIRST visit's
// length (Snake River Overlook "45 min" from Fri 27 Nov) while the day pages show the visit that is ahead (Tue
// 30 min, Thu 45 min). Now: the visits still ahead in trip time; one length when they agree, a range when they
// differ; when every visit is over, the last one's. Pure: tools/stops_page/stops_page_test.ts.
import { parseTimeLabel } from '../utils/sunEngine';
import { minutesToHoursMin } from '../utils/helpers';

export type PlaceVisit = { date: string | null; time_label?: string | null; minutes: number | null };
export type TripNow = { date: string; min: number };

const startOf = (v: PlaceVisit) => parseTimeLabel((v.time_label ?? '').replace(/^~\s*/, ''));
const order = (a: PlaceVisit, b: PlaceVisit) =>
  String(a.date ?? '').localeCompare(String(b.date ?? '')) || (startOf(a) ?? 0) - (startOf(b) ?? 0);

// A visit is ahead when its day is after today there, or it is today and has not ended yet.
export function visitAhead(v: PlaceVisit, now: TripNow | null): boolean {
  if (!now || !v.date) return true;
  if (v.date !== now.date) return v.date > now.date;
  const s = startOf(v);
  return s == null || s + (v.minutes ?? 0) > now.min;
}

export function placeLength(visits: PlaceVisit[], now: TripNow | null): { minutes: number | null; text: string | null; ahead: number } {
  const sorted = [...visits].sort(order);
  const ahead = sorted.filter(v => visitAhead(v, now));
  const pool = ahead.length ? ahead : sorted.slice(-1);
  const lens = pool.map(v => v.minutes).filter((m): m is number => m != null && m > 0);
  if (!lens.length) return { minutes: null, text: null, ahead: ahead.length };
  const lo = Math.min(...lens), hi = Math.max(...lens);
  if (lo === hi) return { minutes: pool[0].minutes ?? lo, text: minutesToHoursMin(lo), ahead: ahead.length };
  const range = hi < 60 ? `${lo}-${hi} min` : `${minutesToHoursMin(lo)} to ${minutesToHoursMin(hi)}`;
  return { minutes: pool[0].minutes ?? lo, text: `${pool.length} visits: ${range}`, ahead: ahead.length };
}
