import { useEffect, useState } from 'react';
import { AppState } from 'react-native';
import { clockAt, dateAt, tzMinutes } from './planner';

// What time it is where the trip is (Phil, 28 Nov 2026, at home two hours ahead of Jackson: every stop time is trip
// time, and nothing said what time it was there). Ticks twice a minute while the app is in front.
export type TripClock = { date: string; min: number; label: string };

const read = (tz?: string | null): TripClock => {
  const d = new Date();
  return { date: dateAt(tz, d), min: tzMinutes(d.toISOString(), tz ?? undefined) ?? d.getHours() * 60 + d.getMinutes(), label: clockAt(d, tz) };
};

export function useTripClock(tz?: string | null): TripClock {
  const [c, setC] = useState<TripClock>(() => read(tz));
  useEffect(() => {
    const tick = () => { if (AppState.currentState === 'active') setC(prev => { const n = read(tz); return n.min === prev.min && n.date === prev.date ? prev : n; }); };
    tick();
    const t = setInterval(tick, 30_000);
    const sub = AppState.addEventListener('change', tick);
    return () => { clearInterval(t); sub.remove(); };
  }, [tz]);
  return c;
}

// Where the NOW line goes in a day's rows (each with a time_label and a length): before the first row that starts
// after now; rows that have ended are passed. -1 = every row has started (the line goes after the last one).
export function nowPlace(rows: { time_label?: string | null; duration_minutes?: number | null }[], nowMin: number,
                         minutesOf: (label?: string | null) => number | null): { index: number; passed: boolean[] } {
  let index = -1;
  const passed = rows.map((r, i) => {
    const m = minutesOf(r.time_label);
    if (m == null) return false;
    if (index < 0 && m > nowMin) index = i;
    return m + (r.duration_minutes ?? 0) <= nowMin;
  });
  return { index, passed };
}

// Today's shoot stops are all over (Phil, 29 Nov 2026, 8:27 PM: "it's not considering itself done?"): the day counts as
// done like a past day, with no changes or Use T's plan. Only stops with a time and a shot (not hotels / logistics).
export function dayOver(stops: { time_label?: string | null; duration_minutes?: number | null; shot_type?: string | null }[],
                        nowMin: number, minutesOf: (label?: string | null) => number | null): boolean {
  const shoots = stops.filter(s => s.shot_type && s.shot_type !== 'logistics' && minutesOf(s.time_label) != null);
  return shoots.length > 0 && shoots.every(s => minutesOf(s.time_label)! + (s.duration_minutes ?? 0) <= nowMin);
}
