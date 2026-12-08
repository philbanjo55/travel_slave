// The Tell T waiting queue's rules, without React Native (pure, tested in tools/day_number/bug_hunt2_test.ts).
// Emulator run 47944925622 (bh2-r8-retry-once, 8 Dec 2026): one Retry tap on a refused note and the server read the
// note twice (t_notes 149 / 150, Claude reads at 00:22:00 and 00:22:02 UTC). A waiting note must be in flight at most
// once, and the look on the server ("already read?") and the send must never interleave with another send.

export type QueueEntry = { key: string; tripId: string; date: string; text: string; at: number; error?: string | null; after?: number | null };

// The same note: same trip, same day, same words (what the server's own "already read?" look matches on).
export const noteId = (w: { tripId: string; date: string; text: string }) => `${w.tripId}|${w.date}|${w.text.trim()}`;

// Add a note to the queue, unless the same note already waits there: then that one is kept (its refusal cleared, so it
// goes again) and no second copy is made (two copies = two reads).
export function addWaiting<W extends QueueEntry>(list: W[], w: W): W[] {
  const id = noteId(w);
  const same = list.find(x => noteId(x) === id);
  if (!same) return [...list, w];
  return list.map(x => (x === same ? { ...x, error: null, after: x.after && w.after ? Math.max(x.after, w.after) : (x.after ?? w.after ?? null) } : x));
}

// One flush at a time. A call while one runs does not start a second one beside it (and is not dropped either, as the
// old `sending` flag did with a Retry tapped during a flush): it asks for exactly one more run after the current one,
// and its promise settles when that run is done.
export function makeFlusher(run: () => Promise<void>): () => Promise<void> {
  let current: Promise<void> | null = null;
  let next: Promise<void> | null = null;
  const start = (): Promise<void> => {
    const p = (async () => { try { await run(); } catch { /* a failed flush: the next call tries again */ } })();
    current = p;
    p.then(() => { if (current === p) current = null; });
    return p;
  };
  return () => {
    if (!current) return start();
    if (!next) {
      next = current.then(() => { next = null; return start(); });
    }
    return next;
  };
}
