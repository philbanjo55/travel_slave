// "Wanted, not today" (Phil, 5 Dec 2026, mockup "Wanted, Not Today"): "Use T's plan" (solver_apply_week with
// solver.aside_unplanned) takes a rated stop T's week leaves out off its day (stops.day_id null, tier KEPT). T still plans
// from it (solver_stop_inputs has no day filter), but the app only drew stops on a day, so it vanished. The TEST app now
// shows such stops at the bottom of today's page and on the Stops page. Display only: nothing here writes.
// Pure (no React, no network): tools/day_number/wanted_test.ts.
import { rankIndex } from './stopsTally';
import { visitOver } from './stopPagePure';

export type WantedSetting = { tier?: string | null; star_vantage_id?: string | null; shot_status?: string | null };

// Same place = the same name (as the Stops page and the server's stop_place_key join visits).
export const placeNameKey = (n: any) => String(n ?? '').trim().toLowerCase();

// "8:05 AM" -> minutes after midnight (planner.ts labelMinutes, kept here so this file stays pure)
function labelMin(label: string | null | undefined): number | null {
  const m = String(label ?? '').replace(/^~\s*/, '').match(/^(\d+):(\d+)\s*(AM|PM)$/i);
  if (!m) return null;
  let h = parseInt(m[1], 10) % 12;
  if (m[3].toUpperCase() === 'PM') h += 12;
  return h * 60 + parseInt(m[2], 10);
}
// Is a visit (date, start label, length in minutes) over at the trip's clock? stopPagePure visitOver: its day is past,
// or it is today and the clock is past its end (its start when the length is not known).
export function visitIsOver(date: string | null | undefined, label: string | null | undefined, minutes: number | null | undefined,
                            today: string, nowMin: number | null | undefined): boolean {
  if (nowMin == null) return !!date && date < today;
  const start = labelMin(label);
  const end = start != null && minutes != null && Number.isFinite(Number(minutes)) ? start + Math.max(0, Number(minutes)) : null;
  return visitOver(date, start, end, today, nowMin);
}

const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
// "2026-12-08" -> "Tue" (no time zone: the date is already the trip's own)
export function weekdayOf(date: string | null | undefined): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(date ?? ''));
  if (!m) return null;
  return WD[new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).getUTCDay()];
}

// The wanted stops of a trip, one per place, highest tier first:
// - off every day (day_id null: the trip data's `aside` list), not a logistics stop;
// - rated (tier not null: a stop Phil set aside himself has tier null and stays out);
// - has a starred shot (the setting's star, else a shot of its own; hasShot null = not known yet = counted, since the
//   server's resolved star falls back to the stop's first shot and every rated stop has one);
// - not nailed (on any visit of the place: marks follow the place);
// - and no other stop of the same place sits on a day dated `today` or later (it shows on that day instead); a visit today
//   that is already over (its start + length before the trip's clock, nowMin) does not count: the place is wanted again.
// today = the trip's own date (YYYY-MM-DD in the trip's zone), nowMin = the trip's clock (null: every visit today counts).
export function wantedStops(tripData: any, settings: Map<string, WantedSetting>, today: string,
                            hasShot?: ((stopId: string) => boolean | null) | null, nowMin: number | null = null): any[] {
  const days: any[] = tripData?.days ?? [];
  const onDayAhead = new Set<string>();
  const nailed = new Set<string>();
  for (const d of days) for (const s of d?.stops ?? []) {
    if (!s?.id) continue;
    if (d?.date && d.date >= today && !visitIsOver(d.date, s.time_label, s.duration_minutes, today, nowMin)) onDayAhead.add(placeNameKey(s.name));
    if (settings.get(s.id)?.shot_status === 'nailed') nailed.add(placeNameKey(s.name));
  }
  const best = new Map<string, any>();
  for (const s of tripData?.aside ?? []) {
    if (!s?.id || s.day_id != null || s.shot_type === 'logistics') continue;
    const set = settings.get(s.id);
    if (!set?.tier) continue;
    const key = placeNameKey(s.name) || s.id;
    if (set.shot_status === 'nailed' || nailed.has(key) || onDayAhead.has(key)) continue;
    if (!set.star_vantage_id && hasShot && hasShot(s.id) === false) continue;
    const was = best.get(key);
    if (!was || rankIndex(set.tier) < rankIndex(settings.get(was.id)?.tier ?? '')) best.set(key, s);
  }
  return [...best.values()].sort((a, b) => rankIndex(settings.get(a.id)?.tier ?? '') - rankIndex(settings.get(b.id)?.tier ?? '')
    || String(a.name ?? '').localeCompare(String(b.name ?? '')));
}

// The day page that shows the wanted list: today in the trip's zone; before the trip its first day; after it none.
export function wantedDayId(days: any[], today: string): string | null {
  const dated = (days ?? []).filter((d: any) => d?.id && d?.date).sort((a: any, b: any) => String(a.date).localeCompare(String(b.date)));
  if (!dated.length) return null;
  if (today < dated[0].date) return dated[0].id;
  if (today > dated[dated.length - 1].date) return null;
  return dated.find((d: any) => d.date === today)?.id ?? null;
}

