// A stop's name, short: "Shane Cabins + Gros Ventre River" -> "Shane Cabins", "Teton Park Road (Signal Mountain end)" ->
// "Teton Park Road", "T.A. Moulton Barn, John Moulton Barn + Pink House" -> "T.A. Moulton Barn".
export const shortStop = (n: string | null | undefined) =>
  String(n ?? '').split(/\s+[—–-]\s+|\s+\+\s+|,\s+|–/)[0].replace(/\s*\(.*\)\s*$/, '').trim();

// A trip day's rows as they happen (pure: no React, no network). Used by the trip page (tripClock re-exports them);
// the stop page can use clockOrder to name the stop before / after by the clock (S8).

// A day's rows in clock order (App walk-through T1, 1 Dec 2026): each row by its own time; a row with no time (a hotel
// departure, a sleep stop) goes after every row stored before it, so a first row with no time stays first and a
// last one stays last. Equal times keep the stored order.
export function clockOrder<T extends { time_label?: string | null }>(rows: T[], minutesOf: (label?: string | null) => number | null): T[] {
  let top = -1;
  const keyed = rows.map((r, i) => {
    const m = minutesOf(r.time_label);
    const k = m ?? top + 0.01;
    top = Math.max(top, k);
    return { r, i, k };
  });
  return keyed.sort((a, b) => a.k - b.k || a.i - b.i).map(x => x.r);
}

// Which rows of a day (in clock order) overlap another row: a row that starts before an earlier one ends. Only rows
// with a time; a row with no length (a departure, a sleep stop) overlaps nothing. index -> the names it overlaps.
// Two rows of the same place are one stay, never a clash with each other (emulator run 7, 1 Dec 2026: Sat's Snake River
// Overlook 7:15 AM read "Overlaps Snake River Overlook": the day held a second entry of the place, 7:05 AM for 100 min,
// left by an Accept). A row of another place inside either one still overlaps it.
const samePlaceName = (a: string | null | undefined, b: string | null | undefined) =>
  !!a && !!b && a.trim().toLowerCase() === b.trim().toLowerCase();
export function overlapsOf(rows: { id?: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null }[],
                           minutesOf: (label?: string | null) => number | null): Map<number, string[]> {
  const out = new Map<number, string[]>();
  const span = rows.map(r => { const a = minutesOf(r.time_label); const d = Number(r.duration_minutes ?? 0); return a == null || !(d > 0) ? null : [a, a + d] as const; });
  for (let i = 0; i < rows.length; i++) for (let j = i + 1; j < rows.length; j++) {
    const a = span[i], b = span[j];
    if (!a || !b || samePlaceName(rows[i].name, rows[j].name)) continue;
    if (b[0] < a[1] && a[0] < b[1]) {
      out.set(i, [...(out.get(i) ?? []), rows[j].name ?? '']);
      out.set(j, [...(out.get(j) ?? []), rows[i].name ?? '']);
    }
  }
  return out;
}

// Overlaps on the merged timeline (round 5, 1 Dec 2026): the trip page shows Phil's list with T's changes drawn in, so
// two lists share one screen. An overlap is only marked between two rows of the SAME list: Phil's own rows with each
// other (faded or not, at his own times: T1), or T's kept / moved / added rows with each other (at T's times). Never
// between a T row and a row T moves away or leaves out (the reviewer saw T's Moulton 7:00-11:05 "Overlaps Oxbow Bend,
// Cunningham Cabin", both faded). kind: 'same' (on both lists), 'moved' (T's time on the row, Phil's time in mineTime),
// 'added' (T's list only), 'skipped' (Phil's list only). Without kinds every row is Phil's (plain overlapsOf).
export type ListRow = { id?: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null };
export function overlapsByList(rows: ListRow[], kinds: ({ kind: 'same' | 'moved' | 'added' | 'skipped'; mineTime?: string | null } | null | undefined)[] | null,
                               minutesOf: (label?: string | null) => number | null): Map<number, string[]> {
  if (!kinds) return overlapsOf(rows, minutesOf);
  const out = new Map<number, string[]>();
  const add = (idx: number[], list: ListRow[]) => {
    overlapsOf(list, minutesOf).forEach((names, i) => {
      const k = idx[i], had = out.get(k) ?? [];
      out.set(k, [...had, ...names.filter(n => !had.includes(n))]);
    });
  };
  const mine: number[] = [], t: number[] = [];
  rows.forEach((_, i) => { const k = kinds[i]?.kind ?? 'same'; if (k !== 'added') mine.push(i); if (k !== 'skipped') t.push(i); });
  add(mine, mine.map(i => (kinds[i]?.kind === 'moved' ? { ...rows[i], time_label: kinds[i]?.mineTime ?? rows[i].time_label } : rows[i])));
  add(t, t.map(i => rows[i]));
  return out;
}

// The drive minutes to show between two rows next to each other in clock order (T15, 1 Dec 2026): the stop's stored
// drive is the leg from the stop before it in the STORED order, so it is shown only when that is the row above it on
// screen (else it was "18 min" between 3:03 PM and 3:08 PM, or "21 min" between 8:35 AM and 12:10 PM); the trip's
// drive matrix (RPC t_day_drives) gives the real leg when the app has it. gap = minutes between the earlier row's end
// and this row's start (null when either has no time).
export function driveBetween(prev: any, row: any, storedPrev: any, matrix: Map<string, number> | null | undefined,
                             minutesOf: (label?: string | null) => number | null): { min: number | null; gap: number | null } {
  if (!prev || !row) return { min: null, gap: null };
  const m = matrix?.get(`${prev.id}>${row.id}`);
  const min = m != null ? m : storedPrev && storedPrev.id === prev.id ? (row.drive_override_minutes ?? null) : null;
  const a = minutesOf(prev.time_label), b = minutesOf(row.time_label);
  const gap = a == null || b == null ? null : b - (a + Number(prev.duration_minutes ?? 0));
  return { min, gap };
}

