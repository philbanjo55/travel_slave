// The stop page's "T re-plans by itself 4 s after the last change" (bug hunt 2, R3, 7 Dec 2026): the timer lived in the
// screen and was cleared when the screen closed, so a mark or setting changed less than 4 s before leaving the page was
// never re-planned (T kept a nailed place in its later days until the next scheduled plan). The timer now lives here,
// one per trip, outside every screen: leaving the page does not cancel it, two screens of the same trip share it (one
// request for all their taps), and `flush` sends what is waiting at once (the app going to the background).
// No React and no network here (tools/day_number/replan_soon_test.ts); services/replanSoon wires it to the app.
export type ReplanSend = (tripId: string, title?: string) => Promise<unknown>;
type Wait = { timer: ReturnType<typeof setTimeout>; title?: string; done: Set<() => void> };

export function makeReplanSoon(send: ReplanSend, onError: (tripId: string, e: unknown) => void, delayMs = 4000) {
  const waits = new Map<string, Wait>();
  const listeners = new Set<() => void>();
  const tell = () => listeners.forEach(f => { try { f(); } catch { /* a screen gone */ } });
  const fire = (tripId: string) => {
    const w = waits.get(tripId);
    if (!w) return;
    clearTimeout(w.timer);
    waits.delete(tripId);
    tell();
    send(tripId, w.title).then(() => { w.done.forEach(f => { try { f(); } catch { /* gone */ } }); }).catch(e => onError(tripId, e));
  };
  return {
    // A change was saved: (re)start the trip's 4 s wait. onDone runs after the re-plan was sent (the screen's "Saved" line).
    soon(tripId: string, title?: string, onDone?: () => void) {
      const was = waits.get(tripId);
      if (was) clearTimeout(was.timer);
      const done = was?.done ?? new Set<() => void>();
      if (onDone) done.add(onDone);
      waits.set(tripId, { timer: setTimeout(() => fire(tripId), delayMs), title: title ?? was?.title, done });
      if (!was) tell();
    },
    // Send every waiting re-plan now (the app is going to the background); one trip only when given.
    flush(tripId?: string) { for (const id of [...waits.keys()]) if (!tripId || id === tripId) fire(id); },
    // A screen that goes away drops its own "done" call; the re-plan itself still goes.
    forget(onDone: () => void) { for (const w of waits.values()) w.done.delete(onDone); },
    pending: (tripId: string | null | undefined) => !!tripId && waits.has(tripId),
    subscribe(f: () => void) { listeners.add(f); return () => { listeners.delete(f); }; },
  };
}