// The card's one line: "T left it off Tue · it can go on a later day · Best Wed 74%" (each part only when known).
export function wantedLine(leftDate: string | null | undefined, best: { date: string; pct: number } | null): { lead: string; best: string | null } {
  const off = weekdayOf(leftDate);
  const lead = off ? `T left it off ${off} · it can go on a later day` : 'It can go on a later day';
  const bd = best ? weekdayOf(best.date) : null;
  return { lead, best: best && bd ? `Best ${bd} ${best.pct}%` : null };
}

// The trip's clock for Accept's words: a visit on the preview that is already over does not keep its place (F5).
// lengthOf(name, date) = the visit's length in minutes from the trip as the phone holds it (the preview has none).
export type AsideCtx = { today: string; min: number; lengthOf?: (name: string, date: string | null) => number | null;
  // a place nailed on any visit (marks follow the place): Accept taking its entry off is an extra visit off, never
  // "to Wanted, not today" (the wanted list leaves nailed places out)
  nailed?: (name: string) => boolean };

// Names of the places nailed on any visit of the trip (days and stops on no day), for AsideCtx.nailed.
export function nailedFrom(tripData: any, settings: Map<string, WantedSetting> | null | undefined): (name: string) => boolean {
  const out = new Set<string>();
  const all = [...(tripData?.days ?? []).flatMap((d: any) => d?.stops ?? []), ...(tripData?.aside ?? [])];
  for (const s of all) if (s?.id && settings?.get(s.id)?.shot_status === 'nailed') out.add(placeNameKey(s.name));
  return name => out.has(placeNameKey(name));
}

// Lengths of the trip's visits by place and date (for AsideCtx.lengthOf): the visit of that place on that date, else
// any visit of that place.
export function lengthsFrom(days: any[]): (name: string, date: string | null) => number | null {
  const byDay = new Map<string, number>(), byName = new Map<string, number>();
  for (const d of days ?? []) for (const s of d?.stops ?? []) {
    const n = Number(s?.duration_minutes);
    if (!s?.name || !Number.isFinite(n)) continue;
    const k = placeNameKey(s.name);
    if (d?.date && !byDay.has(`${d.date}|${k}`)) byDay.set(`${d.date}|${k}`, n);
    if (!byName.has(k)) byName.set(k, n);
  }
  return (name, date) => { const k = placeNameKey(name); return (date ? byDay.get(`${date}|${k}`) : undefined) ?? byName.get(k) ?? null; };
}

// One entry per place (same name, any case), the earliest day it leaves first.
function onePerPlace(xs: any[]): any[] {
  const by = new Map<string, any>();
  for (const x of xs) {
    const k = placeNameKey(x?.name);
    const was = by.get(k);
    if (!was || (x?.from && (!was.from || String(x.from) < String(was.from)))) by.set(k, x);
  }
  return [...by.values()];
}

// Accept's set-aside list split in two, counted in PLACES (two entries of one place are one). Neither loses its rating
// (Accept sets the day only):
// - wanted: no entry of the same place stays on a day after the Accept -> "to Wanted, not today";
// - extra: another visit of a place T keeps on a day (the place is not lost, only this entry).
// A preview row keeps its place only while it is not over (ctx: the trip's clock; a past day's row or a frozen 'stay'
// row today that has ended keeps nothing). Without ctx every row on a day counts.
export function asideSplit(r: any, ctx: AsideCtx | null = null): { wanted: any[]; extra: any[] } {
  const kept = new Set<string>();
  for (const d of r?.days ?? []) for (const s of d?.stops ?? []) {
    if (s?.kind === 'aside') continue;
    if (ctx && visitIsOver(d?.date ?? null, s?.time_label, ctx.lengthOf ? ctx.lengthOf(s?.name, d?.date ?? null) : null, ctx.today, ctx.min)) continue;
    kept.add(placeNameKey(s?.name));
  }
  const wanted: any[] = [], extra: any[] = [];
  for (const x of r?.set_aside ?? []) (kept.has(placeNameKey(x?.name)) || ctx?.nailed?.(x?.name) ? extra : wanted).push(x);
  return { wanted: onePerPlace(wanted), extra: onePerPlace(extra) };
}

// The Accept sheet's detail lines for the wanted ones (one per place, as asideSplit gives them):
// one stop: "Taggart & Bradley Lakes leaves Tue. It stays rated; T can put it on a later day."
// several: "<name> leaves Tue." each, then "They stay rated; T can put them on a later day."
export function wantedLines(wanted: any[], max = 6): string[] {
  const list = onePerPlace(wanted ?? []);
  const leaves = (x: any) => { const d = weekdayOf(x?.from); return `${x?.name ?? 'A stop'} leaves ${d ?? 'its day'}.`; };
  if (!list.length) return [];
  if (list.length === 1) return [`${leaves(list[0])} It stays rated; T can put it on a later day.`];
  const shown = list.slice(0, max).map(leaves);
  if (list.length > max) shown.push(`And ${list.length - max} more.`);
  return [...shown, 'They stay rated; T can put them on a later day.'];
}

// The day a stop on no day is drawn for in Sun & Moon (F1): the trip's today; before the trip its first day.
export function offDaySunDate(days: any[], today: string): string {
  const dates = (days ?? []).map((d: any) => d?.date).filter(Boolean).sort();
  return dates.length && today < dates[0] ? dates[0] : today;
}
