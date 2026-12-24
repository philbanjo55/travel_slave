import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { supabase } from './supabase';
import { dateAt, fetchPlanningStatus, latestT, nowStatus, waitForT, PlanRun } from './planner';
import { clearReplanNow, trackReplanNow } from './replanNowStore';
import { kickPlanning } from './planningStatus';
import { isNoSignal } from '../utils/errText';
import { isLastDay } from './lastDay';
import { useTripStore } from '../store/tripStore';

// One-pass Re-plan (Phil, 15 Nov 2026: "if my initial plan has stop A on it but when I replan stop A is no longer
// there I want that to trickle down to the rest of the week ... at the same time"). One button instead of Re-plan now
// + Plan again: today first (where the plan says he is, the cameras, notes), then the rest of the trip planned around
// today's new plan (the server goes on by itself: planner_t_rest). Once today's stops are over: tomorrow on.
// TEST app only and OFF: Phil OKs the before / after first (no visible change while this is false).
export const ONE_PASS_UI = true;   // Phil OK'd the before / after, 18 Nov 2026

export type ReplanMode = 'today' | 'rest';

// What the button does right now (RPC planner_t_replan_mode): today + the rest, or tomorrow on.
// null = not known (no signal): never guess "Tomorrow on" (round 10, R3-13: the offline start said "Tomorrow on" mid-day).
export async function replanMode(tripId: string): Promise<ReplanMode | null> {
  const { data, error } = await supabase.rpc('planner_t_replan_mode', { p_trip: tripId });
  if (error || !data?.ok) return null;
  return data.mode === 'today' ? 'today' : 'rest';
}

export function useReplanMode(tripId: string | null | undefined): ReplanMode | null {
  const [mode, setMode] = useState<ReplanMode | null>(null);
  useEffect(() => {
    if (!tripId || !ONE_PASS_UI) return;
    let alive = true, timer: ReturnType<typeof setTimeout> | null = null;
    const tick = async () => {
      if (AppState.currentState === 'active') { const m = await replanMode(tripId).catch(() => null); if (alive && m) setMode(m); }
      if (alive) timer = setTimeout(tick, 60_000);
    };
    tick();
    return () => { alive = false; if (timer) clearTimeout(timer); };
  }, [tripId]);
  return mode;
}

export const MODE_SUB: Record<ReplanMode, string> = { today: 'Today + rest of trip', rest: 'Tomorrow on' };
// The trip page bar's title and the one-pass buttons' line, from what the server will do (round 14, N6-4: before dawn on
// Wed the bar read "Re-plan from now on" while its screen-reader label and the Plans tab said "Tomorrow on", and the server
// re-planned Thu on). Not known (no signal, first read) = "from now on" with no promise of either part.
export function replanTitle(mode: ReplanMode | null): string {
  return mode === 'rest' ? 'Re-plan from tomorrow on' : 'Re-plan from now on';
}
export function replanSub(mode: ReplanMode | null): string {
  return mode ? MODE_SUB[mode] : 'From now on';
}

export type OnePassStart = { mode: ReplanMode; since: string; nowId: number | null };

