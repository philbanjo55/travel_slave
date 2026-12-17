// "Streak on the range" (TEST app, Phil 17 Dec 2026, backlog #49). Display only: T, its numbers and plans do not change.
// RPC t_streak_now(trip) says whether, in the newest labelled daylight hour, the cameras' majority sees the peaks out AND
// >= 2 cameras show a band of cloud below the tops (a streak). T reads "peaks out" and so its number can read high.
// Pure: no React, so tools/day_number/streak_test.ts can check every case.

export type StreakAnswer = { streak: boolean; cams: number; of: number; at: string | null; read_at?: string | null; test?: boolean };
// what the screens show: null = nothing; saved = the answer came from the phone (no fresh read), so its time is said
export type StreakShown = { cams: number; of: number; at: string; saved: boolean };

// A warning is never shown from a picture hour older than this (offline: the saved answer, never a stale one).
export const STREAK_MAX_MS = 2 * 3600_000;

export function streakShown(ans: StreakAnswer | null | undefined, fresh: boolean, now: number): StreakShown | null {
  if (!ans || !ans.streak || !ans.at) return null;
  const t = Date.parse(ans.at);
  if (!Number.isFinite(t) || now - t > STREAK_MAX_MS || t - now > 3600_000) return null;
  return { cams: ans.cams ?? 0, of: ans.of ?? 0, at: ans.at, saved: !fresh };
}

export const STREAK_LINE = "Streak on the range · T's number may be high";
export const STREAK_SHEET = 'Most streaks clear within about an hour. If still there at noon, it can stay all afternoon.';

// the line: the plain words when fresh; a saved answer says its picture time ("Streak on the range (10 AM) · ...")
export function streakLine(s: StreakShown, clock: (iso: string) => string): string {
  return s.saved ? `Streak on the range (${clock(s.at).replace(':00 ', ' ')}) · T's number may be high` : STREAK_LINE;
}
// the sheet's small print: which cameras, when
export function streakSeen(s: StreakShown, clock: (iso: string) => string): string {
  return `${s.cams} of ${s.of} cameras show a band below the tops · ${clock(s.at)}`;
}
