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
  overlapIdx(rows, minutesOf).forEach((js, i) => out.set(i, js.map(j => rows[j].name ?? '')));
  return out;
}
// The same, as row indexes (index -> the indexes it overlaps).
function overlapIdx(rows: { name?: string | null; time_label?: string | null; duration_minutes?: number | null }[],
                    minutesOf: (label?: string | null) => number | null): Map<number, number[]> {
  const out = new Map<number, number[]>();
  const span = rows.map(r => { const a = minutesOf(r.time_label); const d = Number(r.duration_minutes ?? 0); return a == null || !(d > 0) ? null : [a, a + d] as const; });
  for (let i = 0; i < rows.length; i++) for (let j = i + 1; j < rows.length; j++) {
    const a = span[i], b = span[j];
    if (!a || !b || samePlaceName(rows[i].name, rows[j].name)) continue;
    if (b[0] < a[1] && a[0] < b[1]) {
      out.set(i, [...(out.get(i) ?? []), j]);
      out.set(j, [...(out.get(j) ?? []), i]);
    }
  }
  return out;
}

// Overlaps on the merged timeline (round 5, then round 8, 1 Dec 2026). The trip page shows Phil's list with T's changes
// drawn in: rows on both lists ('same'), rows at T's new time ('moved', green), T's added rows ('added', green) and rows
// T leaves out ('skipped', faded). A card shows the overlap of the times IT SHOWS, only against rows still shown on its
// own list, and never names a faded row:
//   - a green or plain row ('same' / 'moved' / 'added') is checked against the other green or plain rows, at the times
//     on screen (round 8, NEW-1: the marks used Phil's own times while the cards showed T's green times: Wed's T Moulton
//     8:15 AM-12:20 PM "Overlaps Oxbow Bend, Cunningham Cabin", both faded; Thu's Willow Flats 9:45-10:05 AM "Overlaps
//     Teton Point Turnout" shown 10:45-11:05 AM);
//   - a faded row ('skipped', Phil's own, kept if he does not accept) is checked against the rows of Phil's list that
//     show his own time ('same' and other faded rows). It may name a plain row; nothing names it.
// Without kinds every row is Phil's (plain overlapsOf).
export type RowKind = { kind: 'same' | 'moved' | 'added' | 'skipped'; mineTime?: string | null } | null | undefined;
// The rows of the list on screen (T's day as shown: plain, moved and added rows, not the faded ones), as indexes in row
// order. Without kinds every row is on it. The one rule for overlap marks (overlapsByList) and drive lines (drivePrev).
export function shownList(n: number, kinds: RowKind[] | null | undefined): number[] {
  const all = Array.from({ length: n }, (_, i) => i);
  return kinds ? all.filter(i => (kinds[i]?.kind ?? 'same') !== 'skipped') : all;
}

// The row a drive line measures from (round 9): the row before it on the same shown list, skipping faded rows; a faded
// row (T leaves it out) has no drive line, and no drive line measures to or from one (Wed 2 Dec on Teton Live read
// "22 min drive, but the stops overlap by 3h 40m" from T's Moulton barns 8:15 AM-12:20 PM to the faded Cunningham Cabin
// 8:40 AM, and "38 min drive ... 55 min" from a faded North of Kelly). -1 = no drive line for row i.
export function drivePrev(n: number, kinds: RowKind[] | null | undefined): number[] {
  const out = Array.from({ length: n }, () => -1);
  const shown = shownList(n, kinds);
  for (let k = 1; k < shown.length; k++) out[shown[k]] = shown[k - 1];
  return out;
}

