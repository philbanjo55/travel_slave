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
export function overlapsOf(rows: { id?: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null }[],
                           minutesOf: (label?: string | null) => number | null): Map<number, string[]> {
  const out = new Map<number, string[]>();
  const span = rows.map(r => { const a = minutesOf(r.time_label); const d = Number(r.duration_minutes ?? 0); return a == null || !(d > 0) ? null : [a, a + d] as const; });
  for (let i = 0; i < rows.length; i++) for (let j = i + 1; j < rows.length; j++) {
    const a = span[i], b = span[j];
    if (!a || !b) continue;
    if (b[0] < a[1] && a[0] < b[1]) {
      out.set(i, [...(out.get(i) ?? []), rows[j].name ?? '']);
      out.set(j, [...(out.get(j) ?? []), rows[i].name ?? '']);
    }
  }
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

