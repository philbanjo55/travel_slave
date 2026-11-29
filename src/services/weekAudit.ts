import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { supabase } from './supabase';

// Week audit (Phil, 28 Nov 2026: "We should make an audit system ... that checks all are scheduled"): every rated
// place still wanted that is nowhere in the week Accept would apply (RPC t_week_audit, read only, ~0.15 s).
// Asked afresh whenever T's plan changes (key) and when the app comes back; kept per trip for the session so the
// line does not blink. No signal = the last answer stays.
export type WeekMissing = { place: string; tier: string | null; your_days: string[] };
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