export type ListRow = { id?: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null };
export function overlapsByList(rows: ListRow[], kinds: RowKind[] | null,
                               minutesOf: (label?: string | null) => number | null): Map<number, string[]> {
  if (!kinds) return overlapsOf(rows, minutesOf);
  const out = new Map<number, string[]>();
  const kindOf = (i: number) => kinds[i]?.kind ?? 'same';
  const put = (k: number, names: string[]) => {
    const had = out.get(k) ?? [];
    const add = names.filter(n => !had.includes(n));
    if (add.length) out.set(k, [...had, ...add]);
  };
  // the shown list: every row that is not faded, at its shown time
  const shown = shownList(rows.length, kinds);
  overlapsOf(shown.map(i => rows[i]), minutesOf).forEach((names, j) => put(shown[j], names));
  // a faded row against Phil's own list at his own times: plain and faded rows, and the rows T moved at the time Phil
  // had them (round 10, R3-9: Wed's own list held Oxbow 7:10-8:25 AM, Moulton 8:00 AM-12:05 PM and Cunningham 8:40-9:20 AM,
  // and the faded Oxbow / Cunningham said nothing because Moulton showed at T's 8:15 AM); only the faded row is marked
  const mine = rows.map((_, i) => i).filter(i => kindOf(i) === 'same' || kindOf(i) === 'skipped' || (kindOf(i) === 'moved' && !!kinds[i]?.mineTime));
  const asMine = (i: number) => (kindOf(i) === 'moved' ? { ...rows[i], time_label: kinds[i]!.mineTime } : rows[i]);
  // round 14 (N6-8: Thu's faded Snake River 7:05 AM "On your list it overlaps Oxbow Bend" while Oxbow showed at T's
  // 12:45 PM): a row the page draws at T's time is named with the time it has on your list ("Oxbow Bend at 7:30 AM")
  // round 15 (run 19: Thu held Snake River twice, your 7:05 AM faded "-> Wed" and your 9:45 AM drawn at T's 10:45 AM, and the
  // faded Oxbow said "overlaps Snake River Overlook" with no time): a place on the day more than once is always named
  // with the time it has on your list
  const twice = (i: number) => rows.filter(r => (r?.name ?? '') === (rows[i]?.name ?? '')).length > 1;
  const nameAt = (i: number) => (kindOf(i) === 'moved' && kinds[i]?.mineTime ? `${shortStop(rows[i].name)} at ${kinds[i]!.mineTime}`
    : twice(i) && rows[i]?.time_label ? `${shortStop(rows[i].name)} at ${rows[i].time_label}` : rows[i].name ?? '');
  overlapIdx(mine.map(asMine), minutesOf).forEach((js, j) => { if (kindOf(mine[j]) === 'skipped') put(mine[j], js.map(k => nameAt(mine[k]))); });
  return out;
}

// The drive minutes to show between two rows next to each other in clock order (T15, 1 Dec 2026): the stop's stored
// drive is the leg from the stop before it in the STORED order, so it is shown only when that is the row above it on
// screen (else it was "18 min" between 3:03 PM and 3:08 PM, or "21 min" between 8:35 AM and 12:10 PM); the trip's
// drive matrix (RPC t_day_drives) gives the real leg when the app has it. gap = minutes between the earlier row's end
// and this row's start (null when either has no time).
// matrixOnly (parity Q-05, Phil 2 Dec 2026; the new look): only T's own drive matrix (or its copy saved on the phone),
// never the stop's stored leg (it read 4 min where T's matrix says 22): no minutes until the matrix is there.
// overlap (only when gap < 0; sweep 2, N8-2 / A-3): how long the two stays really share, min(end A, end B) - start B. Sun's
// Snake River Overlook 7:45-8:15 AM inside Jenny Lake 7:00 AM-1:30 PM overlaps by 30 min, not "5h 45m" (end A - start B).
// 0 = this row has no length (a Sleep stop): it simply starts before the row above ends.
export function driveBetween(prev: any, row: any, storedPrev: any, matrix: Map<string, number> | null | undefined,
                             minutesOf: (label?: string | null) => number | null, matrixOnly = false): { min: number | null; gap: number | null; overlap?: number } {
  if (!prev || !row) return { min: null, gap: null };
  const m = matrix?.get(`${prev.id}>${row.id}`);
  const min = m != null ? m : !matrixOnly && storedPrev && storedPrev.id === prev.id ? (row.drive_override_minutes ?? null) : null;
  const a = minutesOf(prev.time_label), b = minutesOf(row.time_label);
  const gap = a == null || b == null ? null : b - (a + Number(prev.duration_minutes ?? 0));
  if (gap == null || gap >= 0 || a == null || b == null) return { min, gap };
  const endA = a + Number(prev.duration_minutes ?? 0), dB = Number(row.duration_minutes ?? 0);
  const endB = b + (dB > 0 ? dB : 0);
  return { min, gap, overlap: Math.max(0, Math.min(endA, endB) - Math.max(a, b)) };
}


