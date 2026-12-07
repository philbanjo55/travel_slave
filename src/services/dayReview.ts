import { useEffect, useMemo, useState } from 'react';
import { AppState } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import { markShot } from './planner';
import { tripSettingsRows } from './tripSettings';
import { errText, isNoSignal } from '../utils/errText';
import { DayReview, MarkStatus, ReviewPatch, SeenHour, applyPatch, mergePatch } from './dayReviewPure';

// End-of-day review (TEST app, Phil 6 Dec 2026; rules in services/dayReviewPure). The record of each trip day's review
// (table day_reviews: when the day was called done, when its review was saved, per stop "missed" and a note) as this
// phone knows it, and the saves.
//   - Read: the copy saved on the phone at once (the page works with no signal), then the server's.
//   - Save: the phone's copy changes at once; the save goes to the server (RPC day_review_save) and, with no signal,
//     waits on the phone and is sent later: at the next app start, when the app comes back to the front, and every 45 s
//     while something is waiting (the pattern of services/shotSaves). A mark made in the review (Nailed it / Go back /
//     Missed it) goes the same way: the stop's mark through the app's one markShot, then the review's own record.
//   - Only a missing connection (or the server not having the review's table yet) keeps a save; a save the server
//     refuses is given up and said once (takeReviewRefusal).
// Nothing here is read by T.

type Job = { tripId: string; date: string; patch: ReviewPatch; at: string };

const KEY = 'pf_day_reviews';
const QKEY = 'pf_day_review_saves';
const SEND_TIMEOUT_MS = 15000;
const RETRY_MS = 45000;
const MARK_MAX_AGE_MS = 3 * 86400_000;   // a mark that waited longer than this is not sent any more (it may be out of date)

let rows: Record<string, DayReview> | null = null;   // `${trip}|${date}` -> the day's review on this phone
let queue: Job[] | null = null;
let loading: Promise<void> | null = null;
let sending: Job | null = null;                       // the save being sent right now (a new save of its day is not merged into it)
let timer: ReturnType<typeof setInterval> | null = null;
let started = false;
let paused = false;                                   // the server has no review table yet: no retry timer
const sentMarks = new Map<string, { status: MarkStatus; date: string }>();   // stop id -> a mark just sent (and the reviewed day), until the trip's settings are read again
const refused = new Map<string, string>();            // trip id -> why the server refused a save
const listeners = new Set<() => void>();
const tell = () => listeners.forEach(fn => { try { fn(); } catch { /* a screen gone */ } });
const k = (tripId: string, date: string) => `${tripId}|${date}`;

async function load(): Promise<void> {
  if (rows && queue) return;
  if (!loading) {
    loading = (async () => {
      let r: Record<string, DayReview> = {}, q: Job[] = [];
      try {
        const [a, b] = await Promise.all([AsyncStorage.getItem(KEY), AsyncStorage.getItem(QKEY)]);
        const pa = a ? JSON.parse(a) : {}, pb = b ? JSON.parse(b) : [];
        if (pa && typeof pa === 'object' && !Array.isArray(pa)) r = pa;
        if (Array.isArray(pb)) q = pb.filter(j => j && typeof j.tripId === 'string' && typeof j.date === 'string' && j.patch);
      } catch { /* nothing saved, or unreadable: start empty */ }
      if (!rows) rows = r;
      if (!queue) queue = q;
    })();
  }
  return loading;
}
async function persist(): Promise<void> {
  try {
    await Promise.all([AsyncStorage.setItem(KEY, JSON.stringify(rows ?? {})), AsyncStorage.setItem(QKEY, JSON.stringify(queue ?? []))]);
  } catch { /* kept in memory until the next try */ }
}

const offline = (e: any) => { const m = String(e?.message ?? e ?? ''); return isNoSignal(m) || /timed out|timeout|no answer from t|no connection|offline|aborted|internet/i.test(m); };
// The review's table or function is not on the server yet (its migration not applied): the save waits.
const notThere = (e: any) => /PGRST202|PGRST205|42883|42P01|could not find the (function|table)|does not exist/i.test(`${e?.code ?? ''} ${e?.message ?? e ?? ''}`);
const withTimeout = <T,>(p: PromiseLike<T>): Promise<T> =>
  Promise.race([Promise.resolve(p), new Promise<never>((_, reject) => setTimeout(() => reject(new Error('timed out')), SEND_TIMEOUT_MS))]);

