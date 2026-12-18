// One stop's planner settings and shots for the stop page (new-look T card, SettingsEditor, old Planner section), with a
// phone copy for no signal (offline bug, Dec 2026: three checkers found a rated stop's page read "Not rated", no tier,
// "Not shot yet" and no starred shot with no signal, because these screens read only solver-actions stop_settings and
// swallowed the error, while the trip page and the Stops page already read the trip's saved settings).
// Rules: the server's answer always wins and is saved on the phone (setting + shot list); until it comes, or when it
// fails, the phone's copy stands in: the trip's saved row for this stop (services/tripSettings: tier, light, fog, star
// id, mark; refreshed by the trip page each minute) over this stop's own last answer, which also gives the shot names so
// the star shows. Nothing known = null (the screens show nothing, never "Not rated").
import { useCallback, useEffect, useRef, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { StopSettings, StopShot, fetchStopSettings } from './planner';
import { savedTripSettings } from './tripSettings';

export type StopSettingsRead = { setting: StopSettings | null; shots: StopShot[] };
const KEY = (stopId: string) => `pf_stop_settings_${stopId}`;

function savePhone(stopId: string, r: StopSettingsRead) {
  AsyncStorage.setItem(KEY(stopId), JSON.stringify(r)).catch(e => console.warn('[stopSettings] phone copy not saved', e));
}

// The phone's copy for one stop: null when nothing at all is saved.
export async function savedStopSettings(stopId: string, tripId?: string | null): Promise<StopSettingsRead | null> {
  let own: StopSettingsRead | null = null;
  try { const v = await AsyncStorage.getItem(KEY(stopId)); own = v ? JSON.parse(v) : null; } catch { own = null; }
  let row: any = null;
  if (tripId) {
    const rows = await savedTripSettings(tripId).catch(() => null);
    row = rows?.find(r => r.stop_id === stopId) ?? null;
  }
  if (!own && !row) return null;
  const base: Partial<StopSettings> = own?.setting ?? {};
  const setting: StopSettings | null = row ? {
    ...base,
    tier: row.tier ?? null, light_wanted: row.light_wanted ?? null, fog_wanted: row.fog_wanted ?? null,
    needs_peaks: row.needs_peaks ?? null, star_vantage_id: row.star_vantage_id ?? null,
    shot_status: row.shot_status ?? null, source: row.source ?? base.source ?? 'phil',
  } : own?.setting ?? null;
  return { setting, shots: Array.isArray(own?.shots) ? own!.shots : [] };
}

// The stop's settings and shots: the server, saved on the phone; the phone's copy meanwhile or when the server fails.
// offline = what is shown came from the phone (the server did not answer).
export function useStopSettings(stopId: string, tripId?: string | null) {
  const [read, setRead] = useState<StopSettingsRead | null>(null);
  const [offline, setOffline] = useState(false);
  const fromServer = useRef(false);
  useEffect(() => {
    let alive = true;
    fromServer.current = false;
    setRead(null); setOffline(false);
    savedStopSettings(stopId, tripId).then(s => { if (alive && s && !fromServer.current) setRead(s); });
    fetchStopSettings(stopId).then(r => {
      if (!alive) return;
      fromServer.current = true;
      const v = { setting: r.setting, shots: r.shots ?? [] };
      setRead(v); setOffline(false); savePhone(stopId, v);
    }).catch(() => {
      if (!alive || fromServer.current) return;
      setOffline(true);
      // the saved copy may not have been read yet: make sure it is shown
      savedStopSettings(stopId, tripId).then(s => { if (alive && s && !fromServer.current) setRead(s); });
    });
    return () => { alive = false; };
  }, [stopId, tripId]);
  // a setting saved on the server (an answer of set_settings / mark_shot): shown and kept on the phone
  const setSetting = useCallback((s: StopSettings | null) => {
    setRead(prev => {
      const v = { setting: s, shots: prev?.shots ?? [] };
      if (s) savePhone(stopId, v);
      return v;
    });
  }, [stopId]);
  return { setting: read?.setting ?? null, shots: read?.shots ?? [], known: read != null, offline, setSetting };
}
