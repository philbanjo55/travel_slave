import { useEffect, useMemo, useState } from 'react';
import { useIsFocused } from '@react-navigation/native';
import { ShotStatus, TripSetting } from './planner';
import { onTripSettingsChange, savedTripSettings, tripSettingsRows } from './tripSettings';
import { useSunPlan } from './sunPlan';
import { framingOf, framingsOf, useShotSaves } from './shotSaves';
import { stopPagePhotos } from '../utils/photoGroups';
import type { Pair } from '../utils/sunEngine';
import { placeLength, TripNow } from './placeLength';
import { useTripClock } from './tripClock';
import { wantedStops } from './wantedPure';
import { OPTION3_UI } from '../utils/variant';

// The trip page's Stops view (TEST app, Phil 15-16 Nov 2026, design "FINAL"): every rated place of the trip once,
// grouped by rank, with its first photo, how many of its shots are framed and what is left to shoot. Read only:
// the trip as the app holds it (phone cache included), the stops' settings (saved on the phone for no signal) and
// the trip's sun plan (its own saved copy). Nothing here writes to the server.

// The rank groups and their counts are pure (stopsTally, tested in tools/sense_sweep2).
import { RANKS, rankIndex, rankGroups as rankGroupsOf, tallyText as tallyOf, TallyGroup } from './stopsTally';
export { RANKS };

export type Place = {
  key: string;
  name: string;
  tier: string;
  status: ShotStatus;           // null = not shot yet, 'got' = could do better, 'nailed'
  stopId: string;               // the place's first visit (the card opens it)
  dayId: string;
  photo: any | null;            // the first photo the stop page shows
  shots: number;
  framed: number;
  takes: number;                // every framing of every shot (a shot not framed yet counts once): the card's "6 shots"
  shotsKnown: boolean;          // false until the sun plan (or its saved copy) is in
  minutes: number | null;       // the length of the next visit still ahead (trip time), else the last visit's
  lengthText: string | null;    // "45 min", or "2 visits: 30-45 min" when the visits ahead differ (walk-through X8)
  stopIds: string[];            // every visit of the place (the Stops page marks set all of them)
  over: boolean;                // every visit is over in trip time (false when 'now' is not known)
  checked: boolean;             // green: reviewed, good to go (stops.checked)
  review: boolean;              // yellow: working on it (stops.review)
};
export type RankGroup = TallyGroup<Place>;
export const rankGroups = (places: Place[]): RankGroup[] => rankGroupsOf(places);
export const tallyText = (g: RankGroup): string => tallyOf(g);

// Same place = the same name (parity Q-18, 2 Dec 2026): the server mirrors tiers and marks between visits by name only
// (stop_place_key), so the Stops page joins visits the same way; a photo group shares photos, not marks.
const nameKey = (n: any) => String(n ?? '').trim().toLowerCase();

