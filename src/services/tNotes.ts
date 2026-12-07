// "Tell T about your day" (TEST app, worksheet g4; Phil, 10 Nov 2026). A note typed on a day card is read by
// Claude into rules T follows (edge function t-notes, table t_notes). Nothing is in force until Phil has seen the
// plain-words preview and tapped "Looks right". A note never edits stops; ticks change only from an evening recap
// and only after the same OK. Notes are read straight from Supabase (read-only policy); every write goes through
// the edge function. With no signal a note waits on the phone and is sent when the app next has a connection.
import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import { startReplanNow } from './replanNowStore';
import { startReplan } from './planningStatus';
import { errText } from '../utils/errText';

const NOTES_URL = 'https://ohshrzlvvxyovcjmdajc.supabase.co/functions/v1/t-notes';

export type NoteLine = { text: string; when: string; why?: string };
export type NoteAsk = { question: string; options: string[] };
export type NoteCost = { status?: string; lines?: string[] } | null;
export type NoteAnswer = { kind: string; places: string[]; text: string; lines: string[]; if_say?: NoteLine[] } | null;
export type TNote = {
  id: number; trip_id: string; typed_on: string; text: string; source: 'typed' | 'quick';
  status: 'draft' | 'asking' | 'active' | 'cleared' | 'done' | 'answer';
  rules: any[]; say: NoteLine[]; info: string[]; ask: NoteAsk | null; from_date: string | null; to_date: string | null;
  cost: NoteCost; now: any | null; recap: any[] | null; answer: NoteAnswer; created_at: string; saved_at: string | null;
};
export type QuickKind = 'sleep_in' | 'nothing_long' | 'easy_day' | 'day_off' | 'back_by' | 'skip' | 'want';

const COLS = 'id, trip_id, typed_on, text, source, status, rules, say, info, ask, from_date, to_date, cost, now, recap, answer, created_at, saved_at';

async function call<T = any>(body: Record<string, any>, timeoutMs = 45_000): Promise<T> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  let r: Response;
  try {
    r = await fetch(NOTES_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: ctl.signal });
  } catch (e: any) {
    const err: any = new Error(ctl.signal.aborted ? 'No answer from T (weak signal?)' : 'No signal');
    err.offline = true;
    // no answer in time: the server may still have read (and kept) the note (bug hunt 2, R8)
    err.timeout = ctl.signal.aborted;
    throw err;
  } finally { clearTimeout(timer); }
  const j = await r.json().catch(() => ({}));
  if (!r.ok || j.ok === false) throw new Error(j.error ?? `HTTP ${r.status}`);
  return j as T;
}

// Is Tell T switched on for this trip? (Off until Phil says go: the box does not show at all.)
export async function notesOn(tripId: string): Promise<boolean> {
  const { data, error } = await supabase.rpc('planner_t_tell', { p_trip: tripId });
  if (error) return false;
  return data === true;
}
export function useNotesOn(tripId: string | null | undefined): boolean {
  const [on, setOn] = useState(false);
  useEffect(() => {
    let live = true;
    if (!tripId) { setOn(false); return; }
    const key = `tnotes_on:${tripId}`;
    AsyncStorage.getItem(key).then(v => { if (live && v === '1') setOn(true); }).catch(() => {});
    notesOn(tripId).then(v => { if (!live) return; setOn(v); AsyncStorage.setItem(key, v ? '1' : '0').catch(() => {}); }).catch(() => {});
    return () => { live = false; };
  }, [tripId]);
  return on;
}

export const readNote = (tripId: string, date: string, text: string, answer?: { question: string; choice: string }) =>
  call<{ note: TNote }>({ action: 'read', trip_id: tripId, date, text, ...(answer ? { answer } : {}) }).then(r => r.note);
export const quickNote = (tripId: string, date: string, kind: QuickKind, extra: { time?: string; place?: string } = {}) =>
  call<{ note: TNote; replan?: any }>({ action: 'quick', trip_id: tripId, date, kind, ...extra });
export const saveNote = (id: number) => call<{ replan?: any; now?: any; marks?: { place: string; result: string; set: boolean }[] }>({ action: 'save', id });
export const clearNote = (id: number) => call<{ replan?: any }>({ action: 'clear', id });

