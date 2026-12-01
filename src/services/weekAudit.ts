import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { supabase } from './supabase';

// Week audit (Phil, 28 Nov 2026: "We should make an audit system ... that checks all are scheduled"): every rated
// place still wanted that is nowhere in the week Accept would apply (RPC t_week_audit, read only, ~0.15 s).
// Asked afresh whenever T's plan changes (key) and when the app comes back; kept per trip for the session so the
// line does not blink. No signal = the last answer stays.
// why / gear_to (migration 20261201101100, App walk-through X3): 'gear' = needs the rented gear and its window is over,
// 'room' = a GOD / S place no day holds, 'lower' = an A / B / C place left out; gear_to = the gear return, trip time.
export type WeekMissing = { place: string; tier: string | null; your_days: string[]; why?: 'gear' | 'room' | 'lower' | null; gear_to?: string | null };
const last = new Map<string, WeekMissing[]>();

export async function fetchWeekAudit(tripId: string): Promise<WeekMissing[] | null> {
  try {
    const { data, error } = await supabase.rpc('t_week_audit', { p_trip: tripId });
    if (error || !data) return null;
    const m = Array.isArray(data.missing) ? (data.missing as WeekMissing[]) : [];
    last.set(tripId, m);
    return m;
  } catch { return null; }
}

export function useWeekAudit(tripId: string | null | undefined, key?: string | null): WeekMissing[] {
  const [m, setM] = useState<WeekMissing[]>(tripId ? last.get(tripId) ?? [] : []);
  useEffect(() => {
    if (!tripId) return;
    let live = true;
    const load = () => fetchWeekAudit(tripId).then(x => { if (live && x) setM(x); });
    load();
    const sub = AppState.addEventListener('change', s => { if (s === 'active') load(); });
    return () => { live = false; sub.remove(); };
  }, [tripId, key]);
  return m;
}

// "Cunningham Cabin" / "Cunningham Cabin, Oxbow Bend +3"
export function missingWords(m: WeekMissing[], max = 2): string {
  const names = m.map(x => x.place.replace(/^[^\p{L}\p{N}]+/u, ''));
  return names.slice(0, max).join(', ') + (names.length > max ? ` +${names.length - max}` : '');
}

// GOD and S left out is a real problem (a warning); A, B, C left out of a full week is the tier rule working
// (Phil, 29 Nov 2026: lowest tier dropped first), shown as a plain line.
export const isBig = (x: WeekMissing) => x.tier === 'GOD' || x.tier === 'S';
export function tierWords(m: WeekMissing[], max = 99): string {
  const names = m.map(x => `${x.place.replace(/^[^\p{L}\p{N}]+/u, '')}${x.tier ? ` (${x.tier})` : ''}`);
  return names.slice(0, max).join(', ') + (names.length > max ? ` +${names.length - max}` : '');
}

// The audit's lines for one day's bar (X3, 1 Dec 2026: the flight day said "Left out for bigger shots: Swan Lake, Teton
// Park Road" although both need skis that go back the day before). gear = places that need the rented gear on a day
// after it goes back (or whose window is over); lower = A / B / C left out for bigger shots; unknown = the older
// server gave no reason: plain "Not in T's week". Big places with no gear reason stay a warning of their own.
export type AuditLines = { big: WeekMissing[]; gear: WeekMissing[]; gearBack: string | null; lower: WeekMissing[]; unknown: WeekMissing[] };
// onDay (NEW-4, round 5): the names of the places on the shown day (your rows and T's). A place that is on the day is
// not "left out" of it, whatever the week's audit says (Tue read "matches T" and "Left out for bigger shots: Taggart &
// Bradley Lakes" while Taggart, under way, was the day's first stop: the audit counts the week from now on).
const placeOf = (n: string | null | undefined) => String(n ?? '').replace(/^[^\p{L}\p{N}]+/u, '').trim().toLowerCase();
export function auditLines(all: WeekMissing[], date: string, onDay?: (string | null | undefined)[] | null): AuditLines {
  const here = new Set((onDay ?? []).map(placeOf).filter(Boolean));
  const m = here.size ? all.filter(x => !here.has(placeOf(x.place))) : all;
  const gearDay = (x: WeekMissing) => x.why === 'gear' || (!!x.gear_to && date > x.gear_to.slice(0, 10));
  const gear = m.filter(gearDay);
  const rest = m.filter(x => !gearDay(x));
  const back = gear.map(x => x.gear_to).filter(Boolean).sort()[0] ?? null;
  let gearBack: string | null = null;
  if (back) {
    const [d, t] = back.split(' ');
    const wd = new Date(`${d}T12:00:00Z`).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' });
    const [h, mi] = (t ?? '').split(':').map(Number);
    gearBack = Number.isFinite(h) ? `${wd} ${((h + 11) % 12) + 1}:${String(mi || 0).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}` : wd;
  }
  return {
    big: rest.filter(isBig), gear, gearBack,
    lower: rest.filter(x => !isBig(x) && x.why === 'lower'),
    unknown: rest.filter(x => !isBig(x) && !x.why),
  };
}