// The drive line under a row (round 10, T15 / R3-4: Mon "19 min drive, 5 min between stops", T's own Wed "41 min drive,
// 5 min between stops" into the 5:15 PM Sleep stop: the minutes between the stops beside a longer drive read as if both
// held). A drive that fits says only the drive; one longer than the gap says how late it gets there; rows that overlap say
// the overlap. min = drive minutes, gap = minutes from the end of the row above to the start of this one (null = unknown).
const hm = (m: number) => (m < 60 ? `${m} min` : m % 60 ? `${Math.floor(m / 60)}h ${m % 60}m` : `${Math.floor(m / 60)}h`);
// overlap = driveBetween's real shared time (sweep 2, N8-2); not given = -gap (old callers). A row with no length that
// starts inside the row above (overlap 0) arrives late: the drive starts when the row above ends.
export function driveWords(min: number, gap: number | null | undefined, overlap?: number | null): { text: string; late: boolean } {
  if (gap == null || min <= gap + 2) return { text: hm(min), late: false };
  const ov = gap < 0 ? (overlap ?? -gap) : 0;
  if (gap < 0 && ov > 0) return { text: `${hm(min)} drive, but the stops overlap by ${hm(ov)}`, late: true };
  return { text: `${hm(min)} drive, arrives ${hm(min - gap)} late`, late: true };
}

// Which visit a mark belongs to (round 10, T11: "NAILED ✓" showed on Glacier View's Fri 1:05 PM and Sat 4:45 PM visits
// alike, and on Blacktail Ponds' Sat and Sun). A mark follows the place to every visit (one shot status per place); the
// visit that earned it is the latest visit of the place on or before the day Phil marked it (trip time), else the first.
// Returns stop id -> that visit's date, for every entry of a marked place.
// tVisits (7 Dec 2026, F5): T's visits by place name and date count as visits too (a Monday shot at Glacier View, a place
// T added to Monday from Thursday, read "Nailed Sun": Sunday was the last row of yours on or before the mark).
export function markedVisitDates(marks: { stop_id: string; shot_status?: string | null; shot_at?: string | null }[],
  days: { date?: string | null; stops?: { id: string; name?: string | null }[] }[], tz?: string | null,
  tVisits: { name?: string | null; date?: string | null; start?: string | null }[] = []): Map<string, string> {
  const out = new Map<string, string>();
  const nameOf = new Map<string, string>(), datesOf = new Map<string, string[]>(), idsOf = new Map<string, string[]>();
  for (const d of days ?? []) for (const st of d?.stops ?? []) {
    const k = String(st.name ?? '').trim().toLowerCase();
    if (!k || !d.date) continue;
    nameOf.set(st.id, k);
    datesOf.set(k, [...(datesOf.get(k) ?? []), d.date]);
    idsOf.set(k, [...(idsOf.get(k) ?? []), st.id]);
  }
  // T's visits that had begun by the mark (a Monday visit later than a Monday-morning mark of Sunday's shot does not count)
  const tOf = new Map<string, { date: string; start: number | null }[]>();
  for (const v of tVisits ?? []) {
    const k = String(v.name ?? '').trim().toLowerCase();
    if (k && v.date) tOf.set(k, [...(tOf.get(k) ?? []), { date: v.date, start: v.start ? Date.parse(v.start) : null }]);
  }
  const dateIn = (iso: string) => {
    try { return new Intl.DateTimeFormat('en-CA', { timeZone: tz || undefined, year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(iso)); }
    catch { return iso.slice(0, 10); }
  };
  for (const m of marks ?? []) {
    if (!m?.shot_status || !m.shot_at) continue;
    const k = nameOf.get(m.stop_id);
    if (!k || out.has(m.stop_id)) continue;
    const on = dateIn(m.shot_at);
    const atMs = Date.parse(m.shot_at);
    const tDates = (tOf.get(k) ?? []).filter(v => v.start == null || !Number.isFinite(atMs) || v.start <= atMs).map(v => v.date);
    const ds = [...new Set([...(datesOf.get(k) ?? []), ...tDates])].sort();
    const pick = ds.filter(x => x <= on).pop() ?? ds[0];
    if (pick) for (const id of idsOf.get(k) ?? []) out.set(id, pick);
  }
  return out;
}
