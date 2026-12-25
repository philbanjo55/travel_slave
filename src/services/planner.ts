// Solver data for the TEST app's Planner. Plans and stop settings are read
// straight from Supabase (read-only policies); everything that writes or
// needs a signed webcam URL goes through the solver-actions edge function.
import { AppState } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import { VERDICT_TEXT, countText, expShots, isLightOnly, oneChance, peaksWords, placesOf, verdictOf, withChance } from './plannerWords';
import { peaksWords as cameraWords, UNREADABLE } from './cameraAge';

const ACTIONS_URL = 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/solver-actions';

export type PlanVisit = {
  date: string; trip_date: string | null; stop_id: string; name: string; booked: boolean;
  arrive?: string; start: string | null; end?: string; wait_min?: number; drive_min?: number;
  value?: number; p_good?: number | null; peak_at?: string; light?: string | null; rated?: boolean;
  // Chance the peaks are out at the visit's best moment (solver-replay, 30 Nov 2026); missing on fine-under-cloud stops.
  peaks?: number;
  best?: { start: string; value: number; p_good: number; peak_at?: string } | null;
  // Already over when a live re-plan was made (solver-replay v75): shown as done, not as a chance.
  done?: boolean;
  // Set by plannerWords oneChance (the one CHANCE number, 1 Dec 2026): p_good is the shown chance (peaks out);
  // p_raw / p_calib are T's own good-shot numbers; dark = the whole stay is before sunrise / after sunset.
  p_raw?: number | null; p_calib?: number | null; p_src?: string; dark?: 'before sunrise' | 'after sunset';
};
// Two visits in a row to the same place on the same day are one longer stay (T uses two of a place's entries back to
// back when it wants about two hours there: Oxbow Bend 9:00 and 10:15 on Teton Live, 12 Nov 2026). Display only:
// the stored plan keeps both entries. The joined row keeps the first start, the last end and the better chance.
export function joinRepeats(visits: PlanVisit[]): PlanVisit[] {
  const out: PlanVisit[] = [];
  for (const v of visits) {
    const last = out[out.length - 1];
    const sameDay = last && (last.trip_date ?? last.date) === (v.trip_date ?? v.date);
    if (last && sameDay && last.name === v.name && !last.booked && !v.booked && !last.done && !v.done) {
      out[out.length - 1] = {
        ...last,
        end: v.end ?? last.end,
        p_good: Math.max(last.p_good ?? 0, v.p_good ?? 0) || (last.p_good ?? v.p_good),
        value: Math.max(last.value ?? 0, v.value ?? 0) || (last.value ?? v.value),
        peak_at: (v.p_good ?? 0) > (last.p_good ?? 0) ? v.peak_at ?? last.peak_at : last.peak_at,
        peaks: (v.p_good ?? 0) > (last.p_good ?? 0) ? v.peaks ?? last.peaks : last.peaks ?? v.peaks,
        // dark only when both parts are (a stay that reaches daylight is not a dark stay)
        dark: last.dark && v.dark ? last.dark : undefined,
      };
    } else out.push(v);
  }
  return out;
}

export type Plan = {
  rank: number; objective: number; mean: number; cvar11: number;
  drive_minutes: number | null; long_leg_minutes: number | null; note: string | null; visits: PlanVisit[];
};
export type RunDay = { date: string; trip_date: string | null; light_only?: boolean; start_hotel?: string; end_hotel?: string };
export type PlanRun = { id: string; created_at: string; plan_date: string; params: any; stats: any };
export type RunMode = 'forecast' | 'light' | 'preview';

export type CameraFrame = {
  camera: { code: string; name: string; island: string; lat: number; lng: number; image_url: string; live_url?: string; live_time?: string | null; distance_km: number | null; tz?: string | null;
    // the trip's stop the distance is from (solver-actions frames {trip_id}; sweep 2, C-13)
    near_stop?: string | null };
  frame: null | {
    // taken_at: the camera's own time when known, else when it was fetched
    // (captured_at is only the hourly slot).
    id: string; captured_at: string; taken_at?: string; url: string | null; label: string | null; hills_visible: boolean | null;
    peaks?: string | null;  // the three-way answer of the valley cameras (#62), absent from an older server
    cloud_on_hills: string | null; sun_on_land: boolean | null; label_note: string | null;
    label_model: string | null; label_error: string | null; phil_label: string | null;
  };
};

export async function solverAction<T = any>(body: Record<string, any>): Promise<T> {
  // A weak signal must not hang the planner screens for ever: give up after 20 s.
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 20_000);
  let r: Response;
  try {
    r = await fetch(ACTIONS_URL, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: ctl.signal,
    });
  } catch (e: any) {
    throw new Error(ctl.signal.aborted ? 'No answer from T (weak signal?)' : String(e?.message ?? e));
  } finally { clearTimeout(timer); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.ok === false) throw new Error(j.error ?? `HTTP ${r.status}`);
  return j as T;
}

// Which kind of plan a run is, for one trip day.
export function runMode(run: PlanRun): RunMode {
  const d: RunDay | undefined = run.stats?.days?.[0];
  if (d?.light_only) return 'light';
  if (d?.trip_date && d.date !== d.trip_date) return 'preview';
  return 'forecast';
}

// The trip's own time zone on a run (parity Q-17, 2 Dec 2026): every screen reads times and today through the run's
// params.tz, so the loaders put the trip's zone there (trips.timezone), and the run's own zone stands only when the trip
// has none. The two are the same on every trip today (America/Denver, Atlantic/Faroe); this keeps them one source.
export function withTripTz<R extends PlanRun | null | undefined>(run: R, tz: string | null | undefined): R {
  if (!run || !tz || run.params?.tz === tz) return run;
  return { ...run, params: { ...(run.params ?? {}), tz } } as R;
}

export function runTripDate(run: PlanRun): string | null {
  const d: RunDay | undefined = run.stats?.days?.[0];
  return d?.trip_date ?? null;
}

// Planner T (Phil, 31 Oct 2026: T only): when T has planned a trip, the app shows only
// T's plans; the old planner keeps running in the background for the comparison.
export const isT = (r: PlanRun) => r.stats?.planner === 'T';

// Does T plan this trip (planner_t_trips)? Then "Plan again" runs T, never the old planner.
export async function usesT(tripId: string): Promise<boolean> {
  const { data, error } = await supabase.rpc('planner_t_trip', { p_trip: tripId });
  return !error && !!data;
}

// Plan again with T: a new week draft from tomorrow (one started in the last 2 min is reused).
export async function replanT(tripId: string): Promise<string> {
  const { data, error } = await supabase.rpc('planner_t_replan', { p_trip: tripId });
  if (error) throw error;
  if (!data?.ok) throw new Error(data?.error ?? 'T could not start');
  return data.since as string;
}

// Re-plan now (Phil, 5 Nov 2026): T re-plans the rest of today from where the plan says you are,
// with fresh camera pictures (RPC planner_t_now; one at a time, a running one is reused).
export type NowStatus = { id: number; status: 'queued' | 'planning' | 'done' | 'error'; requested_at: string; done_at: string | null;
                          note: string | null; changed: boolean | null; hidden: number | null;
                          // progress (migration 20261127100000; absent on the older function): while queued, this hour's
                          // labelled camera pictures, how many the planner waits for, and whether it waits at all
                          planned_at?: string | null; cams_now?: number | null; cams_need?: number | null; cams_wait?: boolean | null };
