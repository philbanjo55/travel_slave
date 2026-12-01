import { useTripClock } from './tripClock';
import { aheadDay, dayIsOver } from './oldPlanner';

// Today, now and "is this day over" where the trip is (never the phone's clock), for the old Planner screens.
export function useTripDayState(days: any[], tz?: string | null) {
  const c = useTripClock(tz ?? null);
  const over = (date: string | null | undefined) =>
    !!date && dayIsOver(days.find((d: any) => d.date === date) ?? { date }, c.date, c.min);
  return { today: c.date, min: c.min, over, ahead: aheadDay(days, c.date, c.min) };
}
