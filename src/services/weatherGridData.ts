import { useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import type { GridReply } from './weatherGrid';
import { errText, NO_SIGNAL_TEXT } from '../utils/errText';

// The weather grid's reply (RPC t_weather_grid, read only), the last one kept on the phone per trip for no signal.
export type SavedGrid = { at: string; reply: GridReply };
// Why an ask got no answer (finding R1-14: a server error is not "no signal"): offline = no signal or a timeout,
// none = the server answered with no weather for the trip, error = anything else.
export type GridFail = 'offline' | 'none' | 'error';
const failed = (kind: GridFail, e?: unknown) => Object.assign(new Error(e ? errText(e) : kind), { kind });
const KEY = (tripId: string) => `wgrid:${tripId}`;
const CALL_MS = 12_000;

export async function savedGrid(tripId: string): Promise<SavedGrid | null> {
  try {
    const v = await AsyncStorage.getItem(KEY(tripId));
    const x = v ? (JSON.parse(v) as SavedGrid) : null;
    return x && x.reply && Array.isArray(x.reply.days) ? x : null;
  } catch { return null; }
}

// Asks the server (today and the next 2 trip days; the server keeps to the trip's own dates) and saves the answer.
// Throws when there is no answer (no signal, timeout, error): the screen then shows the saved copy.
export async function fetchGrid(tripId: string, days = 3): Promise<SavedGrid> {
  const call = supabase.rpc('t_weather_grid', { p_trip: tripId, p_days: days });
  const timeout = new Promise<never>((_, rej) => setTimeout(() => rej(new Error('timeout')), CALL_MS));
  let data: any, error: any;
  try {
    ({ data, error } = await Promise.race([call, timeout]) as { data: any; error: any });
  } catch (e) {
    throw failed('offline', e);   // the request never got an answer (timeout, no network)
  }
  if (error) throw failed(errText(error) === NO_SIGNAL_TEXT ? 'offline' : 'error', error);
  if (!data || !Array.isArray(data.days)) throw failed('none');
  const x: SavedGrid = { at: new Date().toISOString(), reply: data as GridReply };
  AsyncStorage.setItem(KEY(tripId), JSON.stringify(x)).catch(() => {});
  return x;
}

// Does T plan this trip (RPC planner_t_trip)? The last answer is kept on the phone so the trip page's weather button
// also shows with no signal; a failed call never turns it off.
const T_KEY = (tripId: string) => `usesT:${tripId}`;
export function useTPlans(tripId: string | null | undefined): boolean {
  const [on, setOn] = useState(false);
  useEffect(() => {
    if (!tripId) { setOn(false); return; }
    let live = true;
    AsyncStorage.getItem(T_KEY(tripId)).then(v => { if (live && v === '1') setOn(true); }).catch(() => {});
    supabase.rpc('planner_t_trip', { p_trip: tripId }).then(({ data, error }) => {
      if (error || !live) return;
      setOn(!!data);
      AsyncStorage.setItem(T_KEY(tripId), data ? '1' : '0').catch(() => {});
    });
    return () => { live = false; };
  }, [tripId]);
  return on;
}