// After a note is saved or removed the server has already started the re-plans it needs. This puts the app's own
// trackers on them (the same ones the Re-plan now and Plan again buttons use), so the day card says T is working
// and loads the new plan when it lands. Both calls pick up the request already running; neither starts a second.
export function followReplan(tripId: string, r: any) {
  const did: string[] = r?.replan?.did ?? [];
  if (r?.now?.ok || did.includes('now')) startReplanNow(tripId).catch(() => {});
  if (did.includes('week')) startReplan(tripId).catch(() => {});
}

// The trip's notes that matter now: in force, waiting for the OK, or a question back. Kept on the phone for no signal.
const cacheKey = (tripId: string) => `tnotes:${tripId}`;
export async function fetchNotes(tripId: string): Promise<TNote[]> {
  try {
    const { data, error } = await supabase.from('t_notes').select(COLS).eq('trip_id', tripId)
      .in('status', ['active', 'draft', 'asking']).order('created_at', { ascending: false }).limit(60);
    if (error) throw error;
    const rows = (data ?? []) as TNote[];
    AsyncStorage.setItem(cacheKey(tripId), JSON.stringify(rows)).catch(() => {});
    return rows;
  } catch {
    try { const v = await AsyncStorage.getItem(cacheKey(tripId)); return v ? JSON.parse(v) : []; } catch { return []; }
  }
}
export async function fetchNote(id: number): Promise<TNote | null> {
  const { data } = await supabase.from('t_notes').select(COLS).eq('id', id).maybeSingle();
  return (data as TNote | null) ?? null;
}

// Does a note in force cover this trip day?
export function covers(n: TNote, date: string): boolean {
  const rs = n.rules ?? [];
  if (!rs.length) return n.typed_on === date;
  return rs.some((r: any) => Array.isArray(r.dates) ? r.dates.includes(date) : (!r.from_date || date >= r.from_date) && (!r.to_date || date <= r.to_date));
}
export const restOfTrip = (n: TNote) => (n.rules ?? []).some((r: any) => !Array.isArray(r.dates));

// ---- One shared store per trip (the day card, the sheet and the Setup tab show the same notes) ----
// error: the server refused the note when it was sent (bug hunt 2, R8, 7 Dec 2026: a note typed with no signal was
// dropped without a word when the server said no, e.g. "That day is over" after midnight); the note stays on the card
// with the reason and Retry / Drop. after: a send that got no answer in time may still have been read, so the next try
// waits until then and first looks for the note on the server (never read twice).
export type Waiting = { key: string; tripId: string; date: string; text: string; at: number; error?: string | null; after?: number | null };
const QKEY = 'tnotes_waiting';
const notes = new Map<string, TNote[]>();
const subs = new Map<string, Set<() => void>>();
let waiting: Waiting[] = [];
let loaded = false;
let sending = false;
const emit = (tripId: string) => subs.get(tripId)?.forEach(f => f());

async function loadWaiting() {
  if (loaded) return;
  loaded = true;
  try { const v = await AsyncStorage.getItem(QKEY); waiting = v ? JSON.parse(v) : []; } catch { waiting = []; }
}
const saveWaiting = () => AsyncStorage.setItem(QKEY, JSON.stringify(waiting)).catch(() => {});

export async function refreshNotes(tripId: string) {
  notes.set(tripId, await fetchNotes(tripId));
  emit(tripId);
}

