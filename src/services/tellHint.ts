// Tell T's examples in the note box (pure: no React Native).
// The examples name stops that are on the day (T20, 1 Dec 2026: Tuesday's sheet said "skip Oxbow today" with no Oxbow
// on Tuesday). dayStops = the day's photo stops, short names, in clock order.
// Round 8 (T20): "running an hour late", "peaks are out" and "nailed X" only make sense for today, so a day ahead gets
// examples for planning it ("skip X on Thu", "back by 4"); the caller leaves nailed places out of dayStops (Thu's sheet
// said "nailed Glacier View" for a place already nailed). when = 'today', else the day's weekday ("Thu").
export function tellHint(dayStops?: string[] | null, when: string = 'today'): string {
  const a = dayStops?.[0], b = dayStops?.[dayStops.length - 1];
  const today = when === 'today';
  if (!a) return today ? 'dinner at 7 · running an hour late · peaks are out · back by 4' : 'dinner at 7 · back by 4 · leave after 8';
  return today
    ? ['dinner at 7', `skip ${a} today`, 'running an hour late', 'peaks are out', `nailed ${b}`, `why is ${a} first?`].join(' · ')
    : ['dinner at 7', `skip ${a} on ${when}`, 'back by 4', 'leave after 8', `why is ${a} first?`].join(' · ');
}

