import { useEffect, useMemo, useState } from 'react';
import * as FileSystem from 'expo-file-system/legacy';
import { supabase } from './supabase';
import { downloadPhoto } from './photoCache';
import { saveTripTerrain } from './terrain';
import type { Pair } from '../utils/sunEngine';
import { rememberSubjects } from '../components/sun/sunStyle';
import { tzOffsetMin } from './weatherGrid';

// Sun & Moon planner data: which vantage -> subject pairs each stop has, with
// their pins and terrain skylines (public.trip_sun_plan). Kept entirely apart
// from the trip and weather sync: its own call, its own cache file. If the
// call fails the last saved copy is used; if there is none the section simply
// does not appear. Nothing here can hold up or break the trip loading.

// Kill switch: false hides the Sun & Moon section everywhere and makes no calls.
export const SUN_PLANNER_ENABLED = true;

export type SunStop = {
  date: string;            // the stop's day, YYYY-MM-DD (the server sends null for a rated stop on no day: useSunStopState fills it)
  tz: string;
  utc_offset_min: number;  // on that date, so summer time is right
  pairs: Pair[];
};
export type SunPlan = {
  trip_id: string;
  generated_at: string;
  stops: Record<string, SunStop>;
};

const CACHE_DIR = `${FileSystem.documentDirectory}pf_cache/`;
const planFile = (tripId: string) => `${CACHE_DIR}sun_${tripId}.json`;
const REFRESH_EVERY_MS = 10 * 60 * 1000;
const CALL_TIMEOUT_MS = 15000;

const memory: Record<string, SunPlan> = {};
let remembered: SunPlan | null = null;
const lastTried: Record<string, number> = {};
const inflight: Record<string, Promise<SunPlan | null> | undefined> = {};
const listeners = new Set<(tripId: string) => void>();

function isPlan(x: any): x is SunPlan {
  return !!x && typeof x === 'object' && typeof x.stops === 'object' && x.stops !== null;
}

async function readCached(tripId: string): Promise<SunPlan | null> {
  try {
    const info = await FileSystem.getInfoAsync(planFile(tripId));
    if (!info.exists) return null;
    const p = JSON.parse(await FileSystem.readAsStringAsync(planFile(tripId)));
    return isPlan(p) ? p : null;
  } catch {
    return null;
  }
}

// The trip whose saved sun plan holds a stop, with no signal (17 Nov 2026: Find my spot asked the server for its stop's
// trip, so offline its 3D had no pins and its sheet no chips). Plans in memory first, then the plans saved on the phone.
export async function tripForStop(stopId: string): Promise<string | null> {
  if (!stopId) return null;
  for (const [id, p] of Object.entries(memory)) if (p?.stops?.[stopId]) return id;
  try {
    const names = await FileSystem.readDirectoryAsync(CACHE_DIR);
    for (const n of names) {
      const m = /^sun_(.+)\.json$/.exec(n);
      if (!m || memory[m[1]]) continue;
      const p = await readCached(m[1]);
      if (p?.stops?.[stopId]) { memory[m[1]] = p; return m[1]; }
    }
  } catch { /* no saved plans */ }
  return null;
}

// Temp file then move, as the trip cache does, so a crash mid-write never
// leaves a truncated copy in place of a good one.
async function writeCached(tripId: string, plan: SunPlan): Promise<void> {
  const info = await FileSystem.getInfoAsync(CACHE_DIR);
  if (!info.exists) await FileSystem.makeDirectoryAsync(CACHE_DIR, { intermediates: true });
  const tmp = `${planFile(tripId)}.tmp`;
  await FileSystem.writeAsStringAsync(tmp, JSON.stringify(plan));
  await FileSystem.deleteAsync(planFile(tripId), { idempotent: true });
  await FileSystem.moveAsync({ from: tmp, to: planFile(tripId) });
}

async function fetchPlan(tripId: string): Promise<SunPlan | null> {
  const call = supabase.rpc('trip_sun_plan', { p_trip_id: tripId });
  const timeout = new Promise<never>((_, reject) =>
    setTimeout(() => reject(new Error('sun plan timed out')), CALL_TIMEOUT_MS));
  const { data, error } = (await Promise.race([call, timeout])) as any;
  if (error) throw error;
  return isPlan(data) ? data : null;
}

// Refreshes from the network at most every 10 minutes per trip. Never throws.
export function refreshSunPlan(tripId: string, force = false): Promise<SunPlan | null> {
  if (!SUN_PLANNER_ENABLED) return Promise.resolve(null);
  if (inflight[tripId]) {
    // A forced refresh (after an edit) must not reuse a download that
    // started before the edit: queue a fresh one behind it.
    return force ? inflight[tripId]!.then(() => refreshSunPlan(tripId, true)) : inflight[tripId]!;
  }
  if (!force && Date.now() - (lastTried[tripId] ?? 0) < REFRESH_EVERY_MS) {
    return Promise.resolve(memory[tripId] ?? null);
  }
  lastTried[tripId] = Date.now();
  const p = (async () => {
    try {
      const plan = await fetchPlan(tripId);
      if (!plan) return memory[tripId] ?? null;
      memory[tripId] = plan;
      listeners.forEach(fn => fn(tripId));
      writeCached(tripId, plan).catch(e => console.warn('[sun] cache write failed:', e));
      saveVantagePhotos(plan);
      saveTerrain(tripId, plan);
      return plan;
    } catch (e) {
      console.warn('[sun] plan fetch failed, keeping the saved copy:', e);
      return memory[tripId] ?? null;
    } finally {
      inflight[tripId] = undefined;
    }
  })();
  inflight[tripId] = p;
  return p;
}