// A mark just sent shows until the trip's settings (the marks every screen reads) have been read again.
function afterMark(tripId: string, date: string, stopId: string, status: MarkStatus) {
  const entry = { status, date };
  sentMarks.set(stopId, entry);
  // (a moment after the read: the screens' own readers of the same answer set their state first)
  tripSettingsRows(tripId).catch(() => null).then(() => setTimeout(() => {
    if (sentMarks.get(stopId) === entry) { sentMarks.delete(stopId); tell(); }
  }, 400));
}

async function send(j: Job): Promise<void> {
  // the stops' marks first, one by one (each one sent is taken off the job, so a later try does not send it twice)
  const old = Date.now() - Date.parse(j.at) > MARK_MAX_AGE_MS;
  for (const [stopId, status] of Object.entries(j.patch.marks ?? {})) {
    if (!old) {
      try {
        // dated by the visit (the review's day), not by when it is sent (bug hunt 2, R2)
        await markShot(stopId, status ?? null, j.patch.markAt?.[stopId] ?? null);
        afterMark(j.tripId, j.date, stopId, status ?? null);
      } catch (e: any) {
        if (offline(e)) throw e;                                           // no signal: the whole save waits
        refused.set(j.tripId, errText(e, 'refused'));       // the server said no to this mark: said once
      }
    }
    const left = { ...(j.patch.marks ?? {}) }, leftAt = { ...(j.patch.markAt ?? {}) };
    delete left[stopId];
    delete leftAt[stopId];
    j.patch = { ...j.patch, marks: left, markAt: leftAt };
    await persist();
    tell();
  }
  const { data, error } = (await withTimeout(supabase.rpc('day_review_save', {
    p_trip: j.tripId, p_date: j.date, p_items: j.patch.items ?? {}, p_done: j.patch.done ?? null, p_reviewed: j.patch.reviewed ?? null,
  }))) as any;
  if (error) throw error;
  // the server's row (its own stamps) replaces the phone's, unless a newer save of the day is already waiting
  if (data && rows && !(queue ?? []).some(x => x !== j && x.tripId === j.tripId && x.date === j.date)) {
    const was = rows[k(j.tripId, j.date)];
    rows[k(j.tripId, j.date)] = { ...(data as DayReview), items: (data as DayReview).items ?? {}, replan: was?.replan ?? null };
  }
}

function ensureTimer() {
  if (timer || !queue?.length || paused) return;
  timer = setInterval(() => { flushDayReviews(); }, RETRY_MS);
}
function stopTimerIfIdle() {
  if (timer && (!queue?.length || paused)) { clearInterval(timer); timer = null; }
}

// Sends what is waiting, oldest first; stops at the first one that still has no signal. Never throws.
// (a call while a send is under way gets that send's promise: the loop below also takes what was added meanwhile)
let flushRun: Promise<void> | null = null;
export function flushDayReviews(): Promise<void> {
  if (!flushRun) flushRun = flushOnce().finally(() => { flushRun = null; });
  return flushRun;
}
async function flushOnce(): Promise<void> {
  try {
    await load();
    const q = queue!;
    paused = false;
    let at = 0;
    while (at < q.length) {
      const j = q[at];
      sending = j;
      try {
        await send(j);
      } catch (e: any) {
        if (offline(e)) break;
        // no review table on the server yet: this save waits (its marks have gone), the ones behind it still send theirs
        if (notThere(e)) { paused = true; at = q.indexOf(j) + 1; continue; }
        refused.set(j.tripId, errText(e, 'refused'));   // the server said no: given up, and said once
      }
      const i = q.indexOf(j);
      if (i >= 0) { q.splice(i, 1); at = i; }
      await persist();
      tell();
    }
  } finally {
    sending = null;
    stopTimerIfIdle();
    ensureTimer();
  }
}

