// T's whole trip at once: each trip day's newest T plan ("your day" rank 0 and T's plan rank 1),
// read in two small queries. The trip page, the stop page and the Planner all use it, so a stop
// shows the same chance everywhere and every move can say where the stop went and why.
import { useEffect, useRef, useState } from 'react';
import { AppState } from 'react-native';
import { useIsFocused } from '@react-navigation/native';
import { supabase } from './supabase';
import { Plan, PlanRun, chanceFor, fetchDayRuns, fetchDayRunsFor, latestByDay, withTripTz } from './planner';
import { TDay, TWeek } from './plannerWeekPure';
import { useTripStore } from '../store/tripStore';
export * from './plannerWeekPure';

export async function fetchTWeek(tripId: string, days: any[]): Promise<TWeek> {
  // each trip date's own read (bug hunt 2, R1); with no trip dates given, the newest runs of any date, as before
  const dates = days.map((d: any) => d?.date).filter(Boolean);
  const latest = latestByDay(await (dates.length ? fetchDayRunsFor(tripId, dates) : fetchDayRuns(tripId)));
  const dayNo = new Map(days.filter((d: any) => d.date).map((d: any) => [d.date, d.day_number as number]));
  const runs: PlanRun[] = [];
  // the trip's own time zone on every run (parity Q-17)
  const held = useTripStore.getState().currentTripData;
  const tz = held?.trip?.id === tripId ? held.trip.timezone ?? null : null;
  for (const [date, m] of latest) {
    const r = withTripTz(m.forecast ?? m.light, tz);
    if (r && (dayNo.size === 0 || dayNo.has(date))) runs.push(r);
  }
  const plans: (Plan & { run_id: string })[] = [];
  if (runs.length) {
    const { data, error } = await supabase.from('solver_plans')
      .select('run_id, rank, objective, mean, cvar11, drive_minutes, long_leg_minutes, note, visits')
      .in('run_id', runs.map(r => r.id)).in('rank', [0, 1]);
    if (error) throw error;
    plans.push(...((data ?? []) as any[]));
  }
  // One CHANCE number on every day, by the trip page's own rule (planner chanceFor, parity Q-02): peaks out, else the
  // day's sky, the dark rule from the stops' positions. Each day keeps the sky it used, so the copy saved on the phone
  // reads the same with no signal.
  const out: TDay[] = await Promise.all(runs.map(async run => {
    const date = run.stats?.days?.[0]?.trip_date ?? run.plan_date;
    const ps = plans.filter(p => p.run_id === run.id);
    const sky = await chanceFor(tripId, run, ps, days);
    return { date, dayNumber: dayNo.get(date) ?? null, run, mine: ps.find(p => p.rank === 0), best: ps.find(p => p.rank === 1), sky };
  }));
  out.sort((a, b) => a.date.localeCompare(b.date));
  return { days: out, byDate: new Map(out.map(d => [d.date, d])), at: Date.now() };
}

// One read per trip per minute, shared by every screen showing it. Shared only for the same trip dates: the week is
// read for the dates it is given, and right after a practice round rolls the phone's saved trip still has last
// week's dates for a moment (4 Dec 2026: every tile read "no plan" until a Re-plan).
const cache = new Map<string, { at: number; p: Promise<TWeek>; dates: string }>();
export function tripWeek(tripId: string, days: any[], fresh = false): Promise<TWeek> {
  const hit = cache.get(tripId);
  const dates = days.map((d: any) => d?.date).filter(Boolean).join(',');
  if (!fresh && hit && hit.dates === dates && Date.now() - hit.at < 60_000) return hit.p;
  const p = fetchTWeek(tripId, days);
  cache.set(tripId, { at: Date.now(), p, dates });
  p.catch(() => { if (cache.get(tripId)?.p === p) cache.delete(tripId); });
  return p;
}
export function forgetWeek(tripId?: string) { if (tripId) cache.delete(tripId); else cache.clear(); }

// The week, read again when the screen comes back into view or the app to the front.
export function useTWeek(tripId: string | null | undefined, days: any[], key?: string | null): TWeek | null {
  const [w, setW] = useState<TWeek | null>(null);
  const focused = useIsFocused();
  const [n, setN] = useState(0);
  const last = useRef(0);
  useEffect(() => {
    const sub = AppState.addEventListener('change', st => { if (st === 'active' && Date.now() - last.current > 60_000) setN(x => x + 1); });
    return () => sub.remove();
  }, []);
  useEffect(() => {
    if (!tripId || !focused) return;
    let alive = true;
    last.current = Date.now();
    tripWeek(tripId, days).then(x => { if (alive) setW(x); }).catch(() => {});
    return () => { alive = false; };
  }, [tripId, focused, n, key, days.length]);
  return w;
}

