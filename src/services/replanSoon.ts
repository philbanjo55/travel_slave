import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { replanFromNow } from './replanFromNow';
import { failReplanNow } from './replanNowStore';
import { errText } from '../utils/errText';
import { makeReplanSoon } from './replanSoonCore';

// The app's one "re-plan 4 s after the last change" (rules in services/replanSoonCore): the stop page's settings fold and
// the old stop section use it, so leaving the page never loses the re-plan.
const store = makeReplanSoon((tripId, title) => replanFromNow(tripId, title), (tripId, e) => failReplanNow(tripId, errText(e)));
let started = false;
function start() {
  if (started) return;
  started = true;
  // the app leaving the screen (Home, another app): what is waiting goes now, before the phone may pause the app
  AppState.addEventListener('change', st => { if (st === 'background') store.flush(); });
}
export function replanSoon(tripId: string, title?: string, onDone?: () => void): void { start(); store.soon(tripId, title, onDone); }
export const forgetReplanSoon = (onDone: () => void) => store.forget(onDone);
// Is a re-plan of the trip waiting to be sent (the "Saved · T is re-planning" line)?
export function useReplanSoon(tripId: string | null | undefined): boolean {
  const [, setN] = useState(0);
  useEffect(() => store.subscribe(() => setN(n => n + 1)), []);
  return store.pending(tripId);
}
