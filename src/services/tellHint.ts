// Tell T's examples in the note box (pure: no React Native).
// The examples name stops that are on the day (T20, 1 Dec 2026: Tuesday's sheet said "skip Oxbow today" with no Oxbow
// on Tuesday). dayStops = the day's photo stops, short names, in clock order.
// Round 8 (T20): "running an hour late", "peaks are out" and "nailed X" only make sense for today, so a day ahead gets
// examples for planning it ("skip X on Thu", "back by 4"); the caller leaves nailed places out of dayStops (Thu's sheet
// said "nailed Glacier View" for a place already nailed). when = 'today', else the day's weekday ("Thu").
// shot (round 15, R3-8: "skip T.A. Moulton Barn today" named the stop under way and "nailed Shane Cabins" a stop not yet
// shot): today, the caller gives dayStops = the stops still ahead (not begun) and shot = the stops of today already begun
// (under way or over, not nailed), in clock order. "skip X today" / "why is X first?" name the next stop ahead, "nailed Y"
// the latest stop already begun; an example with no stop to name is left out. Without shot: the old examples.
export function tellHint(dayStops?: string[] | null, when: string = 'today', shot?: string[] | null): string {
  const today = when === 'today';
  if (today && shot) {
    const a = dayStops?.[0], b = shot[shot.length - 1];
    return ['dinner at 7', a ? `skip ${a} today` : null, 'running an hour late', 'peaks are out', b ? `nailed ${b}` : null,
      a ? `why is ${a} first?` : 'back by 4'].filter(Boolean).join(' · ');
  }
  const a = dayStops?.[0], b = dayStops?.[dayStops.length - 1];
  if (!a) return today ? 'dinner at 7 · running an hour late · peaks are out · back by 4' : 'dinner at 7 · back by 4 · leave after 8';
  return today
    ? ['dinner at 7', `skip ${a} today`, 'running an hour late', 'peaks are out', `nailed ${b}`, `why is ${a} first?`].join(' · ')
    : ['dinner at 7', `skip ${a} on ${when}`, 'back by 4', 'leave after 8', `why is ${a} first?`].join(' · ');
}