export async function replanNow(tripId: string): Promise<{ id: number; since: string }> {
  const { data, error } = await supabase.rpc('planner_t_now', { p_trip: tripId });
  if (error) throw error;
  if (!data?.ok) throw new Error(data?.error ?? 'T could not start');
  return { id: data.id as number, since: data.since as string };
}
export async function nowStatus(tripId: string): Promise<NowStatus | null> {
  const { data, error } = await supabase.rpc('planner_t_now_status', { p_trip: tripId });
  if (error) throw error;
  return (data ?? null) as NowStatus | null;
}
// T's newest plan for a trip day: the evening plan / morning re-plan, else the week draft.
export async function latestT(tripId: string, tripDate: string): Promise<PlanRun | null> {
  const m = latestByDay(await fetchDayRunsFor(tripId, [tripDate])).get(tripDate) ?? {};
  return m.forecast ?? m.light ?? null;
}

// Waits for a T plan of the day made after `since` (up to 6 min). While T works it only asks
// the tiny planning status (every 6 s), and reads the plans once T is done; no network while
// the app is in the background, and it stops as soon as `alive()` says the screen is gone
// (Phil, 1 Nov 2026: nothing downloading in the background).
export async function waitForT(tripId: string, tripDate: string, since: string, alive: () => boolean = () => true): Promise<PlanRun | null> {
  const t0 = Date.now(), after = new Date(since).getTime();
  const find = async () => (await fetchDayRunsFor(tripId, [tripDate])).find(x => runTripDate(x) === tripDate && new Date(x.created_at).getTime() >= after) ?? null;
  while (Date.now() - t0 < 6 * 60000) {
    await new Promise(res => setTimeout(res, 6000));
    if (!alive()) return null;
    if (AppState.currentState !== 'active') continue;
    const st = await fetchPlanningStatus(tripId).catch(() => null);
    if (st && (st.status === 'queued' || st.status === 'running')) continue;
    const r = await find().catch(() => null);
    // A finished draft from before this request is not the answer (28 Nov 2026: a Re-plan first downloads the newest
    // forecast for about a minute before its draft exists, and the app stopped waiting after 6 s, showing nothing).
    const mine = !!st?.made && new Date(st.made).getTime() >= after - 5000;
    if (r || (st && st.status === 'done' && mine)) return r;
  }
  return null;
}

// Several trip days of T's plans shown together (each day's newest T plan, joined).
// days: the trip's days (stop positions for the dark rule); each day's chance reads that day's own sky (chanceFor).
export async function fetchTDays(tripId: string, tripDates: string[], days?: any[] | null): Promise<{ run: PlanRun | null; plans: Plan[]; missing: string[] }> {
  const latest = latestByDay(await fetchDayRunsFor(tripId, tripDates));
  const runs = tripDates.map(d => { const m = latest.get(d) ?? {}; return m.forecast ?? m.light ?? null; });
  const missing = tripDates.filter((_, i) => !runs[i]);
  const plans = await Promise.all(runs.map(r => (r ? fetchPlans(r.id, { tripId, run: r, days }) : Promise.resolve([] as Plan[]))));
  const best = plans.map(ps => ps.find(p => p.rank === 1)).filter((p): p is Plan => !!p);
  if (!best.length) return { run: null, plans: [], missing };
  const sum = (k: 'objective' | 'mean' | 'cvar11' | 'drive_minutes') => best.reduce((t, p) => t + (p[k] ?? 0), 0);
  // The days' ceilings add up like their scores (each day's own, when every day has one).
  const ceilings = runs.filter((r): r is PlanRun => !!r).map(r => Number(r.stats?.ceiling));
  const ceiling = ceilings.length && ceilings.every(c => c > 0) ? ceilings.reduce((t, c) => t + c, 0) : null;
  const first = runs.find(r => !!r) ?? null;
  const joined: Plan = { rank: 1, objective: sum('objective'), mean: sum('mean'), cvar11: sum('cvar11'), drive_minutes: sum('drive_minutes'),
                         long_leg_minutes: null, note: 'T: days together', visits: best.flatMap(p => p.visits) };
  return { run: first ? { ...first, stats: { ...first.stats, ceiling } } : null, plans: [joined], missing };
}

// Single-day runs for a trip, newest first (no plan bodies: they're large).
export async function fetchDayRuns(tripId: string, limit = 150): Promise<PlanRun[]> {
  const { data, error } = await supabase.from('solver_runs')
    .select('id, created_at, plan_date, params, stats')
    .eq('trip_id', tripId).order('created_at', { ascending: false }).limit(limit);
  if (error) throw error;
  const runs = (data ?? []).filter((r: any) => r.stats?.kind === 'day') as PlanRun[];
  return runs.some(isT) ? runs.filter(isT) : runs;
}

// T's day plans of the given trip dates, newest first (bug hunt 2, R1, 7 Dec 2026): fetchDayRuns reads the trip's 150
// newest runs of every kind and T writes ~100 a day, so from the second day back a day's plans were not in the read (the
// review's "T said" numbers, the old Planner and Map tabs went empty). Each date is read on its own (T's day plans of
// that date only: plan_date is the trip day on every T run), the newest PER_DATE of it; a trip T does not plan gets the
// old reader's runs, as before.
const PER_DATE = 40;
export async function fetchDayRunsFor(tripId: string, dates: (string | null | undefined)[]): Promise<PlanRun[]> {
  const want = [...new Set(dates.filter((d): d is string => !!d))];
  if (!want.length) return [];
  const reads = await Promise.all(want.map(async d => {
    const { data, error } = await supabase.from('solver_runs')
      .select('id, created_at, plan_date, params, stats')
      .eq('trip_id', tripId).eq('plan_date', d).eq('stats->>planner', 'T').eq('stats->>kind', 'day')
      .order('created_at', { ascending: false }).limit(PER_DATE);
    if (error) throw error;
    return (data ?? []) as PlanRun[];
  }));
  const t = reads.flat().filter(r => isT(r) && r.stats?.kind === 'day' && want.includes(runTripDate(r) ?? ''));
  if (t.length) return t.sort((a, b) => (a.created_at < b.created_at ? 1 : a.created_at > b.created_at ? -1 : 0));
  // none of these dates has a T plan: T plans the trip (nothing to show), or it does not (the old planner's runs)
  const all = await fetchDayRuns(tripId);
  return all.some(isT) ? [] : all.filter(r => want.includes(runTripDate(r) ?? ''));
}

// The newest run per trip day and mode.
export function latestByDay(runs: PlanRun[]): Map<string, Partial<Record<RunMode, PlanRun>>> {
  const out = new Map<string, Partial<Record<RunMode, PlanRun>>>();
  for (const r of runs) {
    const td = runTripDate(r);
    if (!td) continue;
    const m = out.get(td) ?? {};
    const mode = runMode(r);
    if (!m[mode]) m[mode] = r;
    out.set(td, m);
  }
  return out;
}

// ctx (parity Q-02, 2 Dec 2026): the trip, the run and its days, so the plans get the ONE chance every screen shows
// (chanceFor: the day's sky and the stops' positions). Without it: peaks, else T's own chance (old callers).
export async function fetchPlans(runId: string, ctx?: { tripId: string; run: PlanRun | null; days?: any[] | null }): Promise<Plan[]> {
  const { data, error } = await supabase.from('solver_plans')
    .select('rank, objective, mean, cvar11, drive_minutes, long_leg_minutes, note, visits')
    .eq('run_id', runId).order('rank');
  if (error) throw error;
  const plans = (data ?? []) as Plan[];
  if (ctx?.tripId && ctx.run) { await chanceFor(ctx.tripId, ctx.run, plans, ctx.days); return plans; }
  return withChance(plans);
}

