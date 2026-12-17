import { useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import { StreakAnswer, StreakShown, streakShown } from './streakPure';

// "Streak on the range" (TEST app, Phil 17 Dec 2026, backlog #49): one shared answer per trip from RPC t_streak_now,
// re-read with the planning poll (services/planningStatus refresh: every minute while the trip page is open, every 10 s
// while T is busy) and saved on the phone. Offline the saved answer shows with its time, never one older than 2 h
// (streakPure STREAK_MAX_MS). Display only: T is not changed.
type Entry = { ans: StreakAnswer | null; fresh: boolean; loaded: boolean; reading?: boolean };
const entries = new Map<string, Entry>();
const listeners = new Map<string, Set<() => void>>();
const KEY = (tripId: string) => `pf_streak:${tripId}`;
const entry = (tripId: string): Entry => {
  let e = entries.get(tripId);
  if (!e) { e = { ans: null, fresh: false, loaded: false }; entries.set(tripId, e); }
  return e;
};
const emit = (tripId: string) => listeners.get(tripId)?.forEach(f => f());

async function loadSaved(tripId: string) {
  const e = entry(tripId);
  if (e.loaded) return;
  e.loaded = true;
  try {
    const raw = await AsyncStorage.getItem(KEY(tripId));
    if (raw && !e.ans) { e.ans = JSON.parse(raw); e.fresh = false; emit(tripId); }
  } catch { /* nothing saved */ }
}

// Called by the planning poll (and once when a screen first asks). A failed read keeps the saved answer, marked not fresh.
export async function refreshStreak(tripId: string) {
  const e = entry(tripId);
  if (e.reading) return;
  e.reading = true;
  await loadSaved(tripId);
  try {
    const { data, error } = await supabase.rpc('t_streak_now', { p_trip: tripId });
    if (error || !data || typeof data !== 'object') throw error ?? new Error('no answer');
    e.ans = data as StreakAnswer;
    e.fresh = true;
    try { await AsyncStorage.setItem(KEY(tripId), JSON.stringify(e.ans)); } catch { /* shown, not saved */ }
  } catch {
    e.fresh = false;
  } finally {
    e.reading = false;
  }
  emit(tripId);
}

export function streakNow(tripId: string | null | undefined, now = Date.now()): StreakShown | null {
  if (!tripId) return null;
  const e = entry(tripId);
  return streakShown(e.ans, e.fresh, now);
}

// The trip page asks once; the cards get the answer as a prop. Re-renders on every new answer and each minute (a saved
// warning goes when its 2 h are up).
export function useStreak(tripId: string | null | undefined): StreakShown | null {
  const [, setTick] = useState(0);
  useEffect(() => {
    if (!tripId) return;
    const f = () => setTick(n => n + 1);
    let set = listeners.get(tripId);
    if (!set) { set = new Set(); listeners.set(tripId, set); }
    set.add(f);
    const e = entry(tripId);
    if (!e.fresh) refreshStreak(tripId); else loadSaved(tripId);
    const t = setInterval(f, 60_000);
    return () => { set!.delete(f); clearInterval(t); };
  }, [tripId]);
  return streakNow(tripId);
}
