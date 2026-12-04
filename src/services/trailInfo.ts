import { useEffect, useState } from 'react';
import * as FileSystem from 'expo-file-system/legacy';
import { supabase } from './supabase';

// Hike / ski stops (Phil, 26 Nov 2026: "Anything that is an all trails/hike/xc ski should get a special badge ... and a
// lil more information about how long distance and time wise roughly it is"; he picked the green Stops badge (C) and
// the profile card (3), in miles). One row per AllTrails route linked to a stop (trail_routes.stop_id, the real trip's
// stop): its length, smoothed climb, a 100-point profile and the activity (ski in the Tetons, hike in the Faroes),
// all worked out once on the server (20261126010000_trail_info). A practice copy's stop finds its route by the stop's
// name. Saved on the phone, so it shows with no signal.

export type TrailInfo = {
  id: string; name: string; stop_id: string | null; stopName: string | null;
  length_m: number; climb_m: number; loop: boolean; activity: 'ski' | 'hike';
  profile: [number, number][];   // [metres along, metres up] x 100
  ob?: boolean;                  // already made out and back (a saved copy is never doubled twice)
};

const DIR = `${FileSystem.documentDirectory}pf_cache/`;
const FILE = `${DIR}trail_info.json`;
let cache: TrailInfo[] | null = null;
let asking: Promise<TrailInfo[]> | null = null;
const subs = new Set<(v: TrailInfo[]) => void>();

// A route that doesn't come back to its start is walked or skied back the same way (Phil, 26 Nov 2026: "If it's one way,
// I have to go back ... do the full length and say out and back"): twice the length, the way back's climbs (the way
// out's descents) added, and the profile drawn out and back.
function outAndBack(t: TrailInfo): TrailInfo {
  if (t.loop || t.ob || t.profile.length < 2) return t;
  let down = 0, base = t.profile[0][1];
  for (const [, e] of t.profile) {   // drops over 3 m on the smoothed profile, as the climb was counted
    if (e < base - 3) { down += base - e; base = e; } else if (e > base) base = e;
  }
  const L = t.profile[t.profile.length - 1][0];
  const back = t.profile.slice(0, -1).reverse().map(([d, e]) => [2 * L - d, e] as [number, number]);
  return { ...t, length_m: t.length_m * 2, climb_m: t.climb_m + down, profile: [...t.profile, ...back], ob: true };
}

async function load(): Promise<TrailInfo[]> {
  if (asking) return asking;
  asking = (async () => {
    if (!cache) {
      try { cache = (JSON.parse(await FileSystem.readAsStringAsync(FILE)) as TrailInfo[]).map(outAndBack); subs.forEach(f => f(cache!)); } catch { /* none saved yet */ }
    }
    try {
      const { data, error } = await supabase.from('trail_routes')
        .select('id,name,stop_id,length_m,climb_m,closed_loop,activity,profile,stops(name)');
      if (error) throw error;
      const rows: TrailInfo[] = (data ?? []).filter((r: any) => r.stop_id).map((r: any) => outAndBack({
        id: r.id, name: r.name, stop_id: r.stop_id, stopName: r.stops?.name ?? null,
        length_m: Number(r.length_m) || 0, climb_m: Number(r.climb_m) || 0, loop: !!r.closed_loop,
        activity: r.activity === 'hike' ? 'hike' : 'ski', profile: Array.isArray(r.profile) ? r.profile : [],
      }));
      cache = rows;
      subs.forEach(f => f(rows));
      try { await FileSystem.makeDirectoryAsync(DIR, { intermediates: true }); } catch { /* there */ }
      try { await FileSystem.writeAsStringAsync(FILE, JSON.stringify(rows)); } catch { /* shown, not saved */ }
    } catch { /* no signal: the saved copy */ }
    asking = null;
    return cache ?? [];
  })();
  return asking;
}

export function useTrailInfo(): TrailInfo[] {
  const [v, setV] = useState<TrailInfo[]>(cache ?? []);
  useEffect(() => { subs.add(setV); load(); return () => { subs.delete(setV); }; }, []);
  return v;
}

// The route of a stop: linked to it, else (a practice copy, a repeat visit) one linked to a stop of the same name.
export function trailFor(list: TrailInfo[], stopIds: string[], name: string | null | undefined): TrailInfo | null {
  return list.find(t => t.stop_id && stopIds.includes(t.stop_id))
    ?? (name ? list.find(t => t.stopName && t.stopName.trim().toLowerCase() === name.trim().toLowerCase()) ?? null : null);
}

export const miles = (m: number) => { const v = m / 1609.344; return v < 10 ? v.toFixed(1).replace(/\.0$/, '') : String(Math.round(v)); };
export const feet = (m: number) => Math.round((m * 3.28084) / 10) * 10;
// Rough time on the route: about 2.5 mph (4 km/h) plus an hour per 500 m of climb on skis, per 600 m on foot.
export function trailTime(t: TrailInfo): string {
  const h = t.length_m / 4000 + t.climb_m / (t.activity === 'ski' ? 500 : 600);
  if (h < 0.75) return `~${Math.max(15, Math.round((h * 60) / 15) * 15)} min`;
  const r = Math.round(h * 2) / 2;
  return `~${String(r).replace(/\.0$/, '')} h`;
}
export const trailWord = (t: TrailInfo) => (t.activity === 'ski' ? 'Ski' : 'Hike');
export const trailIcon = (t: TrailInfo) => (t.activity === 'ski' ? 'ski-cross-country' : 'hiking');
// "9.2 mi loop · ~4 h"
export const trailLine = (t: TrailInfo) => `${miles(t.length_m)} mi${t.loop ? ' loop' : ' out & back'} · ${trailTime(t)}`;
// The Stops page card (sweep 2, C-4: "Ski 3.8 mi loop · ~2 h" over "4 shots · 6h 40m" read as two lengths of one
// outing): the route and its own time named, "3.8 mi loop · ski ~2 h"; the card's stay then says "planned".
export const trailSpan = (t: TrailInfo) => `${miles(t.length_m)} mi${t.loop ? ' loop' : ' out & back'} · ${t.activity === 'ski' ? 'ski' : 'hike'} ${trailTime(t)}`;