// Vantage reference photos go into the same on-phone store as trip photos, so
// they show offline. Already-saved ones are skipped; failures just retry on
// the next refresh.
async function saveVantagePhotos(plan: SunPlan): Promise<void> {
  const seen = new Set<string>();
  for (const st of Object.values(plan.stops ?? {})) {
    for (const p of st?.pairs ?? []) {
      if (!p.photo_id || !p.photo_url || seen.has(p.photo_id)) continue;
      seen.add(p.photo_id);
      await downloadPhoto(p.photo_id, p.photo_url).catch(() => {});
    }
  }
}

// The 3D view's terrain for every stand spot in the trip goes onto the phone too (TEST app; services/terrain.ts):
// in the background, one file at a time, nothing waits for it and it cannot throw.
function saveTerrain(tripId: string, plan: SunPlan): void {
  try {
    const shots: { v: { lat: number; lng: number }; s: { lat: number; lng: number }; stop: string }[] = [];
    for (const [stop, st] of Object.entries(plan.stops ?? {})) {
      for (const p of st?.pairs ?? []) {
        if (p?.v && p?.s && Number.isFinite(p.v.lat) && Number.isFinite(p.v.lng)) shots.push({ v: p.v, s: p.s, stop });
      }
    }
    saveTripTerrain(tripId, shots);
  } catch { /* the 3D tab still fetches its own file when opened */ }
}

// The pairs for one stop: from memory, else the saved file, then refreshed in
// the background. `ready` turns true once the saved copy has been checked, so
// callers can tell "no pairs" from "not loaded yet".
// offDayDate: a stop on no day (the TEST app's "Wanted, not today") has no date in the plan (trip_sun_plan_off_day sends
// it with date null): it is drawn for this date (the trip's today; before the trip its first day), the offset worked out
// for that date in the stop's zone. Without it such a stop has no sun data (null), as before.
// viewDate (7 Dec 2026, F1): the stop page shows another day than the stop's own (a T visit on that day): its sun is
// drawn for that date, as a stop on no day is for offDayDate.
export function useSunStopState(tripId: string | null | undefined, stopId: string, offDayDate: string | null = null,
                                viewDate: string | null = null): { stop: SunStop | null; ready: boolean; plan: SunPlan | null } {
  const [plan, setPlan] = useState<SunPlan | null>(tripId ? memory[tripId] ?? null : null);
  const [ready, setReady] = useState<boolean>(!!(tripId && memory[tripId]));

  useEffect(() => {
    if (!SUN_PLANNER_ENABLED || !tripId) return;
    let alive = true;
    const onUpdate = (id: string) => { if (alive && id === tripId && memory[id]) { setPlan(memory[id]); setReady(true); } };
    listeners.add(onUpdate);
    // The trip can arrive after the first render (Find my spot learns its stop's trip from the job): the plan already
    // in memory must be taken then too, not only at the first render (17 Nov 2026: Find my spot's 3D had no pins).
    setPlan(memory[tripId] ?? null); setReady(!!memory[tripId]);
    (async () => {
      if (!memory[tripId]) {
        const cached = await readCached(tripId);
        if (cached && !memory[tripId]) { memory[tripId] = cached; saveTerrain(tripId, cached); }   // no signal: still counts what is saved
      }
      if (alive && memory[tripId]) setPlan(memory[tripId]);
      if (alive) setReady(true);
      refreshSunPlan(tripId);
    })();
    return () => { alive = false; listeners.delete(onUpdate); };
  }, [tripId]);

  // the trip's named subjects, for naming a shot whose subject has no name of its own (sunStyle subjectName, round 8 S13)
  if (plan && plan !== remembered) { remembered = plan; rememberSubjects(Object.values(plan.stops ?? {}).flatMap(x => x?.pairs ?? [])); }
  const s = plan?.stops?.[stopId];
  const date = viewDate || s?.date || offDayDate || null;
  const off = !!s && !!date && s.date !== date;
  // one object per plan / date, so the section's memos (sun events, tour) keep
  const offStop = useMemo(() => (off && s ? { ...s, date: date!, utc_offset_min: tzOffsetMin(date!, s.tz) } : null), [off, s, date]);
  const stop = !s || !Array.isArray(s.pairs) || s.pairs.length === 0 || !date ? null : off ? offStop : s;
  return { stop, ready, plan };   // plan: every stop's shots (the 3D view's next / previous shot)
}

