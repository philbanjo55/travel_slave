import { useEffect, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

// The trip page's day card (T's plan vs your list) folded to one line or open (Phil, 8 Dec 2026: "I wanna be able to
// collapse this it's way too big"; #43, mockup https://claude.ai/artifact/64KKqBbsZ7XUPdUdM1FNS3). One choice for every
// day and trip, kept on the phone; every card on screen follows a change at once. Open until Phil folds it.
const KEY = 'pf_daybar_folded';
let folded: boolean | null = null;
const subs = new Set<(v: boolean) => void>();
let loading: Promise<void> | null = null;

function load(): Promise<void> {
  if (folded != null) return Promise.resolve();
  if (!loading) loading = AsyncStorage.getItem(KEY).then(v => { if (folded == null) folded = v === '1'; }).catch(() => { if (folded == null) folded = false; });
  return loading;
}

export function setDayBarFolded(v: boolean) {
  folded = v;
  subs.forEach(f => f(v));
  AsyncStorage.setItem(KEY, v ? '1' : '0').catch(() => {});
}

export function useDayBarFolded(): [boolean, (v: boolean) => void] {
  const [v, setV] = useState<boolean>(folded ?? false);
  useEffect(() => {
    subs.add(setV);
    load().then(() => setV(folded ?? false));
    return () => { subs.delete(setV); };
  }, []);
  return [v, setDayBarFolded];
}