export function startDayReviews(): void {
  if (started) return;
  started = true;
  load().then(() => { ensureTimer(); flushDayReviews(); });
  AppState.addEventListener('change', st => { if (st === 'active') flushDayReviews(); });
}

// Saves one change to a day's review: the phone's copy at once, then the server ('sent'), or kept for later ('queued').
export async function saveDayReview(tripId: string, date: string, patch: ReviewPatch): Promise<'sent' | 'queued'> {
  await load();
  const now = new Date().toISOString();
  rows![k(tripId, date)] = applyPatch(rows![k(tripId, date)], tripId, date, patch, now);
  refused.delete(tripId);
  const q = queue!;
  // a save of this day already waiting (and not being sent right now): the two become one
  const i = q.findIndex(x => x.tripId === tripId && x.date === date && x !== sending);
  if (i >= 0) q[i] = { ...q[i], patch: mergePatch(q[i].patch, patch) };
  else q.push({ tripId, date, patch: { ...patch, marks: { ...(patch.marks ?? {}) }, markAt: { ...(patch.markAt ?? {}) } }, at: now });
  await persist();
  tell();
  await flushDayReviews();
  return q.some(x => x.tripId === tripId && x.date === date) ? 'queued' : 'sent';
}

// A mark made in the review: the review's own record of the day and, when `send` (dayReviewPure reviewSendsMark: never
// a mark earned on another day cleared or lowered, bug hunt 2, R2), the stop's mark (the app's one markShot, sent now or
// when there is signal), dated `at` = the visit's start (ISO; null = when sent).
// stopId = the place's first visit of the day.
export function markInReview(tripId: string, date: string, stopId: string, status: 'nailed' | 'got' | 'missed', send: boolean,
                             at?: string | null): Promise<'sent' | 'queued'> {
  const mark: MarkStatus = status === 'missed' ? null : status;
  return saveDayReview(tripId, date, {
    items: { [stopId]: { status } },
    ...(send ? { marks: { [stopId]: mark }, ...(at && mark ? { markAt: { [stopId]: at } } : {}) } : {}),
  });
}

// The Re-plan the review's Save started (this phone only): the reviewed bar says "T is re-planning ..." from it.
export async function noteReviewReplan(tripId: string, date: string, at: string, error?: string | null): Promise<void> {
  await load();
  const was = rows![k(tripId, date)];
  if (!was) return;
  rows![k(tripId, date)] = { ...was, replan: { at, error: error ?? null } };
  await persist();
  tell();
}

// Marks made in a review that have not reached the server yet (no signal): T cannot plan from them until they have.
export function marksWaiting(tripId: string): boolean {
  return (queue ?? []).some(j => j.tripId === tripId && Object.keys(j.patch.marks ?? {}).length > 0);
}

// A save of this trip the server refused (shown once, then forgotten).
export function takeReviewRefusal(tripId: string): string | null {
  const r = refused.get(tripId) ?? null;
  refused.delete(tripId);
  return r;
}

// The server's rows for the trip, laid under whatever is still waiting on this phone. A read that fails (no signal,
// the table not there yet) changes nothing.
const lastRead = new Map<string, number>();
export async function readDayReviews(tripId: string, maxAgeMs = 20_000): Promise<void> {
  await load();
  if (Date.now() - (lastRead.get(tripId) ?? 0) < maxAgeMs) return;
  lastRead.set(tripId, Date.now());
  let data: any[] | null = null;
  try {
    const r = (await withTimeout(supabase.from('day_reviews').select('trip_id, trip_date, done_at, reviewed_at, items, updated_at').eq('trip_id', tripId))) as any;
    if (r.error || !Array.isArray(r.data)) { lastRead.delete(tripId); return; }
    data = r.data;
  } catch { lastRead.delete(tripId); return; }
  const next: Record<string, DayReview> = {};
  for (const [key, v] of Object.entries(rows!)) if (v.trip_id !== tripId) next[key] = v;
  for (const row of data!) {
    const key = k(tripId, String(row.trip_date));
    next[key] = { ...(row as DayReview), items: row.items ?? {}, replan: rows![key]?.replan ?? null };
  }
  // what is still waiting to be sent is laid over the server's rows; a day only this phone has (never sent) is kept
  for (const j of queue!) {
    if (j.tripId !== tripId) continue;
    const key = k(tripId, j.date);
    next[key] = { ...applyPatch(next[key], tripId, j.date, j.patch, j.at), replan: rows![key]?.replan ?? null };
  }
  rows = next;
  await persist();
  tell();
}

