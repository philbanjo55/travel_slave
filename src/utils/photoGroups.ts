// Linked stops (stops.photo_group) are repeat visits to the same place and
// share one photo pool: every photo added to any of them shows on all. Each
// photo still belongs to the stop it was added to.

// The stops that share photos with `stop`, in trip order; just [stop] when
// it is not linked. The pool also holds the trip's stops on no day (`aside`:
// the TEST app's "Wanted, not today" list). A stop on no day whose group has no
// mate on a day (or that has no group) takes its own photos plus the photos of
// the place's visits on a day by name (same name, any case).
const nameKey = (n: any) => String(n ?? '').trim().toLowerCase();
export function photoGroupStops(tripData: any, stop: any): any[] {
  if (!stop) return [];
  const onDays: any[] = (tripData?.days ?? []).flatMap((d: any) => d?.stops ?? []);
  const offDay = stop.day_id == null && (tripData?.aside ?? []).some((s: any) => s?.id === stop.id);
  if (stop.photo_group) {
    const mates = onDays.filter((s: any) => s.photo_group === stop.photo_group);
    if (mates.length || !offDay) {
      const out = [...mates, ...(tripData?.aside ?? []).filter((s: any) => s?.photo_group === stop.photo_group)];
      return out.length ? out : [stop];
    }
  } else if (!offDay) {
    return [stop];
  }
  // a stop on no day with no group mate on a day: its own photos and the place's by name
  const k = nameKey(stop.name);
  return [stop, ...(k ? onDays.filter((s: any) => s?.id !== stop.id && nameKey(s.name) === k) : [])];
}

// All photos of those stops. Linked groups keep one running order (position),
// so sorting by position alone gives the group's order; ties (never expected)
// fall back to trip order.
export function photoGroupPhotos(stops: any[]): any[] {
  const all: { p: any; i: number }[] = [];
  const seen = new Set<string>();   // one photo once (two visits of a place can carry the same borrowed photo)
  stops.forEach((s, i) => (s.stop_photos ?? []).forEach((p: any) => {
    if (p?.id && seen.has(p.id)) return;
    if (p?.id) seen.add(p.id);
    all.push({ p, i });
  }));
  return all
    .sort((a, b) => ((a.p.position ?? 1e9) - (b.p.position ?? 1e9)) || (a.i - b.i))
    .map(x => x.p);
}

// The stop page's two photo lists from those photos: reference (no type, or 'reference') and field, each by position.
export function splitStopPhotos(all: any[]): { ref: any[]; field: any[] } {
  const byPosition = (a: any, b: any) => (a.position ?? 1e9) - (b.position ?? 1e9);
  return {
    ref: all.filter((p: any) => !p.photo_type || p.photo_type === 'reference').sort(byPosition),
    field: all.filter((p: any) => p.photo_type === 'field').sort(byPosition),
  };
}

// Every photo the stop page shows for `stopId`, in its order (reference, then field; the photo group's shared ones and,
// on a practice trip, the borrowed ones included), from the trip as the app holds it. [] when the stop isn't listed.
export function stopPagePhotos(tripData: any, stopId: string): any[] {
  let stop: any = null;
  for (const day of tripData?.days ?? []) {
    stop = (day?.stops ?? []).find((s: any) => s?.id === stopId) ?? null;
    if (stop) break;
  }
  // a stop on no day (the TEST app's "Wanted, not today" list): the trip's aside list
  if (!stop) stop = (tripData?.aside ?? []).find((s: any) => s?.id === stopId) ?? null;
  if (!stop) return [];
  const { ref, field } = splitStopPhotos(photoGroupPhotos(photoGroupStops(tripData, stop)));
  return [...ref, ...field];
}