// ---- ONE chance on every screen (parity Q-02, Phil 2 Dec 2026) -------------------------------------------------------
// Every loader of T's plans runs the same rule with the same inputs: plannerWords oneChance given the plan's day sky
// (RPC t_day_sky) and the stops' positions (the dark rule). Before, the old Planner's 3-day view, its Overview brief,
// fetchPlans and the phone's saved week ran it without the sky, so a fine-under-cloud stop read 97% (T's calibrated
// chance) there and 76% on the trip page. The sky is read once a minute per trip day, saved on the phone with each good
// read (daysky:<trip>:<date>) and read back from there with no signal. A day planned on typical light, or a preview run
// (another date's forecast played as this day), has no sky.
const SKY_KEY = (tripId: string, date: string) => `daysky:${tripId}:${date}`;
const skyMem = new Map<string, { at: number; sky: Promise<DaySky | null> }>();
// The sky each loader used for a trip day (null = none: typical light, preview); PlanBody reads it back.
const skyUsed = new Map<string, DaySky | null>();
export async function savedDaySky(tripId: string, date: string): Promise<DaySky | null> {
  try { const v = await AsyncStorage.getItem(SKY_KEY(tripId, date)); return v ? (JSON.parse(v) as DaySky | null) : null; } catch { return null; }
}
// before: the shown plan's created_at (parity Q-10): the sky from that plan's own build.
export function daySky(tripId: string, date: string, before?: string | null): Promise<DaySky | null> {
  const k = `${tripId}|${date}|${before ?? ''}`;
  const hit = skyMem.get(k);
  if (hit && Date.now() - hit.at < 60_000) return hit.sky;
  const sky: Promise<DaySky | null> = fetchDaySky(tripId, date, before).then(s => {
    AsyncStorage.setItem(SKY_KEY(tripId, date), JSON.stringify(s)).catch(() => {});
    return s;
  }).catch(() => {
    if (skyMem.get(k)?.sky === sky) skyMem.delete(k);
    return savedDaySky(tripId, date);
  });
  skyMem.set(k, { at: Date.now(), sky });
  return sky;
}
// The sky a loader used for a trip day: undefined = not read by any loader yet.
export const knownDaySky = (tripId: string, date: string): DaySky | null | undefined => skyUsed.get(`${tripId}|${date}`);
// Does a run's day have a sky? Only a forecast run of its own date (not typical light, not a preview).
export const runHasSky = (run: PlanRun | null | undefined) => !!run && !isLightOnly(run) && runMode(run) === 'forecast' && !!runTripDate(run);
export async function chanceFor<P extends { visits?: any[] }>(tripId: string, run: PlanRun | null | undefined, plans: (P | null | undefined)[],
  days?: any[] | null, ms = 8000): Promise<DaySky | null> {
  const date = run ? runTripDate(run) : null;
  const sky = runHasSky(run) && date
    ? await Promise.race([daySky(tripId, date, run!.created_at), new Promise<DaySky | null>(res => setTimeout(() => res(null), ms))]).catch(() => null)
    : null;
  if (date) skyUsed.set(`${tripId}|${date}`, sky);
  oneChance(plans, { sky, place: placesOf(days ?? []) });
  return sky;
}

// Best plan and "your day" for many runs at once (day list), as the good shots of the big
// subjects (GOD + S) each expects (Phil, 3 Nov 2026: replaced "% of a perfect day", which could
// never reach 100 and read as 0% on every grey day).
export type DayScore = { best?: number | null; mine?: number | null; hasMine: boolean; top?: string[]; goods?: number };
export async function fetchScores(runs: PlanRun[], tierOf: (stopId: string) => string | null | undefined): Promise<Map<string, DayScore>> {
  const out = new Map<string, DayScore>();
  if (!runs.length) return out;
  const { data, error } = await supabase.from('solver_plans')
    .select('run_id, rank, mean, cvar11, objective, visits').in('run_id', runs.map(r => r.id)).in('rank', [0, 1]);
  if (error) throw error;
  for (const r of runs) {
    const ps = withChance((data ?? []).filter((p: any) => p.run_id === r.id) as (Plan & { run_id: string })[]);
    const mine = ps.find(p => p.rank === 0), best = ps.find(p => p.rank === 1);
    const big = (id: string) => ['GOD', 'S'].includes(tierOf(id) ?? '');
    const goods = (best?.visits ?? []).filter(v => big(v.stop_id) && verdictOf(v.p_good) === 'good');
    out.set(r.id, {
      // Your day worth nothing (times passed, no light) shows T's plan alone.
      mine: mine && mine.mean > 0 ? expShots(mine, tierOf) : null, best: best ? expShots(best, tierOf) : null, hasMine: !!mine,
      top: goods.map(v => v.name).slice(0, 3), goods: goods.length,
    });
  }
  return out;
}

// refresh: rebuild the scores first if a setting or shot changed since the last build.
export async function planDay(tripId: string, tripDate: string, preview = false, refresh = false): Promise<string> {
  const j = await solverAction<{ run_id: string }>({ action: 'plan', trip_id: tripId, trip_date: tripDate, preview, refresh });
  return j.run_id;
}

// Several trip days planned together (a subject counts once, at its best day).
export async function planDays(tripId: string, tripDates: string[]): Promise<string> {
  const j = await solverAction<{ run_id: string }>({ action: 'plan', trip_id: tripId, trip_dates: tripDates });
  return j.run_id;
}

// Multi-day runs, newest first; trip dates from stats.days.
export async function fetchMultiRuns(tripId: string, limit = 60): Promise<PlanRun[]> {
  const { data, error } = await supabase.from('solver_runs')
    .select('id, created_at, plan_date, params, stats')
    .eq('trip_id', tripId).order('created_at', { ascending: false }).limit(limit);
  if (error) throw error;
  return (data ?? []).filter((r: any) => r.stats?.kind === 'multi');
}
export const runTripDates = (r: PlanRun): string[] =>
  (r.stats?.days ?? []).map((d: RunDay) => d.trip_date ?? d.date);

// Each rated stop's best chance on every trip day (forecast, else light only).
export type GridCell = { stop_id: string; trip_date: string; mean: number; p_good: number; best_at: string; source: 'forecast' | 'light' };
export async function fetchSubjectGrid(tripId: string): Promise<GridCell[]> {
  const j = await solverAction<{ grid: GridCell[] }>({ action: 'subject_grid', trip_id: tripId });
  return j.grid;
}

// Keep every suggested setting on the trip as Phil's own.
export async function confirmAllSettings(tripId: string): Promise<number> {
  const j = await solverAction<{ confirmed: number }>({ action: 'confirm_all', trip_id: tripId });
  settingsWritten();
  return j.confirmed;
}

export const planTitle = (p: Plan) =>
  p.note?.startsWith('T: ') ? (p.note.includes('your day') ? 'Your day' : p.note.includes('morning') ? 'Morning re-plan' : p.note.includes('draft') ? 'Week plan'
    : p.note.includes('together') ? 'T plan' : 'Evening plan')
  : p.rank === 0 ? 'My day' : p.note?.startsWith('safest') ? 'Safest' : p.rank === 1 ? 'Best' : `Alt ${p.rank}`;

export type ShotStatus = 'got' | 'nailed' | null;

// The stop's planner settings and its shots, through solver-actions.
export type Light = 'front' | 'side' | 'back' | 'soft';
export type StopSettings = {
  tier: string | null; light_wanted: Light[] | null; fog_wanted: boolean | null;
  // false = looks fine under cloud (Phil opts a stop out; worksheet A3). Missing = needs the peaks.
  needs_peaks?: boolean | null;
  star_vantage_id: string | null; shot_status: ShotStatus; source: 'suggested' | 'phil';
};
export type StopShot = { vantage_id: string; position: number; name: string; code?: string | null };
export const TIER_CHOICES = ['GOD', 'S', 'A', 'B', 'C', 'D', 'F'];
export const LIGHT_CHOICES: { key: Light; text: string }[] = [
  { key: 'front', text: 'Front' }, { key: 'side', text: 'Side' }, { key: 'back', text: 'Back' }, { key: 'soft', text: 'Soft' },
];

