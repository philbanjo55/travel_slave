// Stop-page helpers (walk-through fixes S8 / S12 / S21, 1 Dec 2026). Pure: tested by tools/sense_b/stop_note_test.ts.

import { clockOrder as dayClockOrder } from './dayOrder';

// The stop before this one on its day BY THE CLOCK, not by list order: after Accepts a day's list can be out of time
// order (Oxbow Bend at 10:59 AM read "From North of Kelly", a 4:45 PM stop). The order is the trip page's own
// (dayOrder.clockOrder, walk-through T1), so the stop page's "From" is always the row above it on the trip page.
export function clockMinutes(label: string | null | undefined): number | null {
  const m = String(label ?? '').replace(/^~\s*/, '').trim().match(/^(\d{1,2}):(\d{2})\s*([AaPp][Mm])?/);
  if (!m) return null;
  let h = Number(m[1]) % (m[3] ? 12 : 24);
  if (m[3] && m[3].toUpperCase() === 'PM') h += 12;
  return h * 60 + Number(m[2]);
}
export function clockOrder<T extends { time_label?: string | null }>(stops: T[]): T[] {
  return dayClockOrder(stops, clockMinutes);
}
export function previousByClock<T extends { id: string; time_label?: string | null }>(stops: T[], id: string): T | null {
  const order = clockOrder(stops);
  const i = order.findIndex(s => s.id === id);
  return i > 0 ? order[i - 1] : null;
}

// A stop's info note, shown without the old tag line at its start (walk-through S12 / S21). The first line of many
// notes was written in October as "[B] · MOVABLE · OVERCAST-PROOF · 28 min from inn · Parking (...): <link>": the
// rating in brackets is out of date (Shane Cabins is rated S now), MOVABLE / OVERCAST-PROOF were tags for the planner
// set up, and "28 min from inn" was measured from the old hotel. Those parts are left out; whatever else the line
// holds (parking, links, words) stays. The rest of the note is untouched, except plain words for two old labels:
// "GAP:" (few sources found) and "VANTAGE A" (the place to stand, spot A). The note in the database is not changed.
const TAG_PARTS = [
  /^\[(GOD|S|A|B|C|D|F)\]$/i,
  /^MOVABLE$/i,
  /^OVERCAST-PROOF$/i,
  /^~?\d+\s*min(utes)?\s+from\s+(the\s+)?(inn|hotel|motel)$/i,
];
export function cleanNote(info: string | null | undefined): string {
  const text = String(info ?? '');
  if (!text.trim()) return '';
  const lines = text.split('\n');
  const first = lines[0];
  const parts = first.split(/\s+·\s+/);
  const kept = parts.filter(p => !TAG_PARTS.some(re => re.test(p.trim())));
  if (kept.length !== parts.length) {
    const rest = kept.join(' · ').trim();
    if (rest) lines[0] = rest; else lines.shift();
  }
  return lines.join('\n')
    .replace(/\bGAP:\s*/g, 'Few sources: ')
    .replace(/\bVANTAGE ([A-Z])\b/g, 'Spot $1')
    .replace(/^\s+/, '');
}
