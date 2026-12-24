// The trip's last day (24 Dec 2026): it is a day of the trip and no day comes after it. A Re-plan then makes today's plan
// only (the server's planner_t_rest answers "no days after today"), so nothing may say the later days are being planned.
// today = the date where the trip is. false when it is not known (no dated days): the bar then behaves as on any day.
export function isLastDay(days: { date?: string | null }[] | null | undefined, today: string): boolean {
  const ds = (days ?? []).map(d => d.date).filter((d): d is string => !!d);
  return ds.includes(today) && !ds.some(d => d > today);
}