export async function fetchStopSettings(stopId: string) {
  return solverAction<{ setting: StopSettings | null; shots: StopShot[] }>({ action: 'stop_settings', stop_id: stopId });
}

// Phil's own settings (source becomes 'phil'); an empty patch confirms the suggestion.
export async function saveStopSettings(stopId: string, patch: Partial<Pick<StopSettings, 'tier' | 'light_wanted' | 'fog_wanted' | 'needs_peaks' | 'star_vantage_id'>>) {
  const j = await solverAction<{ setting: StopSettings }>({ action: 'set_settings', stop_id: stopId, ...patch });
  settingsWritten();
  return j.setting;
}
// Every write of a stop's settings or mark tells the trip's one settings store (services/tripSettings, parity Q-06) to
// read again, whichever screen wrote it.
const writeListeners = new Set<() => void>();
export function onSettingsWritten(f: () => void): () => void { writeListeners.add(f); return () => { writeListeners.delete(f); }; }
function settingsWritten() { writeListeners.forEach(f => { try { f(); } catch { /* a listener's own problem */ } }); }

export type TripSetting = StopSettings & { stop_id: string; updated_at?: string; shot_at?: string | null };
export async function fetchTripSettings(tripId: string): Promise<TripSetting[]> {
  const { data, error } = await supabase.from('solver_stop_settings')
    .select('stop_id, tier, light_wanted, fog_wanted, needs_peaks, star_vantage_id, shot_status, shot_at, source, updated_at, stops!inner(trip_id)')
    .eq('stops.trip_id', tripId);
  if (error) throw error;
  return (data ?? []) as any;
}

// The day's sky as T's own weather sources see it (RPC t_day_sky, 1 Dec 2026): per 15 minutes the chance the peaks are
// out, how many sources say out and how many there are. The stop card's weather words and the number of a
// fine-under-cloud stop come from here, so the words and T's number can never disagree (Phil, 30 Nov 2026: the old
// one-source weather line said "mainly clear" beside T's 38%).
export type DaySky = { made: string; of: number; slots: { t: string; out: number; n: number; of: number }[] };
// before (parity Q-09 / Q-10): the shown plan's created_at, so the sky comes from that plan's own live build, weighed
// as the plan weighed it (the cards' CHANCE and the sky then agree); without it, the day's newest T plan.
export async function fetchDaySky(tripId: string, date: string, before?: string | null): Promise<DaySky | null> {
  const { data, error } = await supabase.rpc('t_day_sky', { p_trip: tripId, p_date: date, ...(before ? { p_before: before } : {}) });
  if (error) throw error;
  return (data as DaySky | null) ?? null;
}
// The sky over a stay: the slot at its start (for the words) and its best slot (for a fine-under-cloud stop's number).
// pct (round 12, NEW-3): the CHANCE shown beside the words. The words are then read at the moment that number is for: the
// slot of the stay whose chance is nearest it (ties: the earlier). Before, the count came from the stay's first slot and
// the chance from T's best moment of the stay, so "5 of 7 say peaks hidden" could describe another quarter hour than the
// 39% beside it.
export function skyAt(sky: DaySky | null | undefined, timeLabel: string | null | undefined, minutes: number | null | undefined, tz?: string, pct?: number | null) {
  const at = labelMinutes(timeLabel);
  if (!sky?.slots?.length || at == null) return null;
  const end = at + Math.max(0, minutes ?? 0);
  let start: DaySky['slots'][number] | null = null, gap = 31, best: DaySky['slots'][number] | null = null;
  let near: DaySky['slots'][number] | null = null, nd = Infinity;
  for (const sl of sky.slots) {
    const m = tzMinutes(sl.t, tz);
    if (m == null) continue;
    if (Math.abs(m - at) < gap) { gap = Math.abs(m - at); start = sl; }
    if (m >= at - 8 && m <= Math.max(end, at + 7)) {
      if (!best || sl.out > best.out) best = sl;
      if (pct != null && Math.abs(Math.round(sl.out) - pct) < nd) { nd = Math.abs(Math.round(sl.out) - pct); near = sl; }
    }
  }
  return start ? { start: near ?? start, best: best ?? start } : null;
}
// "5 of 6 say peaks hidden": the sources' own count, never one source's weather word. pct = the chance shown beside the
// words (default: the slot's own); when the count points the other way it says "sources split on the peaks" (round 5).
export function skyWords(sl: { n: number; of: number; out?: number }, pct?: number | null): string {
  return peaksWords(sl.n, sl.of, pct ?? sl.out ?? null);
}

// at (ISO): when the shot was taken (the end-of-day review sends the visit's start, bug hunt 2, R2); none = now. A server
// without it (solver-actions before the R2 change) ignores it and dates the mark when it arrives.
export const markShot = (stopId: string, status: ShotStatus, at?: string | null) =>
  solverAction({ action: 'mark_shot', stop_id: stopId, status, ...(at && status ? { at } : {}) }).then(j => { settingsWritten(); return j; });

export async function fetchFrames(near?: { lat: number; lng: number }, n = 2): Promise<CameraFrame[]> {
  const j = await solverAction<{ cameras: CameraFrame[] }>({ action: 'frames', ...(near ? { lat: near.lat, lng: near.lng, n } : {}) });
  return j.cameras;
}

// Cameras within 50 km of any of the trip's stops.
export async function fetchTripFrames(tripId: string): Promise<CameraFrame[]> {
  const j = await solverAction<{ cameras: CameraFrame[] }>({ action: 'frames', trip_id: tripId });
  return j.cameras;
}

// Claude API spend this UTC month (webcam labels etc.), capped server-side.
export type ClaudeSpend = { month_usd: number; cap_usd: number; calls: number; today_usd: number; last_at: string | null };
// The last answer is kept on the phone (offline sweep 2, Dec 2026: with no signal the trip menu read 'Claude spend:
// loading…' for ever), so the menu can show it with its time.
const SPEND_KEY = 'pf_claude_spend';
export type SavedSpend = { spend: ClaudeSpend; at: string };
export async function fetchClaudeSpend(): Promise<ClaudeSpend | null> {
  const ask = supabase.rpc('claude_spend_summary').then(({ data, error }) => (error || !data ? null : (data as ClaudeSpend)));
  const late = new Promise<null>(res => setTimeout(() => res(null), 15_000));
  const s = await Promise.race([ask, late]).catch(() => null);
  if (s) AsyncStorage.setItem(SPEND_KEY, JSON.stringify({ spend: s, at: new Date().toISOString() })).catch(() => {});
  return s;
}
export async function savedClaudeSpend(): Promise<SavedSpend | null> {
  try {
    const v = await AsyncStorage.getItem(SPEND_KEY);
    const j = v ? JSON.parse(v) : null;
    return j?.spend && typeof j.spend.month_usd === 'number' && j.at ? (j as SavedSpend) : null;
  } catch { return null; }
}
export const spendLine = (s: ClaudeSpend) =>
  `Claude this month: $${s.month_usd.toFixed(2)} of $${s.cap_usd} (today $${s.today_usd.toFixed(2)})`;

export type PhilLabel = 'clear' | 'cloud_on_hills' | 'fog' | 'cant_tell';
export const labelFrame = (frameId: string, label: PhilLabel | null) =>
  solverAction({ action: 'label_frame', frame_id: frameId, label });

