import { useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from './supabase';
import { cleanReply, ScoreReply } from './scoreCheckPure';

// Score check (TEST app, 7 Dec 2026): T's shown chance per ended daylight hour vs what the cameras saw (RPC
// t_score_check, read only; rules and words in services/scoreCheckPure). The last answer is kept on the phone per trip,
// like the weather grid's (services/weatherGridData), so the marks and the record show with no signal. A failed ask
// (no signal, a server without the RPC yet) changes nothing: the saved copy stays, or nothing shows.

const KEY = (tripId: string) => `scorecheck:${tripId}`;
const CALL_MS = 12_000;
const FRESH_MS = 60_000;   // screens opened within a minute share one ask
const mem = new Map<string, { at: number; reply: ScoreReply }>();
const asking = new Map<string, Promise<ScoreReply | null>>();

export async function savedScoreCheck(tripId: string): Promise<ScoreReply | null> {
  const m = mem.get(tripId);
  if (m) return m.reply;
  try {
    const v = await AsyncStorage.getItem(KEY(tripId));
    const r = v ? cleanReply(JSON.parse(v)) : null;
    if (r && !mem.has(tripId)) mem.set(tripId, { at: 0, reply: r });
    return r;
  } catch { return null; }
}

// The trip's graded hours this round (the trip's first day to today, where the trip is) and its record.
// null = no answer (the saved copy, if any, is what savedScoreCheck gives).
export function fetchScoreCheck(tripId: string): Promise<ScoreReply | null> {
  const m = mem.get(tripId);
  if (m && Date.now() - m.at < FRESH_MS) return Promise.resolve(m.reply);
  const was = asking.get(tripId);
  if (was) return was;
  const p = (async () => {
    try {
      const call = supabase.rpc('t_score_check', { p_trip: tripId });
      const timeout = new Promise<never>((_, rej) => setTimeout(() => rej(new Error('timeout')), CALL_MS));
      const { data, error } = (await Promise.race([call, timeout])) as { data: any; error: any };
      if (error) return null;
      const r = cleanReply(data);
      if (!r) return null;
      mem.set(tripId, { at: Date.now(), reply: r });
      AsyncStorage.setItem(KEY(tripId), JSON.stringify(data)).catch(() => {});
      return r;
    } catch { return null; } finally { asking.delete(tripId); }
  })();
  asking.set(tripId, p);
  return p;
}

// The saved copy at once, then the server's. `rev` asks again (a pull to refresh).
export function useScoreCheck(tripId: string | null | undefined, rev = 0): ScoreReply | null {
  const [r, setR] = useState<ScoreReply | null>(tripId ? mem.get(tripId)?.reply ?? null : null);
  useEffect(() => {
    if (!tripId) { setR(null); return; }
    let live = true;
    savedScoreCheck(tripId).then(s => { if (live && s) setR(prev => prev ?? s); }).catch(() => {});
    if (rev > 0) { const m = mem.get(tripId); if (m) m.at = 0; }
    fetchScoreCheck(tripId).then(x => { if (live && x) setR(x); }).catch(() => {});
    return () => { live = false; };
  }, [tripId, rev]);
  return r;
}