// The whole trip's sun plan (the Stops view's shot counts): the same saved copy and refresh as one stop's.
export function useSunPlan(tripId: string | null | undefined): SunPlan | null {
  return useSunStopState(tripId, '').plan;
}

export function useSunStop(tripId: string | null | undefined, stopId: string): SunStop | null {
  return useSunStopState(tripId, stopId).stop;
}

// ── Editing a stop's pairs (needs a connection) ─────────────────────────────

export type PairCheck = {
  vantage_id: string;
  code: string | null;
  vantage_name: string;
  shot_name: string | null;
  v_lat: number; v_lng: number; v_ground_m: number | null; v_status: string | null;
  subject_id: string;
  subject_name: string;
  s_lat: number; s_lng: number; s_height_m: number | null; s_ground_m: number | null; s_status: string | null;
  photo_id: string | null;
  photo_url: string | null;
  bearing: number | null;
  dist_m: number;
  warnings: string[];
};

export type ShotInput = {
  vantageId?: string | null;   // set to edit a shot already on the stop
  name: string;                // the shot's name
  vLat: number; vLng: number;
  sLat: number; sLng: number;
  sHeight?: number | null;
  subjectId?: string | null;   // share this subject point (add only)
};

function rpcError(error: any): Error {
  const msg = String(error?.message ?? error ?? 'Something went wrong');
  if (/network|fetch|timed out/i.test(msg)) return new Error('No connection. Try again when you have signal.');
  return new Error(msg);
}

export async function fetchStopPairs(stopId: string): Promise<PairCheck[]> {
  const { data, error } = await supabase.rpc('sun_stop_pairs', { p_stop_id: stopId });
  if (error) throw rpcError(error);
  return Array.isArray(data) ? (data as PairCheck[]) : [];
}

// Walk mode in the 3D view: moves only the shot's stand pin (name, subject and its height stay as they are).
export async function moveVantage(tripId: string, stopId: string, vantageId: string, lat: number, lng: number): Promise<void> {
  const { error } = await supabase.rpc('sun_vantage_move', { p_stop_id: stopId, p_vantage_id: vantageId, p_lat: lat, p_lng: lng });
  if (error) throw rpcError(error);
  await refreshSunPlan(tripId, true);   // the 3D view, the sun times and the planner pick up the new spot
}

// Adds or edits a shot. The label (T1, T2, ...) is assigned by the database.
export async function saveSunShot(tripId: string, stopId: string, p: ShotInput): Promise<PairCheck> {
  const { data, error } = await supabase.rpc('sun_shot_save', {
    p_stop_id: stopId,
    p_vantage_id: p.vantageId ?? null,
    p_name: p.name,
    p_v_lat: p.vLat, p_v_lng: p.vLng,
    p_s_lat: p.sLat, p_s_lng: p.sLng,
    p_s_height: p.sHeight ?? null,
    p_subject_id: p.subjectId ?? null,
  });
  if (error) throw rpcError(error);
  refreshSunPlan(tripId, true);   // the planner picks up the change
  return data as PairCheck;
}

export async function removeSunPair(tripId: string, stopId: string, vantageId: string): Promise<void> {
  const { error } = await supabase.rpc('sun_pair_remove', { p_stop_id: stopId, p_vantage_id: vantageId });
  if (error) throw rpcError(error);
  refreshSunPlan(tripId, true);
}

// Sets (or clears, with null) a vantage's reference photo.
export async function setVantagePhoto(tripId: string, vantageId: string, photoId: string | null): Promise<PairCheck> {
  const { data, error } = await supabase.rpc('sun_vantage_set_photo', { p_vantage_id: vantageId, p_photo_id: photoId });
  if (error) throw rpcError(error);
  refreshSunPlan(tripId, true);
  return data as PairCheck;
}

// ── Shots from other stops (linked, not copied) ─────────────────────────────

export type TripShot = {
  vantage_id: string;
  code: string | null;
  shot_name: string;
  photo_id: string | null;
  photo_url: string | null;
  on_this_stop: boolean;
  stops: { stop_id: string; name: string; day: number }[];
};

// Every shot in the trip, marked with whether this stop already shows it.
export async function fetchTripShots(stopId: string): Promise<TripShot[]> {
  const { data, error } = await supabase.rpc('sun_trip_shots', { p_stop_id: stopId });
  if (error) throw rpcError(error);
  return Array.isArray(data) ? (data as TripShot[]) : [];
}

// Shows these shots on this stop too. The same shot, not a copy: editing it
// anywhere changes it everywhere; the sun is worked out for each stop's own
// date and time. Returns how many were added.
export async function linkShots(tripId: string, stopId: string, vantageIds: string[]): Promise<number> {
  const { data, error } = await supabase.rpc('sun_pair_link', { p_stop_id: stopId, p_vantage_ids: vantageIds });
  if (error) throw rpcError(error);
  refreshSunPlan(tripId, true);
  return typeof data === 'number' ? data : 0;
}