export const applyPreview = (runId: string, rank: number) =>
  solverAction<{ preview_only: boolean; result: any }>({ action: 'apply_preview', run_id: runId, rank });

// "05:45" in the trip's timezone (falls back to the phone's).
export function hhmm(iso: string | null | undefined, tz?: string): string {
  if (!iso) return '—';
  const d = new Date(iso);
  try {
    return new Intl.DateTimeFormat('en-GB', { timeZone: tz, hour: '2-digit', minute: '2-digit', hour12: false }).format(d);
  } catch {
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
  }
}

export function ago(iso: string): string {
  // A camera clock a minute ahead of the phone must not read "-1 min ago".
  const min = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (!Number.isFinite(min)) return '';
  if (min < 60) return `${min} min ago`;
  if (min < 48 * 60) return `${Math.round(min / 60)} h ago`;
  return `${Math.round(min / 1440)} days ago`;
}

export const LIGHT_WORDS: Record<string, string> = {
  front: 'front light', side: 'side light', backlit: 'backlit', back: 'backlit', top: 'high sun',
  'in shadow': 'in shadow', 'no sun': 'blue hour', 'no direction': 'sun up',
};

// Plain words for a webcam frame's reading. ONE wording with Feeds and the stop hero (parity Q-12 = parked N8-3, 2 Dec
// 2026: the Planner strip and the full picture said "Cloud on the hills" where Feeds said "Peaks hidden, cloud covering
// the peaks" for the same picture): the peaks reading (cameraAge peaksWords) whenever the picture has one; the label's
// own words only when it has none (too dark, camera problem, not read yet).
export function frameSummary(f: CameraFrame['frame']): string {
  if (!f) return 'No frame yet';
  // a picture too dark (or broken) to read says so, whatever hills_visible holds (sweep 2, C-9)
  if (f.label && UNREADABLE[f.label]) return UNREADABLE[f.label];
  const peaks = cameraWords(f.hills_visible, f.cloud_on_hills, f.peaks);
  if (peaks) return peaks;
  // 14 Nov 2026 (offload step 2): pictures the planner doesn't need now are read by the nightly sessions
  if (!f.label) return f.label_error === 'read tonight' ? 'Read tonight' : 'Not labelled yet';
  const what: Record<string, string> = {
    clear: 'Clear', haze: 'Hazy', low_cloud: 'Cloud on the hills', fog: 'Fog',
  };
  const parts = [what[f.label] ?? f.label];
  if (f.sun_on_land) parts.push('sun on the land');
  return parts.join(' · ');
}

// Tonight's brief for one trip day: the newest plan against the one before
// it (same kind), in plain lines. Built here from saved plans, no extra call.
export type Brief = { tripDate: string; runAt: string; headline: string; leave: string | null; changes: string[] };
export async function fetchBrief(tripId: string, tripDate: string, tierOf: (stopId: string) => string | null, days?: any[] | null): Promise<Brief | null> {
  const runs = (await fetchDayRunsFor(tripId, [tripDate])).filter(r => runTripDate(r) === tripDate && runMode(r) !== 'preview');
  if (!runs.length) return null;
  const mode = runMode(runs[0]);
  const [now, before] = runs.filter(r => runMode(r) === mode);
  // the trip page's one chance (parity Q-02): each run's own day sky and the stops' positions
  const best = async (r?: PlanRun) => (r ? (await fetchPlans(r.id, { tripId, run: r, days })).find(p => p.rank === 1) : undefined);
  const [pNow, pBefore] = await Promise.all([best(now), best(before)]);
  if (!pNow) return null;
  const tz: string | undefined = now.params?.tz;
  const scored = pNow.visits.filter(v => v.p_good != null);
  const big = scored.filter(v => ['GOD', 'S'].includes(tierOf(v.stop_id) ?? ''));
  const top = [...(big.length ? big : scored)].sort((a, b) => (b.p_good ?? 0) - (a.p_good ?? 0))[0];
  const headline = top && (top.p_good ?? 0) >= 0.1
    ? `${VERDICT_TEXT[verdictOf(top.p_good)]}: ${top.name} at ${clock12(top.start, tz)} (${countText(top, now)}).`
    : 'Grey day: nothing rated looks good.';
  const first = pNow.visits.find(v => v.start);
  const leave = first?.start
    ? `Leave ${clock12(new Date(new Date(first.start).getTime() - (first.drive_min ?? 0) * 60000).toISOString(), tz)} for ${first.name}.`
    : null;
  const changes: string[] = [];
  if (pBefore) {
    const was = new Map(pBefore.visits.map(v => [v.stop_id, v.p_good ?? 0]));
    for (const v of scored) {
      const a = was.get(v.stop_id);
      if (a == null) continue;
      const vWas = verdictOf(a), vNow = verdictOf(v.p_good);
      if (vWas !== vNow) changes.push(`${(v.p_good ?? 0) > a ? '↑' : '↓'} ${v.name}: ${VERDICT_TEXT[vWas]} → ${VERDICT_TEXT[vNow]} (${countText(v, now)})`);
    }
    const newIn = pNow.visits.filter(v => v.p_good != null && !was.has(v.stop_id)).map(v => v.name);
    if (newIn.length) changes.push(`New in the plan: ${newIn.slice(0, 3).join(', ')}`);
  }
  return { tripDate, runAt: now.created_at, headline, leave, changes: changes.slice(0, 4) };
}

// ---- One score scale (Phil, 1 Nov 2026: redesign) -------------------------------------
// Every plan score in the app is "% of a perfect day": the plan's expected value (mean) or
// its bad-weather value (cvar11) over the most the day could add. T (solver-replay v51+)
// stores that ceiling on the run (stats.ceiling: every rated place in either plan seen
// perfectly, over what is already shot); older runs fall back to the tier weights of the
// distinct rated stops in "your day" and the best plan. Weights as in solver-plan /
// solver-replay TIER_W.
export const TIER_W: Record<string, number> = { GOD: 10, S: 5, A: 2, B: 1, C: 1, D: 0.5, F: 0 };

export function planCeiling(run: PlanRun | null, plans: (Plan | undefined)[], tierOf: (stopId: string) => string | null | undefined): number {
  const c = Number(run?.stats?.ceiling);
  if (Number.isFinite(c) && c > 0) return c;
  const ids = new Set<string>();
  for (const p of plans) for (const v of p?.visits ?? []) ids.add(v.stop_id);
  let t = 0;
  for (const id of ids) t += TIER_W[tierOf(id) ?? ''] ?? 0;
  return t;
}

// 0-100, or null when the day has nothing rated (ceiling 0).
export function pctOf(x: number | null | undefined, ceiling: number): number | null {
  if (x == null || !(ceiling > 0)) return null;
  const p = Math.max(0, Math.min(100, Math.round((100 * x) / ceiling)));
  return p === 0 && x > 0 ? 1 : p; // something, however little, never reads as a bare 0
}
export const pctText = (p: number | null) => (p == null ? '—' : `${p}%`);

export type PlanPct = { pct: number | null; bad: number | null };
export const planPct = (p: Plan | undefined, ceiling: number): PlanPct =>
  ({ pct: pctOf(p?.mean, ceiling), bad: pctOf(p?.cvar11, ceiling) });