export type DayReviews = {
  byDate: Map<string, DayReview>;
  // marks made in a review that the trip's settings do not show yet (waiting for signal, or just sent), per reviewed day
  // (bug hunt 2, R2: a mark made in Sunday's review is not Tuesday's)
  pendingOn: Map<string, Map<string, MarkStatus>>;
  waiting: number;   // saves of this trip still waiting for signal
};
// The trip's reviews as this phone knows them; re-renders on every save, send and read.
export function useDayReviews(tripId: string | null | undefined, focused = true): DayReviews {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!tripId) return;
    startDayReviews();
    const fn = () => setN(x => x + 1);
    listeners.add(fn);
    load().then(fn);
    return () => { listeners.delete(fn); };
  }, [tripId]);
  useEffect(() => { if (tripId && focused) readDayReviews(tripId).catch(() => {}); }, [tripId, focused]);
  return useMemo(() => {
    const byDate = new Map<string, DayReview>();
    const pendingOn = new Map<string, Map<string, MarkStatus>>();
    const put = (date: string, id: string, s: MarkStatus) => {
      const m = pendingOn.get(date) ?? new Map<string, MarkStatus>();
      m.set(id, s);
      pendingOn.set(date, m);
    };
    for (const [id, e] of sentMarks) put(e.date, id, e.status);
    let waiting = 0;
    if (tripId) {
      for (const v of Object.values(rows ?? {})) if (v.trip_id === tripId) byDate.set(v.trip_date, v);
      for (const j of queue ?? []) {
        if (j.tripId !== tripId) continue;
        waiting++;
        for (const [id, s] of Object.entries(j.patch.marks ?? {})) put(j.date, id, s ?? null);
      }
    }
    return { byDate, pendingOn, waiting };
  }, [tripId, n]);
}

// What the cameras saw on a trip day, hour by hour (RPC t_day_seen, T's own truth rule), saved on the phone. null = not
// known: no signal and nothing saved, or the server does not have the RPC yet (the review then shows no sky words).
const seenMem = new Map<string, SeenHour[]>();
export function useDaySeen(tripId: string | null | undefined, date: string | null | undefined): SeenHour[] | null {
  const key = tripId && date ? `dayseen:${tripId}:${date}` : null;
  const [seen, setSeen] = useState<SeenHour[] | null>(key ? seenMem.get(key) ?? null : null);
  useEffect(() => {
    if (!key || !tripId || !date) { setSeen(null); return; }
    let live = true;
    const put = (v: any) => {
      if (!Array.isArray(v)) return;
      const rowsIn = v.filter(h => h && Number.isFinite(Number(h.hour)) && typeof h.out === 'boolean')
        .map(h => ({ hour: Number(h.hour), out: !!h.out, cams: Number(h.cams ?? 0), tops: !!h.tops }));
      seenMem.set(key, rowsIn);
      if (live) setSeen(rowsIn);
    };
    setSeen(seenMem.get(key) ?? null);
    AsyncStorage.getItem(key).then(v => { if (live && v && !seenMem.has(key)) { try { put(JSON.parse(v)); } catch { /* ignore */ } } }).catch(() => {});
    withTimeout(supabase.rpc('t_day_seen', { p_trip: tripId, p_date: date })).then(({ data, error }: any) => {
      if (error || !Array.isArray(data)) return;
      put(data);
      AsyncStorage.setItem(key, JSON.stringify(data)).catch(() => {});
    }).catch(() => {});
    return () => { live = false; };
  }, [key]);
  return seen;
}
