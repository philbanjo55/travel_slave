import { useEffect, useState } from 'react';
import { useIsFocused } from '@react-navigation/native';
import { AppState } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { PlanningStatus, fetchPlanningStatus, replanT } from './planner';
import { supabase } from './supabase';
import { clearReplanErrorBefore, notifyPlanLanded } from './replanNowStore';
import { refreshStreak } from './streak';

// T planning in the background (TEST app, redesign B1, Phil 1 Nov 2026). One shared store
// per trip, so the strip under the trip page header and above every Planner tab shows the
// same thing, and survives leaving the screen that tapped "Plan again". Polls every 10 s
// while T is queued or running, else every 60 s, and on focus. "New plans ready" stays
// until Phil taps it or opens Plans (ack).
export type PlanningView =
  | { kind: 'idle' }
  | { kind: 'running'; status: PlanningStatus | null; forecast?: boolean; forecastAt?: string | null }
  | { kind: 'ready'; status: PlanningStatus };

type Entry = { status: PlanningStatus | null; kicked: number; tapped?: number; acked: string | null | undefined; ackLoaded: boolean; fetching?: boolean; forecastAt?: string | null; pulling?: boolean };
const entries = new Map<string, Entry>();
const listeners = new Map<string, Set<() => void>>();
const timers = new Map<string, ReturnType<typeof setTimeout>>();
const ACK_KEY = (tripId: string) => `planner_t_ack:${tripId}`;
const READY_FOR_MS = 24 * 3600_000;

const entry = (tripId: string): Entry => {
  let e = entries.get(tripId);
  if (!e) { e = { status: null, kicked: 0, acked: undefined, ackLoaded: false }; entries.set(tripId, e); }
  return e;
};
const emit = (tripId: string) => listeners.get(tripId)?.forEach(f => f());
const active = (s: PlanningStatus | null) => !!s && (s.status === 'queued' || s.status === 'running');

// Only Phil's own Re-plans show as planning (Phil, 29 Nov 2026: '"Re-planning..." only shows when you tap. Yes'): T's own
// refreshes (5x a day) and the nightly week plan run quietly; the screens still read the new plans when they land.
const TAP_WINDOW_MS = 12 * 60_000;
const tappedRecently = (e: Entry) => !!e.tapped && Date.now() - e.tapped < TAP_WINDOW_MS;
const mine = (e: Entry, s: PlanningStatus | null) => {
  if (!s || !e.tapped) return false;
  const made = s.made ? Date.parse(s.made) : NaN;
  return Number.isFinite(made) && made >= e.tapped - 60_000 && made <= e.tapped + TAP_WINDOW_MS;   // the tap is stamped when the call returns
};

export function viewOf(tripId: string): PlanningView {
  const e = entry(tripId);
  const s = e.status;
  // A Re-plan first downloads the newest forecast (about a minute, 28 Nov 2026): no week draft exists yet, so the
  // server's refresh row is what says T is busy.
  if (e.fetching && !active(s) && tappedRecently(e)) return { kind: 'running', status: null, forecast: true };
  const fa = e.forecastAt ?? null;
  // Just tapped: show the strip before the server has the new run.
  if (Date.now() - e.kicked < 30_000 && !active(s) && !(s && s.made && Date.parse(s.made) >= e.kicked - 5_000)) return { kind: 'running', status: s, forecastAt: fa };
  if (active(s) && mine(e, s)) return { kind: 'running', status: s, forecastAt: fa };
  if (s && s.status === 'done' && s.made && mine(e, s) && e.ackLoaded && s.made !== e.acked
      && Date.now() - Date.parse(s.updated_at ?? s.made) < READY_FOR_MS) return { kind: 'ready', status: s };
  return { kind: 'idle' };
}