// "8:05 AM" <-> minutes after midnight; an ISO time as minutes in the trip's timezone.
export function labelMinutes(label: string | null | undefined): number | null {
  const m = (label ?? '').replace(/^~\s*/, '').match(/^(\d+):(\d+)\s*(AM|PM)$/i);
  if (!m) return null;
  let h = parseInt(m[1], 10) % 12;
  if (m[3].toUpperCase() === 'PM') h += 12;
  return h * 60 + parseInt(m[2], 10);
}
export function minutesLabel(min: number): string {
  const h = Math.floor(min / 60) % 24, m = min % 60;
  return `${h % 12 === 0 ? 12 : h % 12}:${String(m).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}
// "5:15 PM" in the trip's timezone, the way the app writes stop times.
// A moment as the clock reads where the trip (or the camera) is, not where the phone is: on a phone two hours east of
// Jackson a live camera picture read "3:17 PM" beside stops timed in Jackson time (Phil, 28 Nov 2026).
export function clockAt(d: Date, tz?: string | null, seconds = false): string {
  try {
    // Plain spaces: Android's Intl writes "3:20\u202fAM" (a narrow no-break space), which broke every ' AM' / ' PM'
    // match and trim in the app (the chart's NOW label kept its "AM") and set this clock apart from minutesLabel.
    return new Intl.DateTimeFormat('en-US', { timeZone: tz || undefined, hour: 'numeric', minute: '2-digit', ...(seconds ? { second: '2-digit' } : {}), hour12: true }).format(d)
      .replace(/[\u00a0\u202f\u2009]/g, ' ');
  } catch { return minutesLabel(d.getHours() * 60 + d.getMinutes()); }
}
// A moment as the day and clock where the trip is, "Mon 7:13 PM" (T9, 1 Dec 2026: "Plan check · 9:13 PM" was phone time
// with no day, on a screen saying "7:55 PM there").
export function dayClockAt(iso: string | null | undefined, tz?: string | null): string {
  const d = new Date(iso ?? '');
  if (!Number.isFinite(d.getTime())) return '';
  let wd = '';
  try { wd = new Intl.DateTimeFormat('en-US', { timeZone: tz || undefined, weekday: 'short' }).format(d); } catch { wd = ''; }
  return `${wd ? `${wd} ` : ''}${clockAt(d, tz)}`;
}
// Today's date where the trip is.
export function dateAt(tz?: string | null, d: Date = new Date()): string {
  try { return new Intl.DateTimeFormat('en-CA', { timeZone: tz || undefined }).format(d); }
  catch { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; }
}
export function clock12(iso: string | null | undefined, tz?: string): string {
  const m = tzMinutes(iso, tz);
  return m == null ? '—' : minutesLabel(m);
}
export function tzMinutes(iso: string | null | undefined, tz?: string): number | null {
  if (!iso) return null;
  const [h, m] = hhmm(iso, tz).split(':').map(Number);
  return Number.isFinite(h) && Number.isFinite(m) ? (h % 24) * 60 + m : null;
}

// What T's best plan changes on one trip day, against the day as it stands now (so the
// list empties once the plan is accepted). moved: a stop of this day at a new time (>= 10
// min); added: a stop brought in from another day (or a new visit of a place); skipped: a
// rated stop of the day the plan leaves out (applying keeps it on the day).
export type DayChange = {
  kind: 'moved' | 'added' | 'skipped'; stop_id: string; name: string;
  was: string | null; now: string | null; fromDay?: number | null; p_good?: number | null; wasP?: number | null;
  // added: your entry of the place on the day it comes from (round 14, N6-2), when that is not T's own stop row
  fromStop?: string | null;
  // how long your own row is (minutes): what T's plan does over it is said in the reasons (round 12)
  dur?: number | null;
  // skipped: your row has begun and is not over (round 15, N7-4): T's plan leaves it out, Accept cannot change it
  begun?: boolean;
};
// nowMin (today only, minutes where the trip is): what is over can no longer change. Accept never moves a stop that has
// begun, so a passed stop T's plan leaves out, or a visit T marks done, is not a change (29 Nov 2026: after "Use T's
// plan" today's tile still read "2 changes" and never "On T's plan").
// today (round 14, N6-2 / N6-3): T's plan may use an entry of a place that sits on a day that is over (Thu's Shane Cabins
// was the 28 Nov row); a stop T brings in then comes from the day AHEAD that has the place on your list, and a stop that
// keeps its place on this day is compared with your own entry's chance (Thu Oxbow: 26% vs your 34% at 7:30 AM).
export function dayChanges(dayStops: any[], allDays: any[], mine: Plan | undefined, best: Plan | undefined, tz: string | undefined,
                           tierOf: (stopId: string) => string | null | undefined, nowMin?: number | null, today?: string | null,
                           clockMin?: number | null): DayChange[] {
  if (!best) return [];
  const over = (m: number | null | undefined) => nowMin != null && m != null && m <= nowMin;
  const out: DayChange[] = [];
  const onDay = new Map(dayStops.map((s: any) => [s.id, s]));
  const mineP = new Map((mine?.visits ?? []).map(v => [v.stop_id, v.p_good ?? null]));
  // A plan visit can name another entry of the same place than the one now on the day (an Accept makes new entries,
  // 28 Nov 2026: the merged timeline showed the place twice, once added and once left out): match by name too, each
  // entry of the day once. When the day holds the place more than once (after an Accept today: the sunrise visit that
  // has passed stays, a new entry is made for T's later visit, and the plan still names the old one), a visit goes to
  // the entry nearest its own time, else the passed visit showed as "moved" to the afternoon beside its new twin.
  const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
  const used = new Set<string>();
  const pick = new Map<any, any>();
  const byTime = [...best.visits].sort((a, b) => String(a.start ?? '').localeCompare(String(b.start ?? '')));
  for (const v of byTime) {
    const now = tzMinutes(v.start, tz);
    const cands = dayStops.filter((x: any) => !used.has(x.id) && (x.id === v.stop_id || key(x.name) === key(v.name)));
    if (!cands.length) { const s0 = onDay.get(v.stop_id); if (s0) pick.set(v, s0); continue; }   // a second visit of one entry: as before
    const dist = (x: any) => { const m = labelMinutes(x.time_label); return now == null || m == null ? (x.id === v.stop_id ? 0 : 1e6) : Math.abs(m - now); };
    const s1 = cands.reduce((a: any, b: any) => dist(b) < dist(a) || (dist(b) === dist(a) && b.id === v.stop_id) ? b : a);
    used.add(s1.id); pick.set(v, s1);
  }
  const inBest = new Set<string>([...pick.values()].map((x: any) => x.id));
  for (const v of best.visits) {
    if (v.booked) continue;
    const now = tzMinutes(v.start, tz);
    if ((v as any).done === true || over(now)) continue;
    const s = pick.get(v);
    if (s) {
      const was = labelMinutes(s.time_label);
      if (now != null && (was == null || Math.abs(was - now) >= 10)) {
        // your own entry's chance at your time (T's plan may name another entry of the place: N6-3)
        out.push({ kind: 'moved', stop_id: s.id, name: v.name, was: s.time_label ?? null, now: now != null ? minutesLabel(now) : null,
                   p_good: v.p_good ?? null, wasP: mineP.get(s.id) ?? mineP.get(v.stop_id) ?? null, dur: s.duration_minutes ?? null });
      }
    } else {
      const f = fromDayOf(v, dayStops, allDays, today, clockMin ?? nowMin);
      out.push({ kind: 'added', stop_id: v.stop_id, name: v.name, was: null, now: now != null ? minutesLabel(now) : null,
                 fromDay: f.day?.day_number ?? null, fromStop: f.stop?.id ?? null, p_good: v.p_good ?? null });
    }
  }
  // Round 15 (N7-4: Wed 9:00 AM, your 8:40 AM Cunningham Cabin, which T's plan leaves out, was drawn solid as "Under way"
  // beside Moulton, not faded, not counted, not in Details): a row of yours that has begun but is not over is still on
  // the day; when T's plan does not hold it, it is left out like any other row (begun: Accept cannot move it). Only a row
  // whose stay has ENDED is history.
  const ended = (s: any) => { const m = labelMinutes(s.time_label); return nowMin != null && m != null && m + Number(s.duration_minutes ?? 0) <= nowMin; };
  for (const s of dayStops) {
    if (inBest.has(s.id) || s.time_locked || ended(s)) continue;
    if (!(TIER_W[tierOf(s.id) ?? ''] > 0)) continue;
    const begun = over(labelMinutes(s.time_label));
    out.push({ kind: 'skipped', stop_id: s.id, name: s.name, was: s.time_label ?? null, now: null, wasP: mineP.get(s.id) ?? null, dur: s.duration_minutes ?? null,
               ...(begun ? { begun: true } : {}) });
  }
  return out;
}
// T's own length of a visit drawn on T's day (round 14: T's visits ran 10 min longer than the day page showed, Moulton
// 255 vs your 245, the ski return 30 vs 20). T plans in 15-minute steps and rounds every stay UP to a whole step
// (solver-replay: len = ceil(minutes / 15) slots), so its visit ends there and its next drive leaves then. The row of T's
// plan at that time (its own stop, or the same place by name, starting within 10 min of the row's time); null = none.
export function tStayFor(row: { id: string; name?: string | null; time_label?: string | null }, best: Plan | undefined, tz: string | undefined): number | null {
  const at = labelMinutes(row.time_label);
  if (at == null || !best) return null;
  const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
  const v = best.visits.find(x => x.start && x.end && (x.stop_id === row.id || key(x.name) === key(row.name))
    && Math.abs((tzMinutes(x.start, tz) ?? -999) - at) < 10);
  const len = v ? Math.round((Date.parse(v.end!) - Date.parse(v.start!)) / 60000) : null;
  return len != null && len > 0 ? len : null;
}
// Round 15 (N7-1: Moulton ended 12:15 PM on the trip page, T's rounded stay, and 12:05 PM, "4H 5M", on its stop page and the
// Stops page): ONE end per visit, your own, wherever it shows; when T's plan stays longer at that visit, the words say so.
// "12:15 PM" when T's stay at this row (tStayFor) runs at least 5 min past your end; null otherwise.
export function tStaysTo(row: { id: string; name?: string | null; time_label?: string | null; duration_minutes?: number | null },
                         best: Plan | undefined, tz: string | undefined): string | null {
  const at = labelMinutes(row.time_label), mine = Number(row.duration_minutes ?? 0);
  const t = tStayFor(row, best, tz);
  return at != null && t != null && mine > 0 && t >= mine + 5 ? minutesLabel(at + t) : null;
}

// Where a stop T brings into a day comes from (round 14, N6-2: Wed "+ Snake River Overlook", Thu "+ Shane Cabins" read as
// new places while the other day said "→ Wed" / "→ Thu": T's plan used entries of those places sitting on days that are
// over). The day of T's own stop row when that day is not over; else the nearest day not over (not this one) that has the
// place on your list, matched by name as everywhere else (stop_place_key). Without today: the stop row's own day.
// nowMin (7 Dec 2026, F1): the trip's minutes now; today's row whose stay has ended counts as over too (Wed's Teton Park
// Road read "T adds this (from Mon)" after Monday's 1:30-4:15 PM row was over).
export function fromDayOf(v: { stop_id: string; name: string }, dayStops: any[], allDays: any[], today?: string | null,
                          nowMin?: number | null): { day: any | null; stop: any | null } {
  const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
  const ended = (d: any, x: any) => d.date === today && nowMin != null && labelMinutes(x?.time_label) != null
    && labelMinutes(x.time_label)! + Number(x.duration_minutes ?? 0) <= nowMin;
  const own = allDays.find((d: any) => (d.stops ?? []).some((x: any) => x.id === v.stop_id)) ?? null;
  const ownRow = own ? (own.stops ?? []).find((x: any) => x.id === v.stop_id) : null;
  if (!today || (own && own.date && own.date >= today && !ended(own, ownRow))) return { day: own, stop: null };
  const here = new Set(dayStops.map((x: any) => x.id));
  const thisDay = allDays.find((d: any) => (d.stops ?? []).some((x: any) => here.has(x.id)));
  const near = (d: any) => (thisDay?.date && d.date ? Math.abs(Date.parse(d.date) - Date.parse(thisDay.date)) : 0);
  let best: { day: any; stop: any } | null = null;
  for (const d of allDays) {
    if (!d.date || d.date < today || d === thisDay) continue;
    const st = (d.stops ?? []).find((x: any) => key(x.name) === key(v.name) && !ended(d, x));
    if (st && (!best || near(d) < near(best.day) || (near(d) === near(best.day) && d.date < best.day.date))) best = { day: d, stop: st };
  }
  // today's row that has ended is no day to take it from (the card reads "T adds this")
  return best ?? { day: own && ended(own, ownRow) ? null : own, stop: null };
}

// What T's plan and your list did differently EARLIER TODAY (round 8, NEWER-1, 1 Dec 2026). dayChanges leaves out what is
// over (Accept never moves a stop that has begun), so on Tue the trip page read "matches T" while T's plan for the day had
// Cunningham Cabin at 7:15 AM and your list had Taggart & Bradley Lakes from 6:30 AM (its stop page said "Not in T's
// plan this day" and the old Planner showed T's Cunningham morning). The day equals T's plan only when this is empty too.
// tOnly: T's visits that have begun (or are marked done) whose place has no row of yours within 30 min of them; mineOnly:
// your rated rows that have begun whose place T's plan has no begun visit of. nowMin = minutes where the trip is (today).
export type EarlierDiff = { tOnly: { name: string; at: string | null }[]; mineOnly: { name: string; at: string | null }[] };
export function earlierDiff(dayStops: any[], best: Plan | undefined, tz: string | undefined,
                            tierOf: (stopId: string) => string | null | undefined, nowMin: number | null | undefined): EarlierDiff {
  const out: EarlierDiff = { tOnly: [], mineOnly: [] };
  if (!best || nowMin == null) return out;
  const key = (n: unknown) => String(n ?? '').trim().toLowerCase();
  const begunT = best.visits.filter(v => !v.booked && v.start && ((v as any).done === true || (tzMinutes(v.start, tz) ?? 1e9) <= nowMin));
  for (const v of begunT) {
    const at = tzMinutes(v.start, tz);
    const mine = dayStops.some((s: any) => (s.id === v.stop_id || key(s.name) === key(v.name))
      && (at == null || labelMinutes(s.time_label) == null || Math.abs(labelMinutes(s.time_label)! - at) <= 30
        || (labelMinutes(s.time_label)! <= at && labelMinutes(s.time_label)! + Number(s.duration_minutes ?? 0) > at)));
    if (!mine && !out.tOnly.some(x => key(x.name) === key(v.name))) out.tOnly.push({ name: v.name, at: at != null ? minutesLabel(at) : null });
  }
  for (const s of dayStops) {
    const m = labelMinutes(s.time_label);
    // a row still under way is dayChanges' (round 15, N7-4): only a row whose stay has ended is "earlier today"
    if (m == null || m + Number(s.duration_minutes ?? 0) > nowMin || s.time_locked || !(TIER_W[tierOf(s.id) ?? ''] > 0)) continue;
    if (!s.shot_type || s.shot_type === 'logistics') continue;
    const inT = begunT.some(v => v.stop_id === s.id || key(v.name) === key(s.name));
    if (!inT && !out.mineOnly.some(x => key(x.name) === key(s.name))) out.mineOnly.push({ name: s.name, at: s.time_label ?? null });
  }
  return out;
}
export const earlierDiffers = (e: EarlierDiff | null | undefined) => !!e && (e.tOnly.length > 0 || e.mineOnly.length > 0);
// "Earlier, T's plan had Cunningham Cabin (7:15 AM); your list had Taggart & Bradley Lakes (6:30 AM)."
export function earlierWords(e: EarlierDiff): string {
  const list = (xs: { name: string; at: string | null }[]) => xs.map(x => `${firstWord(x.name)}${x.at ? ` (${x.at})` : ''}`).join(', ');
  const parts: string[] = [];
  if (e.tOnly.length) parts.push(`T's plan had ${list(e.tOnly)}`);
  if (e.mineOnly.length) parts.push(`your list had ${list(e.mineOnly)}`);
  return parts.length ? `Earlier today ${parts.join('; ')}.` : '';
}
const firstWord = (n: string) => n.split(/\s+[—–-]\s+|\s+\+\s+/)[0];
// "3 changes: Shane Cabins to 10:15, stay at Snake River till 9:45, Emily's Pond in"
export function changesLine(ch: DayChange[]): string {
  const real = ch.filter(c => c.kind !== 'skipped');
  const bits = real.map(c => c.kind === 'added'
    ? `add ${firstWord(c.name)}${c.now ? ` at ${c.now.replace(' ', ' ')}` : ''}`
    : `${firstWord(c.name)} to ${c.now?.replace(' ', ' ') ?? '?'}`);
  const skipped = ch.filter(c => c.kind === 'skipped').map(c => firstWord(c.name));
  const head = `${real.length} change${real.length === 1 ? '' : 's'}`;
  return `${head}: ${bits.join(', ')}${skipped.length ? `; skips ${skipped.join(', ')}` : ''}`;
}