// wanted (TEST app, "Wanted, not today", Phil 5 Dec 2026): rated stops an Accept took off their day (services/wantedPure);
// they are listed in their tier like any other place (no day: dayId '', the stop page opens them from the aside list).
// Other stops on no day (Phil's own set-asides: no tier) stay out.
export function tripPlaces(tripData: any, settings: Map<string, TripSetting>, pairsOf: (stopId: string) => Pair[] | null,
                           now: TripNow | null = null, wanted: any[] = []): Place[] {
  const visits: { s: any; dayId: string; date: string | null; tier: string; status: ShotStatus; off?: boolean }[] = [];
  for (const d of tripData?.days ?? []) {
    for (const s of d?.stops ?? []) {
      if (!s?.id || !d?.id || s.shot_type === 'logistics') continue;
      const set = settings.get(s.id);
      if (!set?.tier) continue;
      visits.push({ s, dayId: d.id, date: d.date ?? null, tier: set.tier, status: set.shot_status ?? null });
    }
  }
  for (const s of wanted) {
    const set = settings.get(s?.id);
    if (!s?.id || !set?.tier) continue;
    visits.push({ s, dayId: '', date: null, tier: set.tier, status: set.shot_status ?? null, off: true });
  }
  // Join visits of the same name (trip order kept).
  const groups = new Map<string, typeof visits>();
  for (const v of visits) { const k = nameKey(v.s.name) || v.s.id; groups.set(k, [...(groups.get(k) ?? []), v]); }

  const out: Place[] = [];
  for (const g of groups.values()) {
    const first = g[0];   // trip order
    const tier = g.map(v => v.tier).sort((a, b) => rankIndex(a) - rankIndex(b))[0];
    const status: ShotStatus = g.some(v => v.status === 'nailed') ? 'nailed' : g.some(v => v.status === 'got') ? 'got' : null;
    let photo: any = null;
    for (const v of g) { photo = stopPagePhotos(tripData, v.s.id)[0] ?? null; if (photo) break; }
    const seen = new Map<string, Pair>();
    let known = false;
    for (const v of g) {
      const ps = pairsOf(v.s.id);
      // a stop on no day counts only once the sun plan lists it (trip_sun_plan_off_day): before that its shots are not known
      if (v.off && !ps?.length) continue;
      if (ps) known = true;
      for (const p of ps ?? []) if (p?.vantage_id && !seen.has(p.vantage_id)) seen.set(p.vantage_id, p);
    }
    const pairs = [...seen.values()];
    const len = placeLength(g.map(v => ({ date: v.date, time_label: v.s.time_label, minutes: v.s.duration_minutes ?? null })), now);
    out.push({
      key: first.s.id, name: first.s.name ?? '', tier, status, stopId: first.s.id, dayId: first.dayId, photo,
      shots: pairs.length, framed: pairs.filter(p => !!framingOf(p)).length, shotsKnown: known,
      takes: pairs.reduce((n, p) => n + Math.max(1, framingsOf(p).length), 0),
      minutes: len.minutes, lengthText: len.text,
      stopIds: g.map(v => v.s.id),
      over: !!now && len.ahead === 0,
      checked: g.some(v => !!v.s.checked), review: !g.some(v => !!v.s.checked) && g.some(v => !!v.s.review),
    });
  }
  return out;
}

// The trip's stop settings (tier, shot status): the trip's ONE settings store (services/tripSettings, parity Q-06), the
// same copy the trip page reads: the copy saved on the phone at once, then the server's (asked on focus when the store's
// copy is 20 s old or more), and again whenever any screen writes a setting or a mark.
const memory: Record<string, TripSetting[]> = {};

export function useTripSettings(tripId: string | null | undefined): { settings: Map<string, TripSetting>; ready: boolean } {
  const [rows, setRows] = useState<TripSetting[] | null>(tripId ? memory[tripId] ?? null : null);
  const focused = useIsFocused();
  const [changes, setChanges] = useState(0);
  useEffect(() => onTripSettingsChange(() => setChanges(n => n + 1)), []);
  useEffect(() => {
    if (!tripId || !focused) return;
    let alive = true;
    const put = (r: TripSetting[] | null) => { if (r && alive) { memory[tripId] = r; setRows(r); } };
    // every reader that mounted before the first copy landed gets it too (not only the first one; the others used to wait
    // for the server read to fail before showing the phone's copy)
    if (!memory[tripId]) savedTripSettings(tripId).then(r => put(memory[tripId] ?? r)).catch(() => {});
    tripSettingsRows(tripId, 20_000).then(put).catch(() => {});
    return () => { alive = false; };
  }, [tripId, focused, changes]);
  // one Map per settings read, not per render (the wanted list and the Stops page key their memos on it)
  const settings = useMemo(() => new Map((rows ?? []).map(r => [r.stop_id, r])), [rows]);
  return { settings, ready: rows != null };
}

// Everything the Stops view shows for a trip.
export function useTripPlaces(tripId: string | null | undefined, tripData: any): { groups: RankGroup[]; count: number; ready: boolean } {
  const { settings, ready } = useTripSettings(tripId);
  const plan = useSunPlan(tripId);
  const clock = useTripClock(tripData?.trip?.timezone ?? null);
  useShotSaves();   // a framing saved on this phone shows at once
  const pairsOf = (id: string) => {
    if (!plan) return null;
    const s = plan.stops?.[id];
    return Array.isArray(s?.pairs) ? s!.pairs : [];
  };
  const wanted = OPTION3_UI ? wantedStops(tripData, settings, clock.date, null, clock.min) : [];
  const places = tripPlaces(tripData, settings, pairsOf, { date: clock.date, min: clock.min }, wanted);
  return { groups: rankGroups(places), count: places.length, ready };
}