async function refresh(tripId: string) {
  const e = entry(tripId);
  if (!e.ackLoaded) {
    try { e.acked = await AsyncStorage.getItem(ACK_KEY(tripId)); } catch { e.acked = null; }
    e.ackLoaded = true;
  }
  try {
    const s = await fetchPlanningStatus(tripId);
    const { data: rf } = await supabase.rpc('planner_t_refresh_status', { p_trip: tripId });
    e.fetching = !!(rf && (rf as any).status);
    e.forecastAt = (rf as any)?.forecast_at ?? null;
    e.pulling = !!(rf as any)?.pulling;
    // First look on this phone: what is already done counts as seen.
    if (e.acked == null && s?.made && s.status === 'done' && !e.kicked) await ack(tripId, s.made);
    const prev = e.status;
    e.status = s;
    // A new week plan finished since the last look: screens showing plans read them again.
    if (prev && s && s.status === 'done' && s.made && (s.made !== prev.made || active(prev))) notifyPlanLanded();
    // A Re-plan that 'failed' (no answer in 20 s) but reached T: its words go once T's plan is done.
    if (s && s.status === 'done') clearReplanErrorBefore(tripId, Date.parse(s.updated_at ?? s.made ?? ''));
  } catch { /* offline: keep the last state */ }
  // the streak warning (services/streak) is read with the same poll
  refreshStreak(tripId).catch(() => {});
  emit(tripId);
  schedule(tripId);
}

function schedule(tripId: string) {
  const t = timers.get(tripId);
  if (t) clearTimeout(t);
  if (!listeners.get(tripId)?.size) { timers.delete(tripId); return; }
  const e = entry(tripId);
  const fast = active(e.status) || !!e.fetching || !!e.pulling || Date.now() - e.kicked < 30_000;
  // No network while the app is in the background; it checks again on the next tick back.
  timers.set(tripId, setTimeout(() => { if (AppState.currentState === 'active') refresh(tripId); else schedule(tripId); }, fast ? 10_000 : 60_000));
}

export async function ack(tripId: string, made?: string | null) {
  const e = entry(tripId);
  const m = made ?? e.status?.made ?? null;
  if (!m) return;
  e.acked = m; e.ackLoaded = true;
  try { await AsyncStorage.setItem(ACK_KEY(tripId), m); } catch { /* shown once more at worst */ }
  emit(tripId);
}

// The strip at once, before the server has the new run (also the one-pass Re-plan, services/onePass: its week draft
// starts only once today's re-plan is done, so holdMs keeps the strip on until then).
export function kickPlanning(tripId: string, holdMs = 0) {
  const e = entry(tripId);
  e.kicked = Date.now() + holdMs;
  e.tapped = Date.now();
  emit(tripId);
  refresh(tripId);
}

// "Plan again": start T's week draft and show the strip at once. Returns `since` for waitForT.
export async function startReplan(tripId: string): Promise<string> {
  const e = entry(tripId);
  e.kicked = Date.now();
  e.tapped = Date.now();
  emit(tripId);
  try {
    const since = await replanT(tripId);
    return since;
  } finally {
    refresh(tripId);
  }
}

// The trip's weather (Phil, 28 Nov 2026: "It needs to be obvious when a weather pull happens"): when the newest forecast
// was downloaded, and whether a download is running right now (a Re-plan's own, a scheduled one or the evening pull).
// Read alongside usePlanningStatus, which keeps it fresh (every 10 s while a pull runs, else every minute).
export function weatherOf(tripId: string | null | undefined): { at: string | null; pulling: boolean } {
  if (!tripId) return { at: null, pulling: false };
  const e = entry(tripId);
  return { at: e.forecastAt ?? null, pulling: !!e.pulling };
}

// The last planning status read for the trip, as the server gave it (the end-of-day review's line tells a draft that
// ended in an error from one that is done; viewOf shows neither).
export function lastPlanningStatus(tripId: string | null | undefined): PlanningStatus | null {
  return tripId ? entry(tripId).status : null;
}

export function usePlanningStatus(tripId: string | null | undefined): PlanningView {
  const focused = useIsFocused();
  const [, setTick] = useState(0);
  useEffect(() => {
    if (!tripId) return;
    const f = () => setTick(n => n + 1);
    let set = listeners.get(tripId);
    if (!set) { set = new Set(); listeners.set(tripId, set); }
    set.add(f);
    if (focused) refresh(tripId);
    return () => {
      set!.delete(f);
      if (!set!.size) { const t = timers.get(tripId); if (t) clearTimeout(t); timers.delete(tripId); }
    };
  }, [tripId, focused]);
  return tripId ? viewOf(tripId) : { kind: 'idle' };
}