// Why "your day" has no score, in words (never a bare 0).
export function mineReason(mine: Plan | undefined, tripDate: string, dayStops: any[], tierOf: (id: string) => string | null | undefined, tz?: string): string | null {
  const rated = dayStops.filter((s: any) => TIER_W[tierOf(s.id) ?? ''] > 0);
  if (!rated.length) return 'No rated stops on this day.';
  if (!mine) return "T scores your own day from its next plan.";
  if ((mine.mean ?? 0) > 0) return null;
  let todayStr = '';
  try { todayStr = new Intl.DateTimeFormat('en-CA', { timeZone: tz }).format(new Date()); } catch { todayStr = new Date().toISOString().slice(0, 10); }
  if (todayStr === tripDate) {
    const nowMin = tzMinutes(new Date().toISOString(), tz) ?? 0;
    const left = rated.filter((s: any) => (labelMinutes(s.time_label) ?? 0) + (s.duration_minutes ?? 0) > nowMin);
    if (!left.length) return 'No rated stops left today.';
    return "Today's schedule has slipped: your stops' times have passed. T's plan re-times them.";
  }
  return 'Your stops at their times get no good light in any weather version.';
}

// T's planning in the background (B1): its newest week draft for the trip.
export type PlanningStatus = { id: number; status: string; night: number; nights: number; trip_dates: string[]; made: string | null; updated_at: string | null };
export async function fetchPlanningStatus(tripId: string): Promise<PlanningStatus | null> {
  const j = await solverAction<{ status: PlanningStatus | null }>({ action: 'planning_status', trip_id: tripId });
  return j.status;
}

