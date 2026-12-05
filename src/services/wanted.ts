// "Wanted, not today" (TEST app, Phil 5 Dec 2026): the rated stops an Accept took off their day, for the bottom of
// today's page and the Stops page. The rule is pure (services/wantedPure). Read only, from the trip as the phone holds it
// (its aside list is saved with the offline copy) and the trip's one settings store (saved on the phone too).
import { useEffect, useMemo, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { useTripSettings } from './stopsPage';
import { wantedStops } from './wantedPure';

export type WantedItem = { stop: any; tier: string; leftDate: string | null };

// The day each stop was last seen on, kept on the phone per trip (stop id -> day id), so a card can say which day T left
// it off: Accept keeps no old day the app can read (solver_applies is closed to the app). Day ids, not dates: a practice
// trip's round moves its days' dates and keeps their ids. A stop never seen on a day here has no day to name.
const KEY = (tripId: string) => `pf_last_day_${tripId}`;
const memory: Record<string, Record<string, string>> = {};

export function useLastDays(tripId: string | null | undefined, tripData: any): Record<string, string> {
  const [map, setMap] = useState<Record<string, string>>(tripId ? memory[tripId] ?? {} : {});
  useEffect(() => {
    if (!tripId || tripData?.trip?.id !== tripId) return;
    let alive = true;
    (async () => {
      let saved = memory[tripId];
      if (!saved) {
        try { const v = await AsyncStorage.getItem(KEY(tripId)); saved = v ? JSON.parse(v) : {}; } catch { saved = {}; }
      }
      const next: Record<string, string> = { ...(saved ?? {}) };
      let changed = false;
      for (const d of tripData?.days ?? []) for (const s of d?.stops ?? []) {
        if (s?.id && d?.id && next[s.id] !== d.id) { next[s.id] = d.id; changed = true; }
      }
      memory[tripId] = next;
      if (changed) AsyncStorage.setItem(KEY(tripId), JSON.stringify(next)).catch(() => {});
      if (alive) setMap(next);
    })();
    return () => { alive = false; };
  }, [tripId, tripData]);
  return map;
}

// The wanted stops of the trip (one per place, highest tier first), with the day each was last seen on.
// today = the trip's own date, nowMin = the trip's clock (a visit today already over does not hide its place).
// on = false asks nothing (the main app).
export function useWanted(tripId: string | null | undefined, tripData: any, today: string, on = true, nowMin: number | null = null): WantedItem[] {
  const { settings } = useTripSettings(on ? tripId : null);
  const lastDays = useLastDays(on ? tripId : null, tripData);
  return useMemo(() => {
    if (!on || !tripData) return [];
    const dateOf = new Map<string, string>((tripData?.days ?? []).filter((d: any) => d?.id && d?.date).map((d: any) => [d.id, d.date]));
    return wantedStops(tripData, settings, today, null, nowMin).map(s => ({
      stop: s, tier: settings.get(s.id)?.tier ?? '', leftDate: dateOf.get(lastDays[s.id]) ?? null,
    }));
  }, [on, tripData, settings, today, nowMin, lastDays]);
}