// Starts the one Re-plan (RPC planner_t_replan_one). Today's part is followed by the Re-plan now store (the card's
// line and the Plans tab), the rest of the trip by the planning strip.
// With no signal the call used to wait as long as Android does (a minute or more) and the card said nothing
// (27 Nov 2026, the emulator's no-signal test): give up after 20 s and say why.
const NO_SIGNAL = 'No signal: T could not be reached. Try again when you have signal.';
// No answer in 20 s is not always no signal (emulator run 4, 1 Dec 2026: the request reached the server 18 s after the
// tap and T re-planned, while the bar said "No signal"): say both, and keep watching for the plan.
const NO_ANSWER = 'No answer from T in 20 s: weak signal, or T is busy. The plan updates here if it got through.';
const offline = (m: string) => isNoSignal(m);
// One Re-plan at a time per trip: a second tap while the first call is still out gets the same answer, so a double
// tap never sends two requests (emulator run 5: clearing the old message on a new tap had let a second tap through).
const inFlight = new Map<string, Promise<OnePassStart>>();
export function startOnePass(tripId: string, title?: string): Promise<OnePassStart> {
  const busy = inFlight.get(tripId);
  if (busy) return busy;
  const p = startOnePassOnce(tripId, title).finally(() => inFlight.delete(tripId));
  inFlight.set(tripId, p);
  return p;
}
// The open trip is on its last day where it is; false when another trip (or none) is loaded: never a guess.
function onLastDay(tripId: string): boolean {
  const d = useTripStore.getState().currentTripData;
  return d?.trip?.id === tripId && isLastDay(d.days, dateAt(d.trip.timezone, new Date()));
}
async function startOnePassOnce(tripId: string, title?: string): Promise<OnePassStart> {
  clearReplanNow(tripId);
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 20_000);
  let data: any, error: any;
  const timedOut = () => { kickPlanning(tripId); return new Error(NO_ANSWER); };
  try {
    ({ data, error } = await supabase.rpc('planner_t_replan_one', { p_trip: tripId }).abortSignal(ctl.signal));
  } catch (e: any) {
    if (ctl.signal.aborted) throw timedOut();
    throw new Error(offline(String(e?.message ?? e)) ? NO_SIGNAL : String(e?.message ?? e));
  } finally { clearTimeout(timer); }
  if (error && ctl.signal.aborted) throw timedOut();
  if (error && offline(String(error.message ?? ''))) throw new Error(NO_SIGNAL);
  // The strip stays on while the server works before the week draft exists: today's re-plan (60 s), or, tomorrow on,
  // the forecast download a Re-plan now starts first (week.waiting, about a minute; 28 Nov 2026).
  // On the trip's last day no later days follow today's re-plan, so no strip (24 Dec 2026: the bar said "Planning the later
  // days" for 90 s with today's plan ready after 20 s); today's own part is followed below (trackReplanNow).
  if (!(data?.ok && data.mode === 'today' && data.now?.id != null && onLastDay(tripId))) kickPlanning(tripId, data?.mode === 'today' ? 60_000 : data?.week?.waiting ? 120_000 : 0);
  if (error) throw error;
  if (!data?.ok) throw new Error(data?.error ?? data?.week?.error ?? 'T could not start');
  if (data.mode === 'today' && data.now?.id != null) {
    await trackReplanNow(tripId, Number(data.now.id), title);
    return { mode: 'today', since: data.now.since ?? new Date().toISOString(), nowId: Number(data.now.id) };
  }
  return { mode: 'rest', since: data.week?.since ?? new Date().toISOString(), nowId: null };
}

// Waits for one day's new plan after a one-pass start: today's comes with the re-plan, a later day's with the rest of
// the trip, which starts once today's re-plan is done (so that one is waited for first; up to 6 min, then as Plan again).
export async function waitOnePass(tripId: string, tripDate: string, today: string, s: OnePassStart, alive: () => boolean = () => true): Promise<PlanRun | null> {
  let since = s.since;
  if (s.mode === 'today' && s.nowId != null) {
    const t0 = Date.now();
    while (Date.now() - t0 < 6 * 60_000) {
      await new Promise(res => setTimeout(res, 5000));
      if (!alive()) return null;
      if (AppState.currentState !== 'active') continue;
      const st = await nowStatus(tripId).catch(() => null);
      if (st && st.id === s.nowId && (st.status === 'done' || st.status === 'error')) { since = st.done_at ?? since; break; }
    }
    if (tripDate === today) return latestT(tripId, tripDate);
    // The rest-of-trip draft is queued by the re-plan itself: give it a moment to show as running.
    for (let k = 0; k < 4; k++) {
      const p = await fetchPlanningStatus(tripId).catch(() => null);
      if (p && (p.status === 'queued' || p.status === 'running')) break;
      await new Promise(res => setTimeout(res, 3000));
    }
    since = s.since;
  }
  return waitForT(tripId, tripDate, since, alive);
}
