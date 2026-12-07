// Which row of your list a stop page opens for a visit of a place on a date (7 Dec 2026, one rule for every screen that
// opens a stop page for one of T's visits: the trip page's dashed and moved cards, the Stops page, the old Planner's Plans
// tab, the "Wanted, not today" rows and set-aside cards). Phil's report: Monday's dashed Glacier View card opened Sunday's
// 7:45 AM row ("This visit is over", Sunday's chart). Pure: no app imports, so tools/day_number/open_visit_test.ts runs it.
//
// Rule, for a place (a stop id + its name: every row of the same name is the same place, as stop_place_key) on `at.date`
// at `at.time`:
//  1. your row of the place ON that date (prefer the given row, else the one nearest T's time);
//  2. a "Wanted, not today" stop given as `prefer` (no day): that stop, on no day;
//  3. else the given row when it is not over, else your nearest row not yet over (today's counts until its stay ends);
//  4. else no row ahead: the place on no day (its last row's stop, or a set-aside entry), the page shown for `at.date`.
// With no date (a Stops page card with no best day): your next row not yet over, else the last row as before.
// Steps 1-4 pass viewDate (+ tTime): the stop page then shows that day, never the row's own past day.

export type OpenVisit = { stopId: string; dayId: string | null; viewDate?: string; tTime?: string };
type Row = { id: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null };
type Day = { id: string; date?: string | null; stops?: Row[] | null };

const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
const mins = (label: string | null | undefined): number | null => {
  const m = (label ?? '').replace(/^~\s*/, '').match(/^(\d+):(\d+)\s*(AM|PM)$/i);
  return m ? (parseInt(m[1], 10) % 12 + (m[3].toUpperCase() === 'PM' ? 12 : 0)) * 60 + parseInt(m[2], 10) : null;
};
const dayMs = (d: string) => Date.parse(`${d}T12:00:00Z`);

// now = the trip's own date and minutes (trip time zone); null = nothing counts as over.
export function rowOver(date: string | null | undefined, row: Row, now: { date: string; min: number } | null): boolean {
  if (!now || !date) return false;
  if (date < now.date) return true;
  if (date > now.date) return false;
  const m = mins(row.time_label);
  return m != null && m + Math.max(0, Number(row.duration_minutes ?? 0)) <= now.min;
}

export function openVisit(place: { stopId: string; name?: string | null }, at: { date?: string | null; time?: string | null } | null,
                          days: Day[], now: { date: string; min: number } | null, aside: Row[] = [], prefer?: string | null): OpenVisit | null {
  const k = key(place.name);
  const same = (s: Row) => s.id === place.stopId || (!!prefer && s.id === prefer) || (!!k && key(s.name) === k);
  const rows: { day: Day; s: Row }[] = [];
  for (const d of days ?? []) for (const s of d?.stops ?? []) if (s?.id && same(s)) rows.push({ day: d, s });
  const date = at?.date ?? null;
  const time = at?.time ?? null;
  const view = (o: OpenVisit): OpenVisit => ({ ...o, ...(date ? { viewDate: date } : {}), ...(date && time ? { tTime: time } : {}) });
  const want = mins(time);
  const near = (r: { s: Row }) => { const m = mins(r.s.time_label); return want == null || m == null ? 0 : Math.abs(m - want); };
  // 1. a row of the place on the date shown
  if (date) {
    const on = rows.filter(r => r.day.date === date);
    if (on.length) {
      const pick = on.find(r => r.s.id === prefer) ?? on.reduce((a, b) => (near(b) < near(a) ? b : a));
      return view({ stopId: pick.s.id, dayId: pick.day.id });
    }
  }
  // 2. a "Wanted, not today" stop opens as itself (on no day), the day shown on its page
  const off = (aside ?? []).filter(s => s?.id && same(s));
  const offPref = off.find(s => s.id === prefer);
  if (offPref) return view({ stopId: offPref.id, dayId: null });
  // 3. a row not yet over: the given one, else the nearest to the date shown (ties: the earlier), else the soonest
  const ahead = rows.filter(r => r.day.date && !rowOver(r.day.date, r.s, now));
  if (ahead.length) {
    const gap = (r: { day: Day }) => (date ? Math.abs(dayMs(r.day.date!) - dayMs(date)) : 0);
    const pick = ahead.find(r => r.s.id === prefer)
      ?? ahead.reduce((a, b) => (gap(b) < gap(a) || (gap(b) === gap(a) && b.day.date! < a.day.date!) ? b : a));
    return view({ stopId: pick.s.id, dayId: pick.day.id });
  }
  // 4. nothing of yours ahead
  if (!date) {
    // no day to show: the last row as it was (history), else a set-aside entry
    const last = rows.filter(r => r.day.date).sort((a, b) => a.day.date!.localeCompare(b.day.date!)).pop() ?? rows[rows.length - 1];
    if (last) return { stopId: last.s.id, dayId: last.day.id };
    return off[0] ? { stopId: off[0].id, dayId: null } : null;
  }
  const any = off[0] ?? rows.find(r => r.s.id === prefer)?.s ?? rows.find(r => r.s.id === place.stopId)?.s ?? rows[rows.length - 1]?.s;
  return any ? view({ stopId: any.id, dayId: null }) : null;
}