// No signal: the note waits on the phone. It is read (never saved) once there is a connection; Phil still gives the OK.
// mayHaveSent: the sheet's own send got no answer in time (the server may have read it): wait a little, look first.
export async function queueNote(tripId: string, date: string, text: string, mayHaveSent = false) {
  await loadWaiting();
  waiting = [...waiting, { key: `${Date.now()}`, tripId, date, text, at: Date.now(), after: mayHaveSent ? Date.now() + RECHECK_MS : null }];
  await saveWaiting();
  emit(tripId);
  if (mayHaveSent) later();
}
// A refused note put on another day and sent again (bug hunt 2 follow-up: a note refused with "That day is over" after
// midnight can go on today instead of being lost).
export async function moveWaiting(key: string, date: string) {
  await loadWaiting();
  const w = waiting.find(x => x.key === key);
  if (!w) return;
  waiting = waiting.map(x => (x.key === key ? { ...x, date, error: null, after: null } : x));
  await saveWaiting();
  emit(w.tripId);
  await sendWaiting();
}
// Send a refused note again (Retry).
export async function retryWaiting(key: string) {
  await loadWaiting();
  const w = waiting.find(x => x.key === key);
  if (!w) return;
  waiting = waiting.map(x => (x.key === key ? { ...x, error: null } : x));
  await saveWaiting();
  emit(w.tripId);
  await sendWaiting();
}
export async function dropWaiting(key: string) {
  await loadWaiting();
  const w = waiting.find(x => x.key === key);
  waiting = waiting.filter(x => x.key !== key);
  await saveWaiting();
  if (w) emit(w.tripId);
}
// How long after a send with no answer the note is looked for and sent again (a note read takes up to about a minute).
const RECHECK_MS = 2 * 60_000;
let laterTimer: ReturnType<typeof setTimeout> | null = null;
function later() {
  if (laterTimer) return;
  laterTimer = setTimeout(() => { laterTimer = null; sendWaiting(); }, RECHECK_MS + 1000);
}
// Is the note already on the server (an earlier send that got no answer in time was read after all)? null = can't tell.
async function alreadyRead(w: Waiting): Promise<boolean | null> {
  try {
    const { data, error } = await supabase.from('t_notes').select('id').eq('trip_id', w.tripId).eq('typed_on', w.date).eq('text', w.text.trim().slice(0, 1000))
      .gte('created_at', new Date(w.at - 3 * 60_000).toISOString()).limit(1);
    if (error) return null;
    return (data ?? []).length > 0;
  } catch { return null; }
}
const errWords = (e: any) => errText(e, 'T could not read the note');
export async function sendWaiting() {
  await loadWaiting();
  if (sending || !waiting.length || AppState.currentState !== 'active') return;
  sending = true;
  try {
    for (const w0 of [...waiting]) {
      const w = waiting.find(x => x.key === w0.key);
      if (!w || w.error) continue;                                     // refused: waits for Retry or Drop
      if (w.after && Date.now() < w.after) { later(); continue; }      // an earlier send may still be read: not yet
      // looked for first, so a note the server already read is never read twice (a second draft, a second paid read)
      const there = await alreadyRead(w);
      if (there === null) break;                                       // no signal: try again later
      if (!there) {
        try { await readNote(w.tripId, w.date, w.text); }
        catch (e: any) {
          if (e?.timeout) {                                            // no answer in time: maybe read, look again later
            waiting = waiting.map(x => (x.key === w.key ? { ...x, after: Date.now() + RECHECK_MS } : x));
            await saveWaiting(); emit(w.tripId); later();
            break;
          }
          if (e?.offline) break;                                       // still no signal: try again later
          // the server said no: kept, with its reason, until Phil retries or drops it
          waiting = waiting.map(x => (x.key === w.key ? { ...x, error: errWords(e), after: null } : x));
          await saveWaiting(); emit(w.tripId);
          continue;
        }
      }
      waiting = waiting.filter(x => x.key !== w.key);
      await saveWaiting();
      await refreshNotes(w.tripId);
    }
  } finally { sending = false; }
}
AppState.addEventListener('change', s => { if (s === 'active') sendWaiting(); });

export function useNotes(tripId: string | null | undefined): { notes: TNote[]; waiting: Waiting[] } {
  const [, setTick] = useState(0);
  useEffect(() => {
    if (!tripId) return;
    const f = () => setTick(n => n + 1);
    let s = subs.get(tripId);
    if (!s) { s = new Set(); subs.set(tripId, s); }
    s.add(f);
    loadWaiting().then(() => { f(); sendWaiting(); });
    refreshNotes(tripId);
    const sub = AppState.addEventListener('change', st => { if (st === 'active') refreshNotes(tripId); });
    return () => { s!.delete(f); sub.remove(); };
  }, [tripId]);
  return { notes: tripId ? notes.get(tripId) ?? [] : [], waiting: tripId ? waiting.filter(w => w.tripId === tripId) : [] };
}
