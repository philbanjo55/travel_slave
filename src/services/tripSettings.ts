// ONE store per trip for every stop's settings and mark (tier, light, shot mark ...): the trip page (planner tiers, Nailed /
// Go back on the cards), the Stops page and every screen that only needs the trip's list read it here (parity Q-06, Phil
// 2 Dec 2026). Before, the planner kept its own 10-minute copy (cleared by forgetTiers) and the Stops page another (its own
// memory and phone copy, asked at most every 20 s, never cleared), so a stop marked Nailed on its page showed Nailed on the
// trip page and not yet on the Stops page.
// Rules: a good read is kept in memory and saved on the phone; a read that fails is never kept (the saved copy stands in,
// else null: the caller keeps what it shows); every write of a setting or mark anywhere in the app (services/planner
// markShot, saveStopSettings, confirm_all, Accept) drops the memory copy and tells every reader, which reads again.
import AsyncStorage from '@react-native-async-storage/async-storage';
import { TripSetting, fetchTripSettings, onSettingsWritten } from './planner';

const KEY = (tripId: string) => `pf_trip_tiers_${tripId}`;
const cache = new Map<string, { at: number; rows: Promise<TripSetting[] | null> }>();
const listeners = new Set<() => void>();
const lastRead = new Map<string, string>();

// The trip's settings: the memory copy when it is younger than maxAgeMs, else the server (saved on the phone), else the
// phone's saved copy (no signal), else null.
export function tripSettingsRows(tripId: string, maxAgeMs = 10 * 60_000): Promise<TripSetting[] | null> {
  const hit = cache.get(tripId);
  if (hit && Date.now() - hit.at < maxAgeMs) return hit.rows;
  const rows: Promise<TripSetting[] | null> = fetchTripSettings(tripId).then(r => {
    const j = JSON.stringify(r);
    AsyncStorage.setItem(KEY(tripId), j).catch(e => console.warn('[tripSettings] phone copy not saved', e));
    // a read that brings something new: every reader shows it (the Stops page asks on focus, the trip page each minute)
    const before = lastRead.get(tripId);
    lastRead.set(tripId, j);
    if (before != null && before !== j) listeners.forEach(f => f());
    return r;
  }).catch(async () => {
    if (cache.get(tripId)?.rows === rows) cache.delete(tripId);
    return savedTripSettings(tripId);
  });
  cache.set(tripId, { at: Date.now(), rows });
  return rows;
}

// The copy saved on the phone (no network).
export async function savedTripSettings(tripId: string): Promise<TripSetting[] | null> {
  try { const v = await AsyncStorage.getItem(KEY(tripId)); return v ? (JSON.parse(v) as TripSetting[]) : null; } catch { return null; }
}

// Drop the memory copy and tell every reader to read again.
export function forgetTripSettings() { cache.clear(); listeners.forEach(f => f()); }
export function onTripSettingsChange(f: () => void): () => void { listeners.add(f); return () => { listeners.delete(f); }; }

// Any write of a setting or mark, from any screen.
onSettingsWritten(forgetTripSettings);
