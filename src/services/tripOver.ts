import { useTripStore } from '../store/tripStore';
import { useTripClock } from './tripClock';
import { tripIsOver } from './oldPlanner';

// Is the open trip over where the trip is (oldPlanner tripIsOver, trip time)? For the Re-plan buttons that only know a
// trip id (sweep 2, A-1 / C-1: the old Planner's Plans tab offered "Re-plan · Tomorrow on" on the last evening).
// false when the trip is not the one loaded (never hides a button on a guess).
export function useTripOver(tripId: string | null | undefined): boolean {
  const data = useTripStore(st => st.currentTripData);
  const mine = !!tripId && data?.trip?.id === tripId;
  const clock = useTripClock(mine ? data?.trip?.timezone ?? null : null);
  return mine ? tripIsOver(data?.days ?? [], clock.date, clock.min) : false;
}
