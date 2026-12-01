// Stop-page helpers (walk-through fixes S8 / S12 / S21, 1 Dec 2026). Pure: tested by tools/sense_b/stop_note_test.ts.

// The stop before this one on its day BY THE CLOCK, not by list order: after Accepts a day's list can be out of time
// order (Oxbow Bend at 10:59 AM read "From North of Kelly", a 4:45 PM stop). Stops without a readable time keep their
// list place; when this stop has no time, the one before it in the list.
export function clockMinutes(label: string | null | undefined): number | null {
  const m = String(label ?? '').replace(/^~\s*/, '').trim().match(/^(\d{1,2}):(\d{2})\s*([AaPp][Mm])?/);
  if (!m) return null;
  let h = Number(m[1]) % (m[3] ? 12 : 24);
  if (m[3] && m[3].toUpperCase() === 'PM') h += 12;
  return h * 60 + Number(m[2]);
}
export function clockOrder<T extends { time_label?: string | null }>(stops: T[]): T[] {
  return stops.map((s, i) => ({ s, i, m: clockMinutes(s.time_label) }))
    .sort((a, b) => (a.m != null && b.m != null && a.m !== b.m ? a.m - b.m : a.i - b.i))
    .map(x => x.s);
}
export function previousByClock<T extends { id: string; time_label?: string | null }>(stops: T[], id: string): T | null {
  const i = stops.findIndex(s => s.id === id);
  if (i < 0) return null;
  const me = stops[i], at = clockMinutes(me.time_label);
  if (at == null) return i > 0 ? stops[i - 1] : null;
  let best: T | null = null, bestM = -1, bestI = -1;
  stops.forEach((s, k) => {
    if (s.id === id) return;
    const m = clockMinutes(s.time_label);
    if (m == null) return;
    const before = m < at || (m === at && k < i);
    if (before && (m > bestM || (m === bestM && k > bestI))) { best = s; bestM = m; bestI = k; }
  });
  return best;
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
