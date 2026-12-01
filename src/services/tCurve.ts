import { useEffect, useRef, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
export { bestInStay } from './stopPagePure';

// T's own chance curve for one stop on one date (planner look round 2, Phil 28 Nov 2026): RPC t_stop_curve(p_stop, p_date)
// reads T's newest build for that day (forecast, morning, camera look or re-plan now) and gives, per 15 minutes, the
// average shot value (pct 0-100) and how many of the weather versions call it good. null = past the forecast (no build).
export type TSlot = { t: string; pct: number; good: number; of: number };
// calibrated: pct is T's chance (the number the stop cards show; 70 = Good bet), else the raw average value (60 = good).
export type TCurve = { kind: string; made: string; slots: TSlot[]; calibrated?: boolean } | null;
// 28 Nov 2026 audit: the chart plots the same number as the cards. The RPC sends chance beside pct; it becomes pct here.
function onChance(v: any): TCurve {
  if (!v || !Array.isArray(v.slots)) return (v ?? null) as TCurve;
  const cal = v.slots.length > 0 && v.slots.every((x: any) => typeof x.chance === 'number');
  return { ...v, calibrated: cal, slots: cal ? v.slots.map((x: any) => ({ t: x.t, pct: x.chance, good: x.good, of: x.of })) : v.slots };
}

const KEY = (stop: string, date: string) => `tcurve:${stop}:${date}`;
const mem = new Map<string, { at: number; v: TCurve }>();

export async function fetchTCurve(stopId: string, date: string): Promise<TCurve> {
  const k = KEY(stopId, date);
  const hit = mem.get(k);
  if (hit && Date.now() - hit.at < 5 * 60_000) return hit.v;
  try {
    const { data, error } = await supabase.rpc('t_stop_curve', { p_stop: stopId, p_date: date });
    if (error) throw error;
    const v = onChance(data);
    mem.set(k, { at: Date.now(), v });
    AsyncStorage.setItem(k, JSON.stringify(v)).catch(() => {});
    return v;
  } catch (e) {
    // No signal: the copy saved on the phone (undefined = never saved, shown as loading failed).
    const saved = await AsyncStorage.getItem(k).catch(() => null);
    if (saved != null) return JSON.parse(saved) as TCurve;
    throw e;
  }
}

// undefined while loading, null = no forecast that day, false = couldn't be read (no signal and nothing saved).
// rev = T's newest plan for the day shown: when it changes (a re-plan finished) the curves are read again, not from
// the 5-minute copy (28 Nov 2026 audit: the chart could lag a re-plan by 5 min).
export function useTCurves(stopId: string | null | undefined, dates: string[], rev?: string | null): Map<string, TCurve | false | undefined> {
  const [m, setM] = useState<Map<string, TCurve | false | undefined>>(new Map());
  const key = `${stopId}|${dates.join(',')}`;
  const lastRev = useRef<string | null | undefined>(rev);
  useEffect(() => {
    if (!stopId || !dates.length) return;
    if (lastRev.current !== rev) { if (lastRev.current != null) dates.forEach(d => mem.delete(KEY(stopId, d))); lastRev.current = rev; }
    let alive = true;
    dates.forEach(d => {
      fetchTCurve(stopId, d).then(v => { if (alive) setM(prev => new Map(prev).set(d, v)); })
        .catch(() => { if (alive) setM(prev => new Map(prev).set(d, false)); });
    });
    return () => { alive = false; };
  }, [key, rev]);
  return m;
}

// The best window: the run of slots around the highest value that stay within 1 point of it.
export function bestWindow(slots: TSlot[]): [number, number] | null {
  if (!slots.length) return null;
  let top = 0;
  slots.forEach((s, i) => { if (s.pct > slots[top].pct) top = i; });
  if (slots[top].pct <= 0) return null;
  let a = top, b = top;
  while (a > 0 && slots[a - 1].pct >= slots[top].pct - 1) a--;
  while (b < slots.length - 1 && slots[b + 1].pct >= slots[top].pct - 1) b++;
  return [a, b];
}

// ---- The stop page's chart from the day's sky (walk-through S3 / S4 / X1, 1 Dec 2026) ----------------------------
// The stop page plotted t_stop_curve: T's calibrated GOOD-SHOT chance per 15 min, a different number from the one the
// stop cards show (the peaks-out CHANCE), so the page read "not scored yet" or "Skip" beside the card's 33%. And the
// RPC answers per stop row: T's build scores one entry of a place, so another entry of it (Jenny Lake on Tue, Phil's
// own row of a once-only outing) got null and the page said "Typical light only: no forecast for this day yet" on a
// day that had a forecast. The chart now plots the day's sky (RPC t_day_sky): per 15 min the chance the peaks are out
// and how many of T's sources say so. It is the same number the cards show (plannerWords oneChance) and the same for
// every stop of the trip that day (one forecast cell). null = no forecast build that day.
export async function fetchSkyCurve(tripId: string, date: string): Promise<TCurve> {
  const k = `tsky:${tripId}:${date}`;
  const hit = mem.get(k);
  if (hit && Date.now() - hit.at < 5 * 60_000) return hit.v;
  try {
    const { data, error } = await supabase.rpc('t_day_sky', { p_trip: tripId, p_date: date });
    if (error) throw error;
    const d: any = data;
    const v: TCurve = d && Array.isArray(d.slots) && d.slots.length
      ? { kind: 'sky', made: d.made, calibrated: true,
          slots: d.slots.filter((s: any) => typeof s?.out === 'number').map((s: any) => ({ t: s.t, pct: Math.round(s.out), good: s.n ?? 0, of: s.of ?? d.of ?? 0 })) }
      : null;
    mem.set(k, { at: Date.now(), v });
    AsyncStorage.setItem(k, JSON.stringify(v)).catch(() => {});
    return v;
  } catch (e) {
    const saved = await AsyncStorage.getItem(k).catch(() => null);
    if (saved != null) return JSON.parse(saved) as TCurve;
    throw e;
  }
}
// undefined while loading, null = no forecast that day, false = couldn't be read. rev: read again when T re-plans.
export function useSkyCurves(tripId: string | null | undefined, dates: string[], rev?: string | null): Map<string, TCurve | false | undefined> {
  const [m, setM] = useState<Map<string, TCurve | false | undefined>>(new Map());
  const key = `${tripId}|${dates.join(',')}`;
  const lastRev = useRef<string | null | undefined>(rev);
  useEffect(() => {
    if (!tripId || !dates.length) return;
    if (lastRev.current !== rev) { if (lastRev.current != null) dates.forEach(d => mem.delete(`tsky:${tripId}:${d}`)); lastRev.current = rev; }
    let alive = true;
    dates.forEach(d => {
      fetchSkyCurve(tripId, d).then(v => { if (alive) setM(prev => new Map(prev).set(d, v)); })
        .catch(() => { if (alive) setM(prev => new Map(prev).set(d, false)); });
    });
    return () => { alive = false; };
  }, [key, rev]);
  return m;
}
