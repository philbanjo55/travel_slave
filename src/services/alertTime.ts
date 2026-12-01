// When the daily plan alert fires (walk-through T21, 1 Dec 2026). T makes each trip's evening plan
// at about 8:45 PM in the TRIP's time zone (solver_runs, step 'night': 20:45-20:47 local on Teton Live
// and Faroes Live, 28-30 Nov 2026), so the alert goes at 9:15 PM trip time. The old alert fired at
// 20:15 UTC, which is 1:15 PM in Jackson, hours before the plan. Pure (no React / Expo), tested by
// tools/alert_time/alert_time_test.ts.
export const READY_TRIP = { hour: 21, minute: 15 };

function partsIn(tz: string, at: Date): Record<string, number> {
  const p: Record<string, number> = {};
  for (const x of new Intl.DateTimeFormat('en-US', { timeZone: tz, year: 'numeric', month: 'numeric', day: 'numeric',
    hour: 'numeric', minute: 'numeric', hourCycle: 'h23' }).formatToParts(at)) if (x.type !== 'literal') p[x.type] = Number(x.value);
  return p;
}
// Minutes the zone is ahead of UTC at that moment.
function offsetMin(tz: string, at: Date): number {
  const p = partsIn(tz, at);
  return Math.round((Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - Math.floor(at.getTime() / 60000) * 60000) / 60000);
}
// The moment it is 9:15 PM on today's date where the trip is (null when the zone is unknown).
export function readyInstant(tz: string | null | undefined, now = new Date()): Date | null {
  if (!tz) return null;
  try {
    const p = partsIn(tz, now);
    const guess = Date.UTC(p.year, p.month - 1, p.day, READY_TRIP.hour, READY_TRIP.minute);
    let t = guess - offsetMin(tz, new Date(guess)) * 60000;
    t = guess - offsetMin(tz, new Date(t)) * 60000; // once more, for a clock change that day
    return new Date(t);
  } catch { return null; }
}
// The phone's own hour and minute for the alert (a daily local notification). getOffset lets the
// test stand in for the phone's zone.
export function readyTimeLocal(tz: string | null | undefined, now = new Date(), phoneTz?: string): { hour: number; minute: number } {
  const t = readyInstant(tz, now);
  if (!t) return { ...READY_TRIP };
  if (phoneTz) { const p = partsIn(phoneTz, t); return { hour: p.hour, minute: p.minute }; }
  return { hour: t.getHours(), minute: t.getMinutes() };
}
export function clock12(hour: number, minute: number): string {
  return `${hour % 12 || 12}:${String(minute).padStart(2, '0')} ${hour < 12 ? 'AM' : 'PM'}`;
}
// "Every day at 11:15 PM your time (9:15 PM there), after T's evening plan."
export function alertWords(tz: string | null | undefined, now = new Date(), phoneTz?: string): string {
  const mine = readyTimeLocal(tz, now, phoneTz);
  const a = clock12(mine.hour, mine.minute), b = clock12(READY_TRIP.hour, READY_TRIP.minute);
  return `Every day at ${a} your time${tz && a !== b ? ` (${b} there)` : ''}, after T's evening plan.`;
}