// One stop's chance per 15-min slot on a trip day (stop page "Today" chart).
export type CurveSlot = { slot_at: string; mean: number; p_good: number; source: 'forecast' | 'light' };
export async function fetchStopCurve(stopId: string, tripDate: string): Promise<{ slots: CurveSlot[]; builtAt: string | null }> {
  const j = await solverAction<{ slots: CurveSlot[]; built_at?: string | null }>({ action: 'stop_curve', stop_id: stopId, trip_date: tripDate });
  return { slots: (j.slots ?? []).map(s => ({ ...s, mean: Number(s.mean), p_good: Number(s.p_good) })), builtAt: j.built_at ?? null };
}

// "Accept all" always writes on the test trips (test bed, Faroes Live, Teton Live) and practice copies.
export const TEST_TRIPS = new Set([
  '7e57bed0-0000-4000-8000-000000000001',
  '7e57bed0-0000-4000-8000-000000000002',
  '7e57bed0-0000-4000-8000-000000000003',
]);
// Real trips (Phil, 15 Nov 2026): Accept writes only while the trip is live, i.e. today in the
// trip's own time zone is between its first and last day; before that it previews. The
// server (solver-actions canWrite) decides the same way; this only picks the button.
export const canApply = (tripId: string, trip?: any) => {
  if (TEST_TRIPS.has(tripId) || trip?.training_of) return true;
  if (!trip?.start_date || !trip?.end_date) return false;
  let today = new Date().toISOString().slice(0, 10);
  try { today = new Intl.DateTimeFormat('en-CA', { timeZone: trip.timezone || undefined }).format(new Date()); } catch { /* phone's date */ }
  return today >= String(trip.start_date) && today <= String(trip.end_date);
};
// Whole-week Accept (Phil, 3 Nov 2026): T's plan for the rest of the trip at once: today's
// visits still ahead and every later day; past days and passed stops never change; the rated
// stops T's week leaves out are set aside (tier kept). apply false = preview. Writes on the
// test trips only.
// An Accept can add entries with their place's settings: the settings store reads again (parity Q-06).
export const applyWeek = (tripId: string, apply: boolean) =>
  solverAction<{ preview_only: boolean; result: any }>({ action: 'apply_week', trip_id: tripId, apply })
    .then(j => { if (apply) settingsWritten(); return j; });

// Did an Accept reach the server after all (bug hunt 2, R6, 7 Dec 2026: on a weak signal the app gives up after 20 s and
// said "Not applied" while the server had applied it)? Every applied whole-week Accept leaves a 'week_apply' run; one
// made since sinceMs (less a margin for the phone's clock) means it did. null = could not ask (no signal).
export async function weekAppliedSince(tripId: string, sinceMs: number, timeoutMs = 8_000): Promise<boolean | null> {
  // Each check gives up after ~8 s (null = can't tell), so the Accept bar never sits at "Checking…" for ever.
  const ctl = new AbortController();
  let timer: ReturnType<typeof setTimeout> | null = null;
  const late = new Promise<null>(res => { timer = setTimeout(() => { ctl.abort(); res(null); }, timeoutMs); });
  const ask = (async (): Promise<boolean | null> => {
    try {
      const { data, error } = await supabase.from('solver_runs').select('id, created_at').eq('trip_id', tripId)
        .eq('stats->>kind', 'week_apply').gte('created_at', new Date(sinceMs - 90_000).toISOString()).limit(1)
        .abortSignal(ctl.signal);
      if (error) return null;
      return (data ?? []).length > 0;
    } catch { return null; }
  })();
  try { return await Promise.race([ask, late]); } finally { if (timer) clearTimeout(timer); }
}

// Is this trip day already over (before today in the trip's timezone)?
export function isPastDay(date: string, tz?: string): boolean {
  let today = new Date().toISOString().slice(0, 10);
  try { today = new Intl.DateTimeFormat('en-CA', { timeZone: tz }).format(new Date()); } catch { /* phone's date */ }
  return date < today;
}

export const applyPlan = (runId: string, rank: number) =>
  solverAction<{ preview_only: boolean; result: any }>({ action: 'apply', run_id: runId, rank }).then(j => { settingsWritten(); return j; });
